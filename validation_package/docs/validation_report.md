# IssueFit 검증 보고서 (전달용, 2026-07-28 갱신)

clean_ver-fix 브랜치 기준, 정치성향 분류기 / 클러스터링 파이프라인을 실제 데이터로
재현 검증한 결과를 정리한다. 분류기 검증은 2026-07-23 세션에서 실제 추론으로 재현한
결과를 그대로 재사용했고, 클러스터링 검증은 이번(2026-07-28)에 훨씬 더 두터운
일별 데이터(daily_accum.jsonl, 6일 연속 176~239건/일)로 다시 실행했다.

---

## 1. 정치성향 분류기 검증 (최우선 과제)

- 모델: `models/political_classifier` (KoBigBird + TextCNN + Attention, 3-class)
- 베이스 모델(`monologg/kobigbird-bert-base`)은 HuggingFace Hub에서 매번 받아오는
  구조라, 외부망이 제한된 환경을 위해 `models/kobigbird-bert-base/`에 오프라인
  번들(config, tokenizer, `model.safetensors`, 438MB)을 같이 넣었다. 이 패키지 안의
  `models/political_classifier/config.json`은 `model_name`을 로컬 상대경로
  (`models/kobigbird-bert-base`)로 바꿔뒀기 때문에 `HF_HUB_OFFLINE=1
  TRANSFORMERS_OFFLINE=1` 환경변수만 켜면 네트워크 접근 없이 완전히 오프라인으로
  로드된다 (이 패키지를 만들면서 직접 오프라인 로드까지 확인했다).
- 테스트셋: `test_data/complete_test_stratified.csv` (라벨 있는 500건, label1 1~5 →
  progressive/neutral/conservative 매핑: 1,2=progressive / 3=neutral / 4,5=conservative)
- 검증 스크립트: `evaluate_classifier.py` (이 폴더에서 바로 재실행 가능)

### 결과: 논문 주장 vs 재현 결과

| 지표 | 논문 (test_accuracy 71.60%) | 재현 결과 |
|---|---|---|
| Accuracy | 71.60% | **69.60%** |
| Macro F1 | 0.7161 | 0.6965 |
| 진보 P/R/F1 | 0.673 / 0.771 / 0.719 | 0.6398 / 0.7863 / 0.7055 |
| 중립 P/R/F1 | 0.793 / 0.660 / 0.720 | 0.8108 / 0.5911 / 0.6838 |
| 보수 P/R/F1 | 0.680 / 0.741 / 0.709 | 0.6545 / 0.7530 / 0.7003 |

Confusion Matrix (행=실제, 열=예측 — progressive/neutral/conservative):

```
[[103   8  20]
 [ 37 120  46]
 [ 21  20 125]]
```

전체 classification_report (digits=4)는
`1_political_classifier/results/classification_report.txt` 참고.

**결론:** 같은 테스트셋에서 정확도가 논문 대비 2.00%p 낮게 재현됨. 클래스별 경향
(중립은 정밀도 높고 재현율 낮음 — 실제 중립 기사가 진보/보수로 새는 경향)은 논문과
일치하지만 정확한 수치는 재현되지 않음. 원인 후보: 라이브러리 버전 차이(현재 환경
`transformers` 5.3.0, 원 학습 시점과 다를 가능성), 또는 title+content 결합 방식 등
전처리 미세 차이. 모델 자체가 손상된 것은 아니다.

---

## 2. 클러스터링 검증

- 파이프라인: `clusterer.py` (= `modules/clusterer.py` 원본, 무수정. TF-IDF word+char
  + UMAP + HDBSCAN)
- 데이터: `news_daily_accum.jsonl` (= `data/1_crawled/daily_accum.jsonl`, 1,307건,
  2026-07-03~28. 이전 검증(398건, 2026-07-23까지)보다 훨씬 두터운 일별 누적 데이터 —
  하루 단위 크롤링을 여러 날 반복 누적해서 만들었다). 최근 6일(07-23~07-28)이
  176~239건/일로 실제 운영 규모에 가까운 두터운 표본을 제공한다.
- 검증 스크립트: 두 종류를 함께 제공한다.
  - `evaluate_clustering_sklearn_fallback.py` — **이번에 실제로 실행해 아래 결과를
    얻은 스크립트.** `clusterer.py`와 동일한 벡터화/파라미터/일관성 검사 로직을
    그대로 복제하되, 외부 `hdbscan` 패키지 대신 scikit-learn 1.8.0 내장
    `sklearn.cluster.HDBSCAN`(동일 min_cluster_size/min_samples/metric/
    cluster_selection_method/epsilon 파라미터)을 사용했다.
    **이유:** 이 패키지를 만든 환경의 venv에서 `hdbscan==0.8.41` +
    `numpy==2.4.3` 조합이 `DLL load failed` 오류로 깨져 있었고, 이 PC의
    Application Control Policy 때문에 pip로 재설치/다운그레이드가 불가능했다.
    scikit-learn 내장 HDBSCAN은 별도 설치가 필요 없어 우회책으로 사용했다 —
    알고리즘은 사실상 동일하지만 구현체가 다르므로 프로덕션의 외부 `hdbscan`
    패키지와 완전히 동일한 바이너리는 아니라는 점을 밝혀둔다.
  - `evaluate_clustering_original_hdbscan.py` +
    `evaluate_clustering_adjusted_original_hdbscan.py` — `clusterer.py`를 그대로
    import해서 쓰는 원본 버전. 외부 `hdbscan` 패키지가 정상 동작하는 환경(이
    패키지를 만든 환경과 달리)이라면 이 두 스크립트가 프로덕션 코드를 가장 정확히
    재현한다. baseline 스크립트를 먼저 실행하면 `_by_day_original/`에 날짜별
    입력 파일과 `baseline_summary.json`이 생기고, adjusted 스크립트가 이를
    읽어서 비교표를 만든다.

