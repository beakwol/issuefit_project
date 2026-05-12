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
   │ ① 크롤링          │  modules/clawler_ver2.py
   │ NAVER API + 11개  │  → data/1_crawled/news.jsonl
   │ 균형 언론사 수집   │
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

---

## 📁 폴더 구조

```
issuefit_project/
├── app.py                      # Streamlit 웹 UI (메인 진입점)
├── pipeline.py                 # 1~4단계 통합 실행 CLI
├── requirements.txt            # Python 의존성
│
├── modules/                    # 핵심 모듈
│   ├── __init__.py
│   ├── clawler_ver2.py         # ① 11개 언론사 균형 크롤러
│   ├── clusterer.py            # ② TF-IDF + UMAP + HDBSCAN
│   ├── classifier.py           # ③ KoBigBird + TextCNN 분류기
│   └── summarizer.py           # ④ Ollama 다관점 요약기
│
├── models/
│   └── political_classifier/   # 분류 모델 (config·tokenizer만 포함)
│       ├── config.json
│       ├── label_mapping.json
│       ├── model.safetensors   #  ⚠️ 별도 다운로드 필요 (460MB)
│       └── tokenizer/
│
├── data/                       # 파이프라인 단계별 산출물
│   ├── 1_crawled/news.jsonl
│   ├── 2_clustered/clustered.jsonl
│   ├── 3_classified/classified.jsonl
│   ├── 3_classified/test_classified.jsonl   # UI 테스트용
│   └── 4_summarized/summaries.json
│
├── docs/
│   └── paper_summary.md        # 논문 기반 설계 노트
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
# 전체 파이프라인 (클러스터링 제외; 1·3·4단계)
python pipeline.py --steps 1,3,4

# Streamlit UI
streamlit run app.py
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

- 11개 언론사에서 키워드별 기사를 균형 수집 (성향 라벨 자동 부여)
- 출력 → `data/1_crawled/news.jsonl`
- 옵션: `--all-sources` (필터 해제) · `--no-balanced` (균형 모드 비활성화)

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

### ① Crawled · `data/1_crawled/news.jsonl`

```json
{"title": "...", "content": "...", "url": "...", "published_at": "...",
 "thumbnail": null, "source": "한겨레", "media_stance": "progressive"}
```

### ② Clustered · `data/2_clustered/clustered.jsonl`

```json
{"title": "...", "content": "...", "cluster_id": 0, "cluster_label": "..."}
```

### ③ Classified · `data/3_classified/clas