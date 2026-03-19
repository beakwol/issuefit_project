"""
IssueFit 파이프라인 데이터 API
- data/3_classified/classified.jsonl + data/4_summarized/summaries.json
  → GET /api/issues, GET /api/issues/{id}
- React Figma UI (localhost:5174)에서 소비
"""

import os
import json
from pathlib import Path
from collections import defaultdict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="IssueFit API", version="0.1.0")

# React 개발 서버
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path(__file__).resolve().parent / "data"
CLASSIFIED_PATH = DATA_DIR / "3_classified" / "classified.jsonl"
SUMMARIES_PATH = DATA_DIR / "4_summarized" / "summaries.json"


def _load_classified():
    """classified.jsonl 로드, cluster_id >= 0 만, 리스트 반환."""
    if not CLASSIFIED_PATH.exists():
        return []
    articles = []
    with open(CLASSIFIED_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            articles.append(json.loads(line))
    return [a for a in articles if a.get("cluster_id") is not None and a.get("cluster_id") >= 0]


def _load_summaries():
    """summaries.json 로드."""
    if not SUMMARIES_PATH.exists():
        return {}
    with open(SUMMARIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _stance_to_leaning(stance: str) -> str:
    """progressive → left, conservative → right, neutral → center"""
    m = {"progressive": "left", "conservative": "right", "neutral": "center"}
    return m.get((stance or "").lower(), "center")


def _build_issues():
    """classified + summaries 조합해 UI용 이슈 리스트 생성."""
    articles = _load_classified()
    summaries = _load_summaries()

    # cluster_id별로 기사 묶기
    by_cluster: dict[int, list] = defaultdict(list)
    for a in articles:
        cid = int(a["cluster_id"])
        by_cluster[cid].append(a)

    issues = []
    for cid in sorted(by_cluster.keys()):
        cluster_articles = by_cluster[cid]
        first = cluster_articles[0]
        label = first.get("cluster_label") or f"이슈 {cid}"
        thumb = first.get("thumbnail") or ""
        if not thumb and cluster_articles:
            for a in cluster_articles:
                if a.get("thumbnail"):
                    thumb = a["thumbnail"]
                    break

        sum_data = summaries.get(str(cid), {}) or {}
        sum_inner = sum_data.get("summaries") or {}
        overall = sum_inner.get("overall") or ""
        progressive = sum_inner.get("progressive") or ""
        conservative = sum_inner.get("conservative") or ""
        neutral = sum_inner.get("neutral") or ""

        # 성향별 개수
        pro = sum(1 for a in cluster_articles if (a.get("political_stance") or "").lower() == "progressive")
        con = sum(1 for a in cluster_articles if (a.get("political_stance") or "").lower() == "conservative")
        neu = sum(1 for a in cluster_articles if (a.get("political_stance") or "").lower() == "neutral")
        total = pro + con + neu or 1
        dist = {
            "left": round(100 * pro / total) if total else 0,
            "center": round(100 * neu / total) if total else 0,
            "right": round(100 * con / total) if total else 0,
        }

        # 기사 목록 (UI Article 형식)
        ui_articles = []
        for i, a in enumerate(cluster_articles):
            ui_articles.append({
                "id": a.get("url") or f"art-{cid}-{i}",
                "title": a.get("title") or "(제목 없음)",
                "url": a.get("url") or "#",
                "political_leaning": _stance_to_leaning(a.get("political_stance")),
            })

        issues.append({
            "id": str(cid),
            "cluster_label": label,
            "thumbnail": thumb or "https://images.unsplash.com/photo-1504711434969-e33886168f5c?w=800&q=80",
            "common_facts": [],
            "overall_summary": overall,
            "left_summary": progressive,
            "center_summary": neutral,
            "right_summary": conservative,
            "articles": ui_articles,
            "political_distribution": dist,
        })

    return issues


@app.get("/api/issues")
def get_issues():
    """이슈 목록 (캐러셀/메인용)."""
    issues = _build_issues()
    return {"issues": issues}


@app.get("/api/issues/{issue_id}")
def get_issue(issue_id: str):
    """이슈 상세 (cluster_id)."""
    issues = _build_issues()
    for i in issues:
        if i["id"] == issue_id:
            return i
    raise HTTPException(status_code=404, detail="이슈를 찾을 수 없습니다.")


@app.get("/api/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
