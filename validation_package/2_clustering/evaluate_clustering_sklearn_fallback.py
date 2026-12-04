"""
daily_accum.jsonl(1,307건, 2026-07-03~28)로 클러스터링 재검증.

modules/clusterer.py 는 외부 hdbscan 패키지를 top-level import 하는데, 이 venv의
numpy 2.4.3 / hdbscan 0.8.41 조합이 DLL 로딩 오류로 깨져 있고 이 PC의 Application
Control Policy 때문에 pip install/재설치가 불가능하다. 대신 이미 설치되어 있는
scikit-learn 1.8.0 내장 sklearn.cluster.HDBSCAN(같은 min_cluster_size/min_samples/
metric/cluster_selection_method/epsilon 파라미터)으로 대체해서 재검증한다.
벡터화(TF-IDF word+char, 가중치, UMAP)와 클러스터 일관성 검사 로직은
modules/clusterer.py 원본과 동일하게 복제했다 (해당 파일 자체는 import 불가하므로
_get_cluster_keywords / _check_cluster_consistency 도 그대로 복사).
"""
import json
import os
import io
import sys
from collections import defaultdict, Counter
import re

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.cluster import HDBSCAN
import umap

INPUT_JSONL = "news_daily_accum.jsonl"
DAY_DIR = "_by_day_sklearn"
LOG_PATH = sys.argv[1] if len(sys.argv) > 1 else "revalidate_clustering_output.txt"
JSON_PATH = sys.argv[2] if len(sys.argv) > 2 else "revalidate_clustering_summary.json"
_log_file = io.open(LOG_PATH, "w", encoding="utf-8")


def log(msg=""):
    print(msg)
    _log_file.write(str(msg) + "\n")


def _get_cluster_keywords(cluster_data, top_n=5, use_content=True):
    all_titles = ' '.join(cluster_data['title'].fillna('').astype(str))
    text_for_keywords = all_titles
    if (not all_titles.strip() or len(all_titles.strip()) < 20) and 'content' in cluster_data.columns:
        content_previews = cluster_data['content'].fillna('').astype(str).str[:500].fillna('')
        text_for_keywords = ' '.join(content_previews)
    words = re.findall(r'[가-힣]{2,}', text_for_keywords)
    word_counts = Counter(words)
    common_words = {
        '의원', '기자', '대통령', '정부', '국회', '당', '시', '군', '도', '구', '면', '동',
        '위원', '위원장', '의회', '의장', '정치', '뉴스', '오늘', '사실', '관련', '발표',
        '대표', '청와대', '여야', '야당', '여당', '국민', '우리', 'SBS', 'KBS', '조사',
    }
    filtered_words = {w: c for w, c in word_counts.items() if w not in common_words}
    top_words = sorted(filtered_words.items(), key=lambda x: x[1], reverse=True)[:top_n]
    return [w for w, c in top_words]


def _check_cluster_consistency(cluster_data, threshold=0.7):
    if len(cluster_data) < 2:
        return True
    keywords = _get_cluster_keywords(cluster_data, top_n=5, use_content=True)
    if len(keywords) < 1:
        return False
    top1 = keywords[0]
    match_count = 0
    for _, row in cluster_data.iterrows():
        text = str(row.get('title', '') or '') + ' ' + str(row.get('content', '') or '')[:800]
        if top1 in text:
            match_count += 1
    ratio = match_count / len(cluster_data)
    return ratio >= threshold


