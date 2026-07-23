# IssueFit 검증 보고서 (2026-07-23)

clean_ver 브랜치 기준으로 발견된 버그 수정 내역과, 정치성향 분류기 / 클러스터링 파이프라인을
실제 데이터로 재현 검증한 결과를 정리한다.

## 1. 수정한 버그

### 1.1 크롤러 이중 URL 인코딩 (`modules/clawler_ver2.py`)
- `params = {"query": quote(keyword), ...}` 상태에서 `requests`가 `params`를 넘길 때
  자체적으로 다시 URL 인코딩하기 때문에 키워드가 이중 인코딩되고 있었음.
- `quote(keyword)` → `keyword`로 수정 (미사용이 된 `quote` import도 제거).

### 1.2 네이버 뉴스 날짜 추출 버그 (`modules/clawler_ver2.py`)
- `_extract_date()`의 `.media_end_head_info_datestamp em` 셀렉터가 실제 날짜가 아니라
  "입력"/"수정" 라벨 텍스트를 그대로 반환하고 있었음 (실제 발행일은 형제 `span`의
  `data-date-time` 속성에 있음).
- 기존 샘플 40건 중 22건(55%)이 `published_at: "입력"`으로 깨져 있었음.
- `.media_end_head_info_datestamp_time._ARTICLE_DATE_TIME` 의 `data-date-time` 속성을
  사용하도록 수정. 수정 후 398건 재크롤링 결과 날짜 결측/오류 0건.

### 1.3 `modules/classifier.py` 파일 잘림 복구
- `classify_jsonl()`의 통계 출력부 이후(`label = se` 에서 파일이 끊김)와
  `if __name__ == "__main__":` CLI 블록이 통째로 누락되어 있었음.
- `main`/`refix` 브랜치의 동일 구간(두 브랜치에서 바이트 단위로 동일)과 대조해 복원.

## 2. 정치성향 분류기 검증 (최우선 과제)

- 모델: `models/political_classifier` (KoBigBird + TextCNN + Attention, 3-class)
- 모델 가중치(`model.safetensors`, 460MB)는 Docker Hub `beakwol/issuefit:latest` 이미지에서
  `docker create` + `docker cp`로 추출 (README에 문서화된 절차 그대로).
- 테스트셋: `docs/complete_test_stratified.csv` (라벨 있는 500건, label1 1~5 →
  progressive/neutral/conservative 매핑은 `docs/paper_summary.md` 4장 기준).
- 검증 스크립트: `evaluate_classifier.py`

### 결과: 논문 주장 vs 재현 결과

| 지표 | 논문 (test_accuracy 71.60%) | 재현 결과 |
|---|---|---|
| Accuracy | 71.60% | **69.60%** |
| Macro F1 | 0.7161 | 0.6965 |
| 진보 P/R/F1 | 0.673 / 0.771 / 0.719 | 0.640 / 0.786 / 0.706 |
| 중립 P/R/F1 | 0.793 / 0.660 / 0.720 | 0.811 / 0.591 / 0.684 |
| 보수 P/R/F1 | 0.680 / 0.741 / 0.709 | 0.655 / 0.753 / 0.700 |

Confusion Matrix (행=실제, 열=예측 — progressive/neutral/conservative):

```
논문:              재현:
[101  10  20]      [103   8  20]
[ 31 134  38]      [ 37 120  46]
[ 18  25 123]      [ 21  20 125]
```

**결론:** 같은 테스트셋에서 정확도가 논문 대비 2%p 낮게 재현됨. 클래스별 경향(중립은
정밀도 높고 재현율 낮음 — 실제 중립 기사가 진보/보수로 새는 경향)은 논문과 일치하지만
정확한 수치는 재현되지 않음. 원인 후보: 라이브러리 버전 차이(현재 환경 `transformers`
5.3.0, 원 학습 시점과 다를 가능성), 또는 title+content 결합 방식 등 전처리 미세 차이.
모델 자체가 손상된 것은 아님.

