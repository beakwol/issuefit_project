"""
하루 단위 정치 뉴스 크롤링 스크립트 (독립 실행용 - 무거운 ML 의존성 불필요).

매일 1회 실행해서 그날 수집분을 data/1_crawled/daily_accum.jsonl 에 이어붙인다
(url 기준 중복 제거). 목적: 클러스터링 baseline(clusterer.py 원본 파라미터) 재검증을
위해 최소 5일, 가능하면 7일 이상의 "진짜" 일별 데이터를 모으는 것.
pipeline.py 의 기존 news.jsonl 은 건드리지 않는다 (별도 파일에 누적).

다른 PC에서 실행하려면 이 파일과 modules/clawler_ver2.py 두 개만 복사하고,
requirements-crawler.txt 의 패키지(requests, beautifulsoup4, python-dotenv)만
설치하면 된다 (modules 패키지의 __init__.py를 거치지 않고 clawler_ver2.py를
직접 로드하므로 torch/transformers/umap 등은 필요 없음).
"""
import os
import sys
import json
import importlib.util
from datetime import date

from dotenv import load_dotenv
load_dotenv()

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "clawler_ver2", os.path.join(_here, "modules", "clawler_ver2.py")
)
_clawler_ver2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_clawler_ver2)
PoliticsNewsCrawler = _clawler_ver2.PoliticsNewsCrawler

KEYWORDS = ['정치', '국회', '대통령', '여야', '정당', '선거', '정책', '법안', '국정감사', '여론조사']
MAX_PER_KEYWORD = 100
ACCUM_PATH = "data/1_crawled/daily_accum.jsonl"
LOG_PATH = "data/1_crawled/daily_accum_log.jsonl"


def load_existing():
    if not os.path.exists(ACCUM_PATH):
        return [], set()
    rows = [json.loads(l) for l in open(ACCUM_PATH, encoding="utf-8")]
    return rows, {r["url"] for r in rows if r.get("url")}


def main():
    client_id = os.getenv("NAVER_CLIENT_ID")
    client_secret = os.getenv("NAVER_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 이 .env 에 설정되어 있어야 합니다.")

    existing_rows, seen_urls = load_existing()
    crawler = PoliticsNewsCrawler(client_id, client_secret)

    new_rows = []
    for kw in KEYWORDS:
        articles = crawler.crawl_politics_news(
            keyword=kw, max_articles=MAX_PER_KEYWORD,
            allowed_sources_only=True, balanced_crawl=True,
        )
        for a in articles:
            url = a.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                new_rows.append({
                    "title": a.get("title") or "",
                    "content": a.get("content") or "",
                    "url": url,
                    "published_at": a.get("pubDate") or "",
                    "thumbnail": None,
                    "source": a.get("source"),
                    "media_stance": a.get("media_stance"),
                })

    with open(ACCUM_PATH, "a", encoding="utf-8") as f:
        for r in new_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    total = len(existing_rows) + len(new_rows)
    log_entry = {
        "run_date": date.today().isoformat(),
        "new_articles": len(new_rows),
        "total_accumulated": total,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

    print(f"[{log_entry['run_date']}] 신규 {len(new_rows)}건 추가 (누적 {total}건) -> {ACCUM_PATH}")


if __name__ == "__main__":
    main()
