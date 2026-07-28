"""
클러스터링 파라미터 완화 재검증 스크립트 (원본 clusterer.py 로직 + 외부 hdbscan 패키지)

clusterer.py(원본, 무수정)는 건드리지 않고, min_cluster_size 비율과 consistency
threshold 만 완화한 버전을 별도로 구현해 baseline과 비교한다.
evaluate_clustering_original_hdbscan.py 를 먼저 실행해 만들어 둔
_by_day_original/*_input.jsonl 과 baseline_summary.json 을 그대로 재사용해
동일한 날짜/기사로 공정하게 비교한다 (날짜 목록과 baseline 수치를 하드코딩하지 않고
그 파일들에서 그대로 읽어온다).
"""
import json
import os
from collections import Counter

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
import umap
import hdbscan
import re

from clusterer import _get_cluster_keywords, _check_cluster_consistency

DAY_DIR = "_by_day_original"
BASELINE_JSON = os.path.join(DAY_DIR, "baseline_summary.json")


def load_days_and_baseline():
    if not os.path.exists(BASELINE_JSON):
        raise FileNotFoundError(
            f"{BASELINE_JSON} 이 없습니다. 먼저 evaluate_clustering_original_hdbscan.py 를 "
            f"실행해서 {DAY_DIR}/*_input.jsonl 과 baseline_summary.json 을 생성하세요."
        )
    with open(BASELINE_JSON, encoding="utf-8") as f:
        baseline_rows = json.load(f)
    days = [row["day"] for row in baseline_rows]
    baseline = {row["day"]: (row["n_clusters"], row["noise_ratio"]) for row in baseline_rows}
    return days, baseline


def vectorize(df):
    n_samples = len(df)
    combined_text = (df["title"].fillna("").astype(str) + " ") * 8 + df["content"].fillna("").astype(str).str[:600]
    min_df_word = 1 if n_samples < 15 else 2
    min_df_char = 2 if n_samples < 15 else 3

    word_vectors = TfidfVectorizer(
        analyzer="word", ngram_range=(1, 2), max_features=5000,
        min_df=min_df_word, max_df=0.85, sublinear_tf=True,
    ).fit_transform(combined_text)

    char_vectors = TfidfVectorizer(
        analyzer="char", ngram_range=(2, 4), max_features=1500,
        min_df=min_df_char, max_df=0.95,
    ).fit_transform(combined_text)

    combined_vectors = hstack([word_vectors, word_vectors, char_vectors]).toarray()

    n_neighbors = max(2, min(15, n_samples - 1))
    n_components = 2 if n_samples < 60 else min(50, n_samples // 2)
    reducer = umap.UMAP(
        n_neighbors=n_neighbors, n_components=n_components, min_dist=0.0,
        metric="cosine", random_state=42, low_memory=False, spread=1.0,
    )
    return reducer.fit_transform(combined_vectors)


def cluster_adjusted(df, reduced, min_cluster_frac=0.03, min_cluster_floor=3, consistency_threshold=0.5):
    n_samples = len(df)
    if n_samples < 8:
        min_cluster_size = 3
        min_samples = 2
    else:
        min_cluster_size = max(min_cluster_floor, int(n_samples * min_cluster_frac))
        min_samples = max(2, min_cluster_size // 2)

    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size, min_samples=min_samples,
        metric="euclidean", cluster_selection_method="eom",
        cluster_selection_epsilon=0.0, prediction_data=True,
    )
    labels = clusterer.fit_predict(reduced)
    df = df.copy()
    df["cluster_id"] = labels

    clustered_df = df[df["cluster_id"] != -1]
    for cid in sorted(clustered_df["cluster_id"].unique()):
        cluster_data = clustered_df[clustered_df["cluster_id"] == cid]
        if not _check_cluster_consistency(cluster_data, threshold=consistency_threshold):
            df.loc[df["cluster_id"] == cid, "cluster_id"] = -1

    return df["cluster_id"].to_numpy(), min_cluster_size


def main():
    days, baseline = load_days_and_baseline()

    print(f"{'날짜':12} {'기사수':>6} | {'baseline 클러스터/노이즈':>20} | {'조정 클러스터/노이즈':>20} | 조정 silhouette")
    print("-" * 100)

    adj_clusters, adj_noises, adj_sils = [], [], []
    for day in days:
        rows = [json.loads(l) for l in open(f"{DAY_DIR}/{day}_input.jsonl", encoding="utf-8")]
        df = pd.DataFrame(rows)
        n = len(df)
        reduced = vectorize(df)
        cluster_ids, min_cluster_size = cluster_adjusted(df, reduced)

        n_clusters = len(set(cluster_ids[cluster_ids != -1].tolist()))
        noise_ratio = float(np.mean(cluster_ids == -1))

        sil = None
        if len(set(cluster_ids[cluster_ids != -1].tolist())) >= 2:
            mask = cluster_ids != -1
            try:
                sil = float(silhouette_score(reduced[mask], cluster_ids[mask]))
            except ValueError:
                pass

        adj_clusters.append(n_clusters)
        adj_noises.append(noise_ratio)
        if sil is not None:
            adj_sils.append(sil)

        b_clusters, b_noise = baseline[day]
        print(f"{day:12} {n:>6} | {b_clusters:>10}개 / {b_noise*100:>5.1f}%     | "
              f"{n_clusters:>8}개 / {noise_ratio*100:>5.1f}%   | "
              f"{'-' if sil is None else round(sil, 4)}  (min_cluster_size={min_cluster_size})")

    print("\n" + "=" * 70)
    print(f"요약 비교 ({len(days)}일 평균)")
    print("=" * 70)
    b_avg_clusters = np.mean([v[0] for v in baseline.values()])
    b_avg_noise = np.mean([v[1] for v in baseline.values()])
    print(f"baseline (원래 파라미터): 평균 클러스터 {b_avg_clusters:.2f}개, 평균 노이즈 {b_avg_noise*100:.1f}%")
    print(f"조정 (min_cluster_size=max(3,3%), consistency=0.5): "
          f"평균 클러스터 {np.mean(adj_clusters):.2f}개, 평균 노이즈 {np.mean(adj_noises)*100:.1f}%")
    if adj_sils:
        print(f"조정 버전 평균 Silhouette: {np.mean(adj_sils):.4f} (계산 가능했던 {len(adj_sils)}일 기준)")


if __name__ == "__main__":
    main()
