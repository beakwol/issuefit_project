# UI 데이터 참조 (IssueFit)

UI 제작 시 사용할 수 있는 데이터 소스와 필드 정의를 정리한 문서입니다.

---

## 1. 데이터 소스

| 용도 | 파일 경로 |
|------|-----------|
| 분류된 기사 (기본) | `data/3_classified/classified.jsonl` |
| 요약 결과 | `data/4_summarized/summaries.json` |
| 테스트용 분류 기사 | `data/3_classified/test_classified.jsonl` |

- UI는 위 JSONL/JSON 파일을 직접 읽어 표시합니다.
- 사이드바 등에서 "기본" / "테스트 데이터" 선택 시 위 경로 중 하나를 사용할 수 있습니다.

---

## 2. 기사 단위 필드 (classified.jsonl)

한 줄 = 한 기사(JSON 객체)입니다. UI에서 사용 가능한 필드는 다음과 같습니다.

| 필드 | 설명 | 비고 |
|------|------|------|
| `title` | 기사 제목 | 문자열 |
| `content` | 기사 본문(원문) | 문자열, 길 수 있음 |
| `published_at` | 발행일 | 문자열 (또는 `pubDate` 키로 올 수 있음, UI는 둘 다 처리 권장) |
| `source` | 언론사명 | 문자열 (예: 한겨레, 조선일보) |
| `url` | 기사 URL | 문자열, 원문 링크 |
| `thumbnail` | 썸네일 이미지 URL | 현재 대부분 `null`, 추후 크롤러에서 채울 수 있음 |
| `cluster_id` | 이슈(클러스터) ID | 정수 (노이즈는 -1) |
| `cluster_label` | 이슈 대표 라벨/제목 | 문자열 |
| `political_stance` | 정치 성향(분류 결과) | `progressive` \| `conservative` \| `neutral` \| `unknown` |
| `stance_confidence` | 성향 분류 신뢰도 | 0~1 실수 |
| `media_stance` | 언론사 성향 | `progressive` \| `moderate` \| `conservative` \| null |

---

## 3. 이슈(클러스터) 단위 요약 (summaries.json)

- **키**: 클러스터 ID 문자열 (예: `"0"`, `"1"`).
- **값**: 객체. 구조는 아래와 같습니다.

| 필드 | 설명 |
|------|------|
| `cluster_label` | 이슈 제목/대표 라벨 |
| `article_count` | 해당 이슈에 속한 기사 수 |
| `summaries` | 관점별 요약 객체 (아래 참조) |

### summaries 객체

| 키 | 설명 |
|----|------|
| `progressive` | 진보 관점 요약 텍스트 |
| `conservative` | 보수 관점 요약 텍스트 |
| `neutral` | 중립 관점 요약 텍스트 |
| `overall` | 전체 요약 텍스트 |

- 각 값이 `null`이거나 `"(요약 생략)"` 등 플레이스홀더일 수 있으므로, UI에서 "요약 없음"으로 처리하는 것이 좋습니다.

---

## 4. UI에서의 사용 예

- **이슈 목록**: `classified.jsonl`을 `cluster_id`, `cluster_label`로 그룹핑하고, `summaries.json`의 `cluster_label`, `article_count`를 함께 표시.
- **이슈 상세**: 특정 `cluster_id`로 기사 목록을 필터한 뒤, `summaries[cluster_id].summaries`의 4가지 요약(진보/보수/중립/전체)을 표시.
- **기사 카드**: `title`, `url`, `published_at`, `source`, `thumbnail`, `political_stance`, `stance_confidence` 등을 사용해 카드/리스트 구성.

---

## 5. 한글 라벨 매핑 (UI 표시용)

| 영문 키 | 한글 표시 |
|---------|-----------|
| `progressive` | 진보 |
| `conservative` | 보수 |
| `neutral` | 중립 |

---

이 문서를 기준으로 UI에서 필요한 필드와 경로를 참고하면 됩니다.
