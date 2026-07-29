# IssueFit · 정치 뉴스 다관점 요약 시스템

> **하나의 정치 이슈를 진보·중도·보수 세 가지 시선으로 동시에 읽는다.**
> 균형 잡힌 11개 언론사에서 기사를 수집하고, 이슈별로 묶은 뒤,
> KoBigBird 분류기와 LLM 요약기로 관점별 요약을 자동 생성합니다.

[![Python](https://img.shields.io/badge/Python-3.10-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg)](https://www.docker.com/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#-라이선스)

---

## 목차

1. [프로젝트 소개](#-프로젝트-소개)
2. [핵심 특징](#-핵심-특징)
3. [시스템 구조](#️-시스템-구조)
4. [폴더 구조](#-폴더-구조)
5. [빠른 시작 (Docker)](#-빠른-시작--docker-권장)
6. [로컬 직접 실행](#-로컬-직접-실행)
7. [파이프라인 단계별 실행](#-파이프라인-단계별-실행)
8. [Streamlit UI 사용법](#-streamlit-ui-사용법)
9. [환경 변수 (.env)](#-환경-변수-env)
10. [데이터 흐름과 스키마](#-데이터-흐름과-스키마)
11. [문제 해결 (FAQ)](#-문제-해결-faq)
12. [라이선스](#-라이선스)

---

## 📌 프로젝트 소개

**IssueFit** 은 정치 뉴스를 단순히 모아 보여주는 데 그치지 않고, **동일한 사건을 서로 다른 정치 성향의 언론사가 어떻게 보도하는지** 한 화면에서 비교할 수 있도록 만든 분석 도구입니다.

같은 이슈를 진보·중도·보수 세 관점에서 자동 요약함으로써,

- 한쪽 입장에만 노출되는 **뉴스 편식**을 줄이고,
- 보도 프레임 차이를 직관적으로 비교하여 **미디어 리터러시**를 키우며,
- 정치 이슈의 **빠른 파악**을 돕습니다.

| 항목 | 내용 |
|------|------|
| 분류 모델 | **KoBigBird-BERT + TextCNN** (3-class: 진보 / 중립 / 보수) |
| 분류 정확도 | Test Accuracy **71.6%** (Val 71.6%) |
| 요약 LLM | **Ollama gemma2:2b** (로컬 추론) |
| 수집 언론사 | 진보 4 · 중도 3 · 보수 4 = **총 11곳 균형 수집** |
| UI | Streamlit (다크 테마, 대시보드 포함) |

---

## ✨ 핵심 특징

**🎯 균형 잡힌 데이터 수집**
정치 성향을 사전에 라벨링한 11개 주요 언론사 (한겨레·경향·오마이·프레시안 / 한국·서울·세계 / 조선·중앙·동아·국민)에서 기사를 수집하여, 한쪽으로 편향되지 않은 학습·분석 데이터를 확보합니다.

**🧩 비지도 이슈 클러스터링**
TF-IDF + UMAP 차원 축소 + HDBSCAN 밀도 기반 클러스터링으로, **사전 정의된 카테고리 없이도** 비슷한 사건끼리 자동으로 묶입니다.

**🧠 한국어 특화 정치 성향 분류기**
긴 한국어 뉴스 본문 처리에 강한 KoBigBird (max_length 1024) 위에 TextCNN을 얹어 진보/중립/보수를 분류합니다.

**🗣️ 다관점 LLM 요약**
같은 이슈에 대해 진보·보수·중립·전체 4가지 시점의 요약을 각각 3문장으로 생성합니다.

**🐳 즉시 실행 가능한 Docker 환경**
`docker compose up -d` 한 줄로 Streamlit 앱·Ollama 서버·모델 자동 다운로드까지 처리됩니다.

---

## 🏗️ 시스템 구조

```
   ┌──────────────────┐
   │ ① 크롤링          │  modules/clawler_ver2.py (crawl_daily.py 또는 pipeline.py)
   │ NAVER API + 11개  │  → data/1_crawled/daily_accum.jsonl (전체 누적, crawled_date 태그)
   │ 균형 언론사 수집   │  → data/1_crawled/news.jsonl (그중 최신 crawled_date 배치만)
   └─────────┬────────┘
             ▼
   ┌──────────────────┐
   │ ② 클러스터링       │  modules/clusterer.py
   │ TF-IDF → UMAP →   │  → data/2_clustered/clustered.jsonl
   │ HDBSCAN           │
   └─────────┬────────┘
             ▼
   ┌──────────────────┐
   │ ③ 정치성향 분류    │  modules/classifier.py
   │ KoBigBird+TextCNN │  → data/3_classified/classified.jsonl
   │ 진보/중립/보수    │
   └─────────┬────────┘
             ▼
   ┌──────────────────┐
   │ ④ 다관점 요약      │  modules/summarizer.py
   │ Ollama gemma2:2b  │  → data/4_summarized/summaries.json
   │ 4가지 관점        │
   └─────────┬────────┘
             ▼
   ┌──────────────────┐
   │ ⑤ Streamlit UI    │  app.py
   │ 이슈 탐색·대시보드 │  → http://localhost:8501
   └──────────────────┘
```

> `python run_all.py` 하나로 ①~⑤를 순서대로 실행 (Docker가 아닌 로컬 실행 기준). 단, 마지막 크롤링이 1시간 이내면 ①~④는 건너뛰고 바로 ⑤ Streamlit UI 만 띄운다. 자세한 옵션은 [로컬 직접 실행](#-로컬-직접-실행) 참고.

---

## 📁 폴더 구조

```
issuefit_project/
├── app.py                      # Streamlit 웹 UI (읽기 전용 - 파이프라인을 직접 실행하지 않음)
├── pipeline.py                 # 1~4단계 통합 실행 CLI
├── run_all.py                  # 파이프라인 + Streamlit 앱을 명령어 한 번으로 실행
├── crawl_daily.py              # 경량 크롤러 (torch/sklearn 등 무거운 의존성 불필요, 크론용)
├── requirements.txt            # Python 의존성 (전체)
├── requirements-crawler.txt    # crawl_daily.py 전용 최소 의존성
│
├── modules/                    # 핵심 모듈
│   ├── __init__.py
│   ├── clawler_ver2.py         # ① 11개 언론사 균형 크롤러 + 누적/최신배치 선택 헬퍼
│   ├── clusterer.py            # ② TF-IDF + UMAP + HDBSCAN
│   ├── classifier.py           # ③ KoBigBird + TextCNN 분류기
│   └── summarizer.py           # ④ Ollama 다관점 요약기
│
├── models/
│   ├── kobigbird-bert-base/    # 분류기 베이스 모델 (tokenizer 등, 가중치는 별도 배치)
│   └── political_classifier/   # 파인튜닝된 분류 모델 (config·tokenizer만 포함)
│       ├── config.json
│       ├── label_mapping.json
│       ├── model.safetensors   #  ⚠️ 별도 다운로드 필요 (460MB)
│       └── tokenizer/
│
├── data/                       # 파이프라인 단계별 산출물
│   ├── 1_crawled/
│   │   ├── daily_accum.jsonl       # 전체 누적 크롤링 저장소 (crawled_date 태그, url 중복 제거)
│   │   ├── daily_accum_log.jsonl   # 실행별 로그 (run_date, new_articles, total_accumulated)
│   │   └── news.jsonl              # daily_accum.jsonl 중 최신 crawled_date 배치 (step2 입력)
│   ├── 2_clustered/clustered.jsonl
│   ├── 3_classified/classified.jsonl
│   ├── 3_classified/test_classified.jsonl   # UI 테스트용
│   └── 4_summarized/summaries.json
│
├── docs/
│   ├── paper_summary.md        # 논문 기반 설계 노트
│   └── figma_design_brief.md   # Figma AI 디자인 프롬프트
│
├── validation_package/         # 외부 전달/검증용 독립 패키지 (분류기·클러스터링 코드+모델+평가 결과 사본)
│
├── Dockerfile                  # 앱 컨테이너 빌드
├── docker-compose.yml          # 로컬 빌드용 (앱+Ollama)
├── docker-compose.hub.yml      # Docker Hub 이미지 사용
├── .dockerignore
├── .env.example                # 환경 변수 템플릿
└── .gitignore
```

---

## 🐳 빠른 시작 — Docker (권장)

다른 PC에서도 별도 환경 구성 없이 바로 실행할 수 있습니다.

### 사전 요구사항

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### 1단계 — 환경 변수 준비

```bash
cp .env.example .env
# .env 를 열어 NAVER_CLIENT_ID, NAVER_CLIENT_SECRET 입력
# (크롤링을 직접 돌릴 때만 필요. UI만 둘러볼 거면 비워둬도 OK)
```

### 2단계 — 컨테이너 실행

```bash
# Docker Hub에 올라간 이미지 사용 (모델 포함, 빌드 불필요)
docker compose -f docker-compose.hub.yml up -d

# 또는 직접 빌드 (model.safetensors 를 models/ 에 둔 상태)
# ⚠️ 직접 빌드 시 model.safetensors 가 미리 배치되어 있어야 합니다.
#    아래 "로컬 직접 실행 > 2. 모델 파일 배치" 섹션을 먼저 참고하세요.
docker compose up -d --build
```

최초 실행 시 자동 수행:
- Python 앱 이미지 빌드 (~5–10분, 직접 빌드 시)
- Ollama 서버 시작 + 헬스체크
- `gemma2:2b` 모델 자동 다운로드 (~1.6GB, 한 번만)

### 3단계 — 브라우저 접속

http://localhost:8501

### 파이프라인 실행

```bash
# 1·3·4단계 (크롤링 → 분류 → 요약) 한 번에
docker compose exec app python pipeline.py --steps 1,3,4

# 특정 단계만
docker compose exec app python pipeline.py --steps 4
```

### 종료 / 로그

```bash
docker compose down            # 중지 (모델 데이터는 볼륨에 유지됨)
docker compose logs -f app     # 앱 로그 실시간 확인
```

---

## 💻 로컬 직접 실행

Docker 없이 호스트에 직접 설치하는 방법입니다.

### 1. 의존성 설치

```bash
# (선택) 가상환경
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Python 패키지
pip install -r requirements.txt

# Ollama (로컬 LLM)
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma2:2b
```

### 2. 모델 파일 배치

`models/political_classifier/model.safetensors` (≈460MB) 는 GitHub 용량 제한으로 저장소에 포함되지 않습니다. 아래 방법으로 준비하세요.

```
models/political_classifier/
├── config.json            ✅ 포함됨
├── label_mapping.json     ✅ 포함됨
├── model.safetensors      ⚠️ 직접 배치 필요
└── tokenizer/             ✅ 포함됨
```

#### Docker Hub 이미지에서 추출

Docker Hub에 올라간 `beakwol/issuefit:latest` 이미지에 모델이 포함되어 있어, 컨테이너에서 모델 파일만 꺼내올 수 있습니다.

```bash
# 임시 컨테이너 생성 → 모델 파일 복사 → 컨테이너 제거
docker create --name issuefit-tmp beakwol/issuefit:latest
docker cp issuefit-tmp:/app/models/political_classifier/model.safetensors \
          models/political_classifier/model.safetensors
docker rm issuefit-tmp
```

### 3. 환경 변수

```bash
cp .env.example .env
# NAVER API 키, Ollama 설정 등을 채워 넣습니다.
```

### 4. 실행

```bash
# 가장 간단한 방법: 크롤링부터 앱 실행까지 한 번에
python run_all.py
# → 마지막 크롤링(data/1_crawled/news.jsonl 기준)이 1시간 이내면
#   파이프라인은 건너뛰고 바로 앱만 띄운다. 강제로 다시 돌리려면:
python run_all.py --force
# 데이터만 준비하고 앱은 띄우지 않으려면:
python run_all.py --no-app

# 또는 단계별로 직접 제어
python pipeline.py --steps 1,2,3,4
streamlit run app.py

# 무거운 의존성 없이 크롤링(누적)만 따로 돌리고 싶다면 (크론 등)
python crawl_daily.py
```

---

## 🚀 파이프라인 단계별 실행

`pipeline.py` 는 `--steps` 옵션으로 원하는 단계만 골라 실행할 수 있습니다.

### Step 1 · 크롤링

```bash
python pipeline.py --steps 1 \
  --keywords "국회" "대통령" "여야" \
  --max-articles 100
```

- 11개 언론사에서 키워드별 기사를 균형 수집 (성향 라벨 자동 부여), 부족하면 전체 언론사 → 키워드 확장 순으로 자동 보완
- url 기준 중복 제거 후 `data/1_crawled/daily_accum.jsonl` 에 append (크롤링된 날짜를 `crawled_date` 로 태그, 실행 로그는 `daily_accum_log.jsonl`)
- 그중 **가장 최근 `crawled_date` 배치만** 골라 `data/1_crawled/news.jsonl` 로 내보냄 → Step 2 이후는 이 파일을 입력으로 사용
  - 오늘 크롤링분이 있으면 오늘 것, 없으면(예: 이번 실행에서 수집 결과가 0건) 자동으로 마지막 크롤링 성공 날짜의 기사로 대체됨
- 옵션: `--all-sources` (필터 해제) · `--no-balanced` (균형 모드 비활성화)
- **`crawl_daily.py`**: 위와 동일한 누적 로직을 공유하는 경량 버전. torch/sklearn 등 무거운 의존성 없이 `requests`/`beautifulsoup4`/`python-dotenv` 만으로 실행 가능해서, 무거운 ML 서버가 아닌 곳(크론 등)에서 크롤링만 주기적으로 돌릴 때 사용한다.

### Step 2 · 이슈 클러스터링

```bash
python pipeline.py --steps 2
```

- TF-IDF 벡터화 → UMAP 차원 축소 → HDBSCAN 밀도 클러스터링
- 출력 → `data/2_clustered/clustered.jsonl`
- 의존성: `umap-learn`, `hdbscan` 설치 필요

### Step 3 · 정치 성향 분류

```bash
python pipeline.py --steps 3 \
  --model-dir models/political_classifier \
  --device cuda \
  --batch-size 32
```

- KoBigBird-BERT + TextCNN 모델로 진보/중립/보수 3-class 분류
- 출력 → `data/3_classified/classified.jsonl`
- 옵션: `--device cpu` (GPU 없는 경우) · `--mock-classify` (모델 없이 통과시 테스트용)

### Step 4 · 다관점 요약

```bash
python pipeline.py --steps 4 \
  --ollama-model gemma2:2b
```

- 클러스터별로 진보·보수·중립·전체 관점의 3문장 요약 생성
- 출력 → `data/4_summarized/summaries.json`
- 옵션: `--skip-summarize` (Ollama 없을 때 플레이스홀더 생성)

### 통합 실행 예시

새 데이터로 처음부터 끝까지 한 번에 돌리는 표준 방법:

```bash
python pipeline.py --steps all \
  --keywords "국회" "대통령" \
  --max-articles 50 \
  --model-dir models/political_classifier
```

> ✅ `--steps all` 은 `1,2,3,4` 와 같습니다. 1→2→3→4 가 모두 순서대로 실행되므로 데이터가 단계 사이에서 어긋날 일이 없습니다.

### 단계 의존성과 `--auto-deps`

각 단계는 직전 단계의 출력 파일을 입력으로 받습니다.

```
Step 1 (news.jsonl) → Step 2 (clustered.jsonl) → Step 3 (classified.jsonl) → Step 4 (summaries.json)
```

만약 중간 단계를 건너뛰면(예: `--steps 1,3,4`) Step 3 는 **새로 크롤링한 데이터가 아닌 기존 `clustered.jsonl`** 을 입력으로 받게 됩니다. 파이프라인은 이런 경우 자동으로 탐지하여 다음 중 하나로 동작합니다.

| 상황 | 기본 동작 | `--auto-deps` 켜면 |
|------|----------|--------------------|
| 입력 파일이 **없음** | `FileNotFoundError`로 중단 | 누락된 이전 단계를 자동 실행 |
| 입력이 더 이전 단계 출력보다 **오래됨 (stale)** | 경고만 출력하고 계속 진행 | 이전 단계를 다시 돌려서 갱신 |

```bash
# 클러스터링도 자동으로 같이 돌려달라
python pipeline.py --steps 1,3,4 --auto-deps

# 일부러 기존 클러스터 결과를 재사용하고 싶다면 옵션 없이 실행
# (경고는 뜨지만 그대로 진행)
python pipeline.py --steps 3,4
```

---

## 🎨 Streamlit UI 사용법

```bash
streamlit run app.py
# → http://localhost:8501
```

| 페이지 | 기능 |
|--------|------|
| **이슈 목록** | 클러스터링된 모든 정치 이슈를 카드 형태로 탐색 |
| **이슈 상세** | 선택한 이슈의 진보·보수·중립·전체 4가지 관점 요약 |
| **기사 목록** | 썸네일 + 원문 링크 + 성향 필터링 |
| **대시보드** | 성향 분포·언론사별 통계·시각화 차트 |
| **정보** | 프로젝트 개요와 사용 안내 |

사이드바의 **데이터 선택** 메뉴에서 `테스트 데이터` 를 고르면, 클러스터링이 끝나지 않은 상태에서도 미리 동작을 확인할 수 있습니다 (`data/3_classified/test_classified.jsonl` 사용).

---

## ⚙️ 환경 변수 (.env)

```bash
# ── 네이버 검색 API (크롤링 시 사용) ──
# 발급: https://developers.naver.com/apps/#/register
NAVER_CLIENT_ID=your_id
NAVER_CLIENT_SECRET=your_secret

# ── Ollama LLM ──
OLLAMA_BASE_URL=http://localhost:11434   # Docker 실행 시 자동 덮어쓰기
OLLAMA_MODEL=gemma2:2b                   # gemma2:9b 도 사용 가능 (5.4GB)

# ── 크롤링 동작 ──
MAX_ARTICLES_PER_KEYWORD=100
CRAWL_DELAY_SECONDS=0.5
```

---

## 📊 데이터 흐름과 스키마

### ① Crawled · `data/1_crawled/daily_accum.jsonl` → `news.jsonl`

`daily_accum.jsonl`(전체 누적 저장소)과 `news.jsonl`(최신 배치 사본)은 같은 행 구조를 쓴다. `crawled_date`는 accum 파일에만 붙는 태그로, 어느 배치가 최신인지 판단하는 데 쓰인다.

```json
{"title": "...", "content": "...", "url": "...", "published_at": "2026-07-29",
 "thumbnail": null, "source": "한겨레", "media_stance": "progressive",
 "crawled_date": "2026-07-29"}
```

### ② Clustered · `data/2_clustered/clustered.jsonl`

```json
{"title": "...", "content": "...", "cluster_id": 0, "cluster_label": "..."}
```

### ③ Classified · `data/3_classified/classified.jsonl`

```json
{"title": "...", "content": "...", "cluster_id": 0, "cluster_label": "...",
 "political_stance": "progressive", "stance_confidence": 0.83}
```

### ④ Summarized · `data/4_summarized/summaries.json`

```json
{
  "0": {
    "cluster_label": "...",
    "article_count": 12,
    "summaries": {
      "progressive": "...",
      "conservative": "...",
      "neutral": "...",
      "overall": "..."
    }
  }
}
```

---

## ❓ 문제 해결 (FAQ)

### Q: `app.py`를 실행하면 크롤링부터 자동으로 다 돌아가나요?
**A:** 아니요. `app.py`는 `data/3_classified/classified.jsonl`, `data/4_summarized/summaries.json`을 **읽기만** 하는 대시보드입니다. 새 데이터를 반영하려면 먼저 `python run_all.py`(또는 `python pipeline.py`)로 파이프라인을 돌려야 합니다.

### Q: 매일 크롤링했는데 앱에 최신 기사가 안 보여요.
**A:** 크롤링(`crawl_daily.py` 또는 파이프라인 Step 1)은 `data/1_crawled/news.jsonl`까지만 갱신합니다. 클러스터링·분류·요약(Step 2~4)을 다시 돌려야 `classified.jsonl`/`summaries.json`이 갱신되고 앱에 반영됩니다. `python run_all.py`를 쓰면 이 과정을 한 번에 처리합니다.

### Q: GPU가 없는데 분류 단계가 되나요?
**A:** 네. `--device cpu` 옵션을 쓰면 됩니다 (`python pipeline.py --steps 3 --device cpu`). 속도만 느려질 뿐 정상 동작합니다.

### Q: Ollama 없이 테스트하려면?
**A:** `--skip-summarize` 옵션을 쓰면 요약 대신 플레이스홀더 `summaries.json`을 생성합니다. 분류만 건너뛰고 싶다면 `--mock-classify`(모델 없이 전부 neutral로 통과)를 쓰세요.

### Q: 클러스터링은 왜 별도 단계인가요?
**A:** `umap-learn`, `hdbscan` 등 크롤링과 별개인 무거운 의존성이 필요하고, 데이터 양에 따라 하이퍼파라미터(`min_cluster_size` 등) 튜닝이 필요할 수 있어 독립 단계로 분리했습니다.

### Q: 네이버 API 키가 꼭 필요한가요?
**A:** 크롤링(Step 1, `crawl_daily.py` 포함)에는 필요합니다. 이미 만들어진 데이터로 UI만 둘러보거나 Step 2~4만 재실행할 거라면 필요 없습니다.

### Q: `validation_package/` 폴더는 뭔가요?
**A:** 분류기·클러스터링 검증 결과를 외부에 전달하기 위해 코드·모델·평가 데이터를 한 곳에 모아둔 독립 패키지입니다. 앱 실행에는 쓰이지 않으며, 자체 `README.md`/`requirements.txt`를 따로 갖고 있습니다.

---

## 🤝 기여

문제를 발견하거나 개선 아이디어가 있으면 이슈를 등록해주세요!

---

## 📄 라이선스

MIT License

---

**IssueFit** | Made with ❤️