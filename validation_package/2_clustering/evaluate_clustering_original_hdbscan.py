"""
클러스터링 검증 스크립트 (원본 clusterer.py + 외부 hdbscan 패키지 버전)

이 폴더의 clusterer.py(= modules/clusterer.py 원본, 무수정)를 그대로 재사용해
news_daily_accum.jsonl 을 날짜별로 나눠 일별 클러스터링을 수행하고, Silhouette
Score / 일별 클러스터 개수 / 노이즈 비율을 산출한다.

주의: clusterer.py는 외부 `hdbscan` 패키지를 필요로 한다. 이 검증 패키지를 만든
환경에서는 hdbscan(0.8.41) + numpy(2.4.3) 조합이 DLL 로딩 오류로 깨져 있어서 이
스크립트를 실행하지 못했고, 대신 evaluate_clustering_sklearn_fallback.py
(scikit-learn 내장 HDBSCAN 대체)로 재검증했다. hdbscan이 정상 동작하는 환경이라면
이 스크립트가 실제 프로덕션 코드(clusterer.py)를 그대로 쓰는 가장 정확한 재현이다.

Silhouette Score 계산을 위해 클러스터링 함수 내부와 동일한 벡터화(TF-IDF word+char) +
UMAP 차원축소 로직을 그대로 복제해 사용한다 (동일 random_state=42 이므로
cluster_news_articles 가 실제로 사용한 벡터 공간과 동일한 결과가 나온다).
"""
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
import umap

from clusterer import cluster_news_articles

INPUT_JSONL = "news_daily_accum.jsonl"
DAY_DIR = "_by_day_original"
SUMMARY_JSON = os.path.join(DAY_DIR, "baseline_summary.json")


def vectorize_like_clusterer(df):
    n_samples = len(df)
    combined_text = (df["title"].fillna("").astype(str) + " ") * 8 + df["content"].fillna("").astype(str).str[:600]

    min_df_word = 1 if n_samples < 15 else 2
    min_df_char = 2 if n_samples < 15 else 3

    tfidf_word = TfidfVectorizer(
        analyzer="word", ngram_range=(1, 2), max_features=5000,
        min_df=min_df_word, max_df=0.85, sublinear_tf=True,
    )
    word_vectors = tfidf_word.fit_transform(combined_text)

    tfidf_char = TfidfVectorizer(
        analyzer="char", ngram_range=(2, 4), max_features=1500,
        min_df=min_df_char, max_df=0.95,
    )
    char_vectors = tfidf_char.fit_transform(combined_text)

    combined_vectors = hstack([word_vectors, word_vectors, char_vectors])
    dense_vectors = combined_vectors.toarray()

    n_neighbors = max(2, min(15, n_samples - 1))
    n_components = 2 if n_samples < 60 else min(50, n_samples // 2)

    reducer = umap.UMAP(
        n_neighbors=n_neighbors, n_components=n_components, min_dist=0.0,
        metric="cosine", random_state=42, low_memory=False, spread=1.0,
    )
    return reducer.fit_transform(dense_vectors)


def main():
    os.makedirs(DAY_DIR, exist_ok=True)

    articles = [json.loads(l) for l in open(INPUT_JSONL, encoding="utf-8")]
    by_day = defaultdict(list)
    for a in articles:
        d = a.get("published_at")
        if d:
            by_day[d].append(a)

    day_stats = []
    for day in sorted(by_day):
        day_articles = by_day[day]
        n = len(day_articles)
        if n < 4:
            print(f"[{day}] 기사 {n}건 - 클러스터링 하기엔 너무 적어 건너뜀")
            continue

        day_input = f"{DAY_DIR}/{day}_input.jsonl"
        day_output = f"{DAY_DIR}/{day}_output.jsonl"
        with open(day_input, "w", encoding="utf-8") as f:
            for a in day_articles:
                f.write(json.dumps(a, ensure_ascii=False) + "\n")

        cluster_news_articles(day_input, day_output)

        out_rows = [json.loads(l) for l in open(day_output, encoding="utf-8")]
        cluster_ids = np.array([r.get("cluster_id", -1) for r in out_rows])

        n_clusters = len(set(cluster_ids[cluster_ids != -1].tolist()))
        noise_ratio = float(np.mean(cluster_ids == -1))

        sil = None
        non_noise_labels = set(cluster_ids[cluster_ids != -1].tolist())
        if len(non_noise_labels) >= 2:
            df = pd.DataFrame(day_articles)
            reduced = vectorize_like_clusterer(df)
            mask = cluster_ids != -1
            try:
                sil = float(silhouette_score(reduced[mask], cluster_ids[mask]))
            except ValueError as e:
                print(f"[{day}] silhouette 계산 실패: {e}")

        day_stats.append({
            "day": day, "n_articles": n, "n_clusters": n_clusters,
            "noise_ratio": noise_ratio, "silhouette": sil,
        })
        print(f"[{day}] 기사 {n}건 -> 클러스터 {n_clusters}개, 노이즈 {noise_ratio*100:.1f}%, "
              f"silhouette={sil if sil is None else round(sil, 4)}")

    print("\n" + "=" * 70)
    print("요약")
    print("=" * 70)
    valid_days = [d for d in day_stats if d["n_clusters"] > 0]
    if valid_days:
        avg_clusters = np.mean([d["n_clusters"] for d in valid_days])
        avg_noise = np.mean([d["noise_ratio"] for d in valid_days])
        sils = [d["silhouette"] for d in valid_days if d["silhouette"] is not None]
        print(f"분석 일수: {len(day_stats)}일 (기사 4건 미만 제외)")
        print(f"일 평균 클러스터 개수: {avg_clusters:.2f}개")
        print(f"일 평균 노이즈 비율: {avg_noise*100:.1f}%")
        if sils:
            print(f"평균 Silhouette Score: {np.mean(sils):.4f} (계산 가능했던 {len(sils)}일 기준)")

        # 기사 수가 충분히 많은(>=50) 날만 별도 집계 (실제 운영 규모에 더 가까운 참고치)
        big_days = [d for d in valid_days if d["n_articles"] >= 50]
        if big_days:
            print(f"\n[참고] 기사 50건 이상인 날만({len(big_days)}일):")
            print(f"  평균 클러스터 개수: {np.mean([d['n_clusters'] for d in big_days]):.2f}개")
            print(f"  평균 노이즈 비율: {np.mean([d['noise_ratio'] for d in big_days])*100:.1f}%")
            big_sils = [d["silhouette"] for d in big_days if d["silhouette"] is not None]
            if big_sils:
                print(f"  평균 Silhouette Score: {np.mean(big_sils):.4f}")

    with open(SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(day_stats, f, ensure_ascii=False, indent=2)
    print(f"\n(일자별 baseline 결과를 {SUMMARY_JSON} 에 저장했습니다 — "
          f"evaluate_clustering_adjusted_original_hdbscan.py 가 비교표에 재사용합니다)")


if __name__ == "__main__":
    main()
