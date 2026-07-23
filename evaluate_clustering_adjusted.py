"""
클러스터링 파라미터 완화 재검증 스크립트

modules/clusterer.py 는 건드리지 않고, min_cluster_size 비율과 consistency
threshold 만 완화한 버전을 별도로 구현해 baseline(evaluate_clustering.py 결과)과
비교한다. evaluate_clustering.py 가 이미 만들어 둔 data/2_clustered/_eval_by_day/*_input.jsonl
을 그대로 재사용해 동일한 날짜/기사로 공정하게 비교한다.
"""
import json
from collections import Counter

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
import umap
import hdbscan
import re

from modules.clusterer import _get_cluster_keywords, _check_cluster_consistency

DAY_DIR = "data/2_clustered/_eval_by_day"
DAYS = ["2026-07-03", "2026-07-05", "2026-07-10", "2026-07-13",
        "2026-07-15", "2026-07-16", "2026-07-21", "2026-07-22", "2026-07-23"]

# baseline (clusterer.py 원래 값) 은 이미 evaluate_clustering.py 로 측정됨 -> 하드코딩해서 비교표에 사용
BASELINE = {
    "2026-07-03": (0, 1.000), "2026-07-05": (0, 1.000), "2026-07-10": (0, 1.000),
    "2026-07-13": (0, 1.000), "2026-07-15": (0, 1.000), "2026-07-16": (0, 1.000),
    "2026-07-21": (0, 1.000), "2026-07-22": (1, 0.745), "2026-07-23": (1, 0.880),
}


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
    print(f"{'날짜':12} {'기사수':>6} | {'baseline 클러스터/노이즈':>20} | {'조정 클러스터/노이즈':>20} | 조정 silhouette")
    print("-" * 100)

    adj_clusters, adj_noises, adj_sils = [], [], []
    for day in DAYS:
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

        b_clusters, b_noise = BASELINE[day]
        print(f"{day:12} {n:>6} | {b_clusters:>10}개 / {b_noise*100:>5.1f}%     | "
              f"{n_clusters:>8}개 / {noise_ratio*100:>5.1f}%   | "
              f"{'-' if sil is None else round(sil, 4)}  (min_cluster_size={min_cluster_size})")

    print("\n" + "=" * 70)
    print("요약 비교 (9일 평균)")
    print("=" * 70)
    b_avg_clusters = np.mean([v[0] for v in BASELINE.values()])
    b_avg_noise = np.mean([v[1] for v in BASELINE.values()])
    print(f"baseline (원래 파라미터): 평균 클러스터 {b_avg_clusters:.2f}개, 평균 노이즈 {b_avg_noise*100:.1f}%")
    print(f"조정 (min_cluster_size=max(3,3%), consistency=0.5): "
          f"평균 클러스터 {np.mean(adj_clusters):.2f}개, 평균 노이즈 {np.mean(adj_noises)*100:.1f}%")
    if adj_sils:
        print(f"조정 버전 평균 Silhouette: {np.mean(adj_sils):.4f} (계산 가능했던 {len(adj_sils)}일 기준)")


if __name__ == "__main__":
    main()