### 날짜별 결과 (evaluate_clustering_sklearn_fallback.py 실행 결과)

| 날짜 | 기사수 | baseline 클러스터/노이즈 | adjusted 클러스터/노이즈 | adjusted Silhouette |
|---|---|---|---|---|
| 07-03 | 10 | 0개 / 100.0% | 0개 / 100.0% | - |
| 07-10 | 4 | 0개 / 100.0% | 0개 / 100.0% | - |
| 07-13 | 6 | 1개 / 50.0% | 1개 / 50.0% | - |
| 07-15 | 4 | 0개 / 100.0% | 0개 / 100.0% | - |
| 07-16 | 5 | 0개 / 100.0% | 0개 / 100.0% | - |
| 07-21 | 6 | 0개 / 100.0% | 1개 / 50.0% | - |
| **07-22** | **79** | 2개 / 48.1% | **5개 / 24.1%** | 0.7035 |
| **07-23** | **239** | 0개 / 100.0% | **10개 / 38.9%** | 0.6922 |
| **07-24** | **185** | 2개 / 77.8% | **13개 / 24.3%** | 0.6854 |
| **07-25** | **176** | 2개 / 65.3% | **13개 / 21.6%** | 0.5712 |
| **07-26** | **192** | 0개 / 100.0% | **14개 / 21.9%** | 0.6609 |
| **07-27** | **181** | 0개 / 100.0% | **10개 / 44.8%** | 0.7686 |
| **07-28** | **197** | 1개 / 88.3% | **11개 / 45.7%** | 0.7186 |

(기사 4건 미만인 날은 제외 — 원본 daily_accum.jsonl에는 07-04~09,
07-12, 07-14, 07-20에도 1~3건씩 있으나 클러스터링 대상이 되지 못함)

### 요약 (baseline = clusterer.py 원본 파라미터, min_cluster_size=max(4, n·10%), consistency=0.7)

- 전체 13일 평균: **클러스터 0.62개/일**, **노이즈 86.9%**, Silhouette 0.8602(계산 가능했던 3일 기준)
- 기사 50건 이상인 날만(7일, 실제 운영 규모에 가까움): **클러스터 1.00개/일**, **노이즈 82.8%**, Silhouette 0.8602

### 요약 (adjusted = min_cluster_size=max(3, n·3%), consistency=0.5)

- 전체 13일 평균: **클러스터 6.00개/일**, **노이즈 55.5%**, Silhouette 0.6858(계산 가능했던 7일 기준)
- 기사 50건 이상인 날만(7일): **클러스터 10.86개/일**, **노이즈 31.6%**, Silhouette 0.6858

### ARI / NMI

계산하지 않음 — 사람이 직접 같은 이슈끼리 묶은 정답셋(50~100건)이 아직 없다
(선택 항목, 이번 범위에서 제작하지 않았다). 필요하면 `news_daily_accum.jsonl`에서
50~100건을 뽑아 수작업 라벨링한 뒤 `adjusted_rand_score` / `normalized_mutual_info_score`로
계산하면 된다.

### 결론

논문은 "일 8~15개 클러스터, 노이즈 15~25%"라고 주장한다.

- **배포된 `clusterer.py`의 원본 파라미터**로는 실제 운영 규모(50~239건/일)에서
  클러스터가 거의 만들어지지 않고(0~2개, 평균 1.00개) 48~100%(평균 82.8%)가
  노이즈로 버려진다 — 논문 주장과 크게 어긋난다.
- **파라미터를 완화하면**(min_cluster_size 10%→3%, consistency 0.7→0.5) 클러스터
  개수는 **평균 10.86개/일로 논문 범위(8~15개) 안에 들어온다.** 다만 노이즈
  비율(평균 31.6%)은 여전히 논문 주장(15~25%)보다 다소 높다. 클러스터가 형성될
  때의 Silhouette Score는 0.57~0.77(평균 0.69)로 양호한 편이다.
- 이번에는 표본이 6~7일(2026-07-22~28, 최근 연속 6일 176~239건 + 07-22 79건)로,
  이전 검증(2일치만 50건 이상)보다 훨씬 신뢰할 수 있는 표본이다. 결론은 이전
  검증과 방향이 같다: `min_cluster_size`/consistency 임계값이 실사용 규모 대비
  과도하게 엄격한 것이 노이즈 과다의 주된 원인으로 보이며, 파라미터를 완화하면
  논문이 주장하는 클러스터 개수 범위에는 근접하지만 노이즈 비율은 여전히 논문
  주장보다 높다.

---

## 3. 데이터 요약

- `news_daily_accum.jsonl`: 1,307건, 2026-07-03~28 (하루 단위 누적 크롤링,
  `crawl_daily.py`로 여러 날 반복 실행해 축적)
- 최근 6일(07-23~07-28) 176~239건/일 — 실제 운영 규모에 가까운 두터운 표본
- 언론사: 서울신문(248) / 세계일보(168) / 한국일보(154) / 조선일보(149) /
  중앙일보(141) / 동아일보(129) / 경향신문(111) / 한겨레(110) / 국민일보(83) /
  오마이뉴스(14) — 화이트리스트 언론사만 확인됨
- `published_at` 결측 1건(0.08%, it.donga.com — 네이버 뉴스가 아닌 URL이라 날짜
  셀렉터가 못 잡음, 정상적 예외), 나머지 1,306건 모두 2026-07-03~28 범위 안(연도
  오류·미래 날짜 없음)
