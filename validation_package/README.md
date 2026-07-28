# IssueFit 검증 자료 전달용 패키지 (2026-07-28)

정치성향 분류기 검증(최우선)과 클러스터링 검증에 필요한 코드·모델·데이터·결과를
한 폴더에 모았다. 바로 읽을 결과가 필요하면 `docs/validation_report.md` 하나만
보면 된다. 직접 재현하고 싶으면 아래 실행법대로 하면 된다.

## 폴더 구조

```
validation_package/
├── README.md                  (이 파일)
├── requirements.txt            (pip install -r requirements.txt)
├── docs/
│   └── validation_report.md    ★ 결과 요약 (모든 지표 정리)
├── 1_political_classifier/     정치성향 분류기 검증
│   ├── classifier.py           모델 로딩/추론 코드 (modules/classifier.py 원본)
│   ├── evaluate_classifier.py  검증 스크립트 (classification_report + confusion_matrix)
│   ├── models/
│   │   ├── political_classifier/   파인튜닝된 분류기 (config, label_mapping, model.safetensors, tokenizer)
│   │   └── kobigbird-bert-base/    베이스 모델 오프라인 번들 (외부망 제한 환경용)
│   ├── test_data/
│   │   └── complete_test_stratified.csv   라벨 있는 테스트셋 (500건)
│   └── results/
│       └── classification_report.txt      기존 검증 결과 (재사용)
└── 2_clustering/                클러스터링 검증
    ├── clusterer.py             파이프라인 코드 (modules/clusterer.py 원본, 무수정)
    ├── news_daily_accum.jsonl   크롤링 원본 데이터 (1,307건, 2026-07-03~28)
    ├── evaluate_clustering_sklearn_fallback.py       실제 실행에 쓴 스크립트 (아래 참고)
    ├── evaluate_clustering_original_hdbscan.py       원본 hdbscan 패키지 버전 (baseline)
    ├── evaluate_clustering_adjusted_original_hdbscan.py  원본 hdbscan 패키지 버전 (파라미터 완화)
    └── results/
        ├── clustering_revalidate_output.txt          실행 로그 (일자별 표 + 요약)
        └── clustering_revalidate_summary.json        같은 결과의 JSON 버전
```

## 1. 정치성향 분류기 검증

```bash
cd 1_political_classifier
pip install -r ../requirements.txt
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python evaluate_classifier.py
```

- `models/political_classifier/config.json`의 `model_name`을 로컬 경로
  (`models/kobigbird-bert-base`)로 바꿔뒀기 때문에 위 환경변수만 켜면 네트워크
  접속 없이 완전히 오프라인으로 동작한다 (이 패키지를 만들면서 직접 확인함).
- 결과는 `results/classification_report_rerun.txt`에 저장된다.
- **기존 결과를 그대로 보고 싶다면 재실행 없이 `results/classification_report.txt`
  또는 `docs/validation_report.md`를 보면 된다** — Accuracy 69.60%, Macro F1 0.6965.

## 2. 클러스터링 검증

```bash
cd 2_clustering
pip install -r ../requirements.txt
python evaluate_clustering_sklearn_fallback.py
```

- 이 스크립트가 이번에 실제로 돌려서 `docs/validation_report.md`의 클러스터링
  결과를 만들어낸 스크립트다. `clusterer.py`와 동일한 로직을 쓰되 외부 `hdbscan`
  패키지 대신 scikit-learn 내장 `HDBSCAN`을 쓴다 (별도 설치 불필요, 이유는
  `docs/validation_report.md` 2절 참고).
- **외부 `hdbscan` 패키지가 정상 동작하는 환경**이라면 대신 아래를 실행해서
  프로덕션 코드(`clusterer.py`)를 그대로 재현할 수 있다:
  ```bash
  pip install hdbscan
  python evaluate_clustering_original_hdbscan.py
  python evaluate_clustering_adjusted_original_hdbscan.py
  ```
  (반드시 이 순서로 — adjusted 스크립트가 baseline이 만든
  `_by_day_original/baseline_summary.json`을 읽는다.)

## 참고

- (선택) 사람이 직접 이슈별로 묶은 클러스터링 정답셋은 만들지 않았다 — 필요하면
  `news_daily_accum.jsonl`에서 50~100건을 뽑아 라벨링한 뒤
  `sklearn.metrics.adjusted_rand_score` / `normalized_mutual_info_score`로
  ARI/NMI를 계산하면 된다.
- 전체 지표·결론·환경 이슈(venv 문제 등)는 `docs/validation_report.md`에 자세히
  정리했다.