**운영 환경 관련 발견:** 분류기는 로드될 때마다 베이스 모델 `monologg/kobigbird-bert-base`를
HuggingFace Hub에서 받아온다 (fine-tuned 가중치인 `model.safetensors`만으로는 부족). 외부망이
제한된 환경 배포를 위해 `models/kobigbird-bert-base/`에 오프라인 번들(config, tokenizer,
`model.safetensors`, 438MB)을 준비해 `HF_HUB_OFFLINE=1` 상태에서 완전 오프라인 로드를
검증함. 이 폴더는 용량 문제로 git에는 올리지 않았으며 별도로 전달 필요.

## 3. 클러스터링 검증 (과제 2)

- 파이프라인: `modules/clusterer.py` (TF-IDF word+char + UMAP + HDBSCAN)
- 데이터: `data/1_crawled/news.jsonl` (본크롤링 398건, 2026-07-03~23 17일치.
  10개 키워드 × 100건, `balanced_crawl=True`)
- 검증 스크립트: `evaluate_clustering.py` (baseline), `evaluate_clustering_adjusted.py`
  (파라미터 완화 버전, `modules/clusterer.py`는 수정하지 않고 별도 구현)

### 날짜별 기사 분포
07-22(137건), 07-23(192건) 이틀에 전체의 82.7%가 몰려 있고 나머지 15일은 1~14건뿐
(네이버 API가 키워드당 최대 100건만 반환해서 최신 1~2일 위주로 수집됨 — 진짜 "일일 평균"을
내려면 하루 단위로 누적 크롤링이 필요함).

### 결과: baseline vs 파라미터 완화

| 날짜 | 기사수 | baseline 클러스터/노이즈 | 완화 버전 클러스터/노이즈 | 완화 버전 Silhouette |
|---|---|---|---|---|
| 07-03 | 11 | 0개 / 100% | 1개 / 36.4% | - |
| 07-21 | 14 | 0개 / 100% | 2개 / 14.3% | 0.448 |
| **07-22** | **137** | **1개 / 74.5%** | **8개 / 24.1%** | **0.796** |
| **07-23** | **192** | **1개 / 88.0%** | **9개 / 49.0%** | **0.699** |
| 나머지 5일(4~7건) | - | 0개 / 100% | 0개 / 100% | - |

- 9일 평균: baseline 0.22개 클러스터 / 95.8% 노이즈 → 완화 후 2.22개 / 69.3%
- 기사 50건 이상인 이틀만: baseline 1.00개 / 81.3% → 완화 후 **8.5개 / 36.6%**

**완화한 파라미터:** `min_cluster_size = max(4, n*10%)` → `max(3, n*3%)`,
consistency threshold `0.7` → `0.5` (`modules/clusterer.py` 자체는 미수정, 검증 스크립트
안에서만 별도 구현).

**결론:** 논문은 "일 8~15개 클러스터, 노이즈 15~25%"라고 주장하지만, 배포된
`clusterer.py`의 기본 파라미터로는 실제 하루 데이터(137~192건)에서 클러스터가 거의
안 만들어지고(0~1개) 74~88%가 노이즈로 버려진다. 파라미터를 완화하면 클러스터 개수는
논문 범위(8.5개, 8~15개 사이)에 들어오지만, 노이즈 비율(36.6%)은 여전히 논문 주장보다
높다. 클러스터가 형성될 때의 Silhouette Score는 0.70~0.80으로 양호. 표본이 이틀뿐이라
확정적이진 않으며, `min_cluster_size`/consistency 임계값이 실사용 규모 대비 과도하게
엄격했던 것이 노이즈 과다의 주된 원인으로 보인다.

## 4. 본크롤링 데이터 요약

- `data/1_crawled/news.jsonl`: 398건, 2026-07-03~23
- `media_stance` 분포: progressive 84 / moderate 174 / conservative 140 (결측 없음)
- `published_at` 결측/오류 0건 (날짜 버그 수정 확인)
- 언론사 9곳 확인 (11개 화이트리스트 중), 비정치 매체 유입 없음