def vectorize(df):
    n_samples = len(df)
    combined_text = (df['title'].fillna('').astype(str) + ' ') * 8 + df['content'].fillna('').astype(str).str[:600]

    min_df_word = 1 if n_samples < 15 else 2
    min_df_char = 2 if n_samples < 15 else 3

    word_vectors = TfidfVectorizer(
        analyzer='word', ngram_range=(1, 2), max_features=5000,
        min_df=min_df_word, max_df=0.85, sublinear_tf=True,
    ).fit_transform(combined_text)

    char_vectors = TfidfVectorizer(
        analyzer='char', ngram_range=(2, 4), max_features=1500,
        min_df=min_df_char, max_df=0.95,
    ).fit_transform(combined_text)

    combined_vectors = hstack([word_vectors, word_vectors, char_vectors])
    dense_vectors = combined_vectors.toarray() if hasattr(combined_vectors, 'toarray') else combined_vectors

    n_neighbors = max(2, min(15, n_samples - 1))
    n_components = 2 if n_samples < 60 else min(50, n_samples // 2)

    reducer = umap.UMAP(
        n_neighbors=n_neighbors, n_components=n_components, min_dist=0.0,
        metric='cosine', random_state=42, low_memory=False, spread=1.0,
    )
    return reducer.fit_transform(dense_vectors)


def run_hdbscan(df, reduced, min_cluster_size, min_samples, consistency_threshold):
    clusterer = HDBSCAN(
        min_cluster_size=min_cluster_size, min_samples=min_samples,
        metric='euclidean', cluster_selection_method='eom',
        cluster_selection_epsilon=0.0,
    )
    labels = clusterer.fit_predict(reduced)
    df = df.copy()
    df['cluster_id'] = labels

    clustered_df = df[df['cluster_id'] != -1]
    for cid in sorted(clustered_df['cluster_id'].unique()):
        cluster_data = clustered_df[clustered_df['cluster_id'] == cid]
        if not _check_cluster_consistency(cluster_data, threshold=consistency_threshold):
            df.loc[df['cluster_id'] == cid, 'cluster_id'] = -1

    return df['cluster_id'].to_numpy()


def params_baseline(n_samples):
    if n_samples < 8:
        return 3, 2, 0.7
    min_cluster_size = max(4, int(n_samples * 0.1))
    min_samples = max(2, min_cluster_size // 2)
    return min_cluster_size, min_samples, 0.7


def params_adjusted(n_samples):
    if n_samples < 8:
        return 3, 2, 0.5
    min_cluster_size = max(3, int(n_samples * 0.03))
    min_samples = max(2, min_cluster_size // 2)
    return min_cluster_size, min_samples, 0.5


def evaluate_variant(df, reduced, params_fn, day, n):
    min_cluster_size, min_samples, consistency_threshold = params_fn(n)
    cluster_ids = run_hdbscan(df, reduced, min_cluster_size, min_samples, consistency_threshold)

    n_clusters = len(set(cluster_ids[cluster_ids != -1].tolist()))
    noise_ratio = float(np.mean(cluster_ids == -1))

    sil = None
    non_noise_labels = set(cluster_ids[cluster_ids != -1].tolist())
    if len(non_noise_labels) >= 2:
        mask = cluster_ids != -1
        try:
            sil = float(silhouette_score(reduced[mask], cluster_ids[mask]))
        except ValueError:
            pass

    return {
        "day": day, "n_articles": n, "min_cluster_size": min_cluster_size,
        "n_clusters": n_clusters, "noise_ratio": noise_ratio, "silhouette": sil,
    }


def summarize(rows, label):
    log(f"\n{'=' * 70}\n{label} 요약\n{'=' * 70}")
    log(f"분석 일수: {len(rows)}일 (기사 4건 미만 제외)")
    avg_clusters = np.mean([d["n_clusters"] for d in rows])
    avg_noise = np.mean([d["noise_ratio"] for d in rows])
    sils = [d["silhouette"] for d in rows if d["silhouette"] is not None]
    log(f"일 평균 클러스터 개수: {avg_clusters:.2f}개")
    log(f"일 평균 노이즈 비율: {avg_noise * 100:.1f}%")
    if sils:
        log(f"평균 Silhouette Score: {np.mean(sils):.4f} (계산 가능했던 {len(sils)}일 기준)")

    big_days = [d for d in rows if d["n_articles"] >= 50]
    result = {"avg_clusters": avg_clusters, "avg_noise": avg_noise,
              "avg_sil": (float(np.mean(sils)) if sils else None),
              "n_days": len(rows), "n_sil_days": len(sils)}
    if big_days:
        log(f"\n[참고] 기사 50건 이상인 날만({len(big_days)}일):")
        big_avg_clusters = np.mean([d['n_clusters'] for d in big_days])
        big_avg_noise = np.mean([d['noise_ratio'] for d in big_days]) * 100
        log(f"  평균 클러스터 개수: {big_avg_clusters:.2f}개")
        log(f"  평균 노이즈 비율: {big_avg_noise:.1f}%")
        big_sils = [d["silhouette"] for d in big_days if d["silhouette"] is not None]
        result["big_days_n"] = len(big_days)
        result["big_avg_clusters"] = float(big_avg_clusters)
        result["big_avg_noise_pct"] = float(big_avg_noise)
        if big_sils:
            log(f"  평균 Silhouette Score: {np.mean(big_sils):.4f}")
            result["big_avg_sil"] = float(np.mean(big_sils))
            result["big_n_sil_days"] = len(big_sils)
    result["rows"] = rows
    return result


def main():
    os.makedirs(DAY_DIR, exist_ok=True)

    articles = [json.loads(l) for l in open(INPUT_JSONL, encoding="utf-8") if l.strip()]
    by_day = defaultdict(list)
    for a in articles:
        d = a.get("published_at")
        if d and len(d) == 10:
            by_day[d].append(a)

    baseline_rows, adjusted_rows = [], []
    log(f"{'날짜':12} {'기사수':>6} | {'baseline 클러스터/노이즈':>20} | {'adjusted 클러스터/노이즈':>20} | adj silhouette")
    log("-" * 100)

    for day in sorted(by_day):
        day_articles = by_day[day]
        n = len(day_articles)
        if n < 4:
            log(f"[{day}] 기사 {n}건 - 클러스터링 하기엔 너무 적어 건너뜀")
            continue

        day_input = f"{DAY_DIR}/{day}_input.jsonl"
        with open(day_input, "w", encoding="utf-8") as f:
            for a in day_articles:
                f.write(json.dumps(a, ensure_ascii=False) + "\n")

        df = pd.DataFrame(day_articles)
        reduced = vectorize(df)

        b = evaluate_variant(df, reduced, params_baseline, day, n)
        a = evaluate_variant(df, reduced, params_adjusted, day, n)
        baseline_rows.append(b)
        adjusted_rows.append(a)

        log(f"{day:12} {n:>6} | {b['n_clusters']:>10}개 / {b['noise_ratio']*100:>5.1f}%     | "
            f"{a['n_clusters']:>10}개 / {a['noise_ratio']*100:>5.1f}%     | "
            f"{'-' if a['silhouette'] is None else round(a['silhouette'], 4)}")

    baseline_summary = summarize(baseline_rows, "baseline (modules/clusterer.py 원본 파라미터)")
    adjusted_summary = summarize(adjusted_rows, "adjusted (min_cluster_size=max(3,n*3%), consistency=0.5)")

    with io.open(JSON_PATH, "w", encoding="utf-8") as jf:
        json.dump({"baseline": baseline_summary, "adjusted": adjusted_summary}, jf, ensure_ascii=False, indent=2)

    _log_file.close()


if __name__ == "__main__":
    main()
