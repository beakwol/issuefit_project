"""
하루 단위 정치 뉴스 크롤링 스크립트 (독립 실행용 - 무거운 ML 의존성 불필요).

매일 1회 실행해서 그날 수집분을 data/1_crawled/daily_accum.jsonl 에 이어붙이고
(url 기준 중복 제거, crawled_date 태그 부여), 그중 가장 최근 crawled_date
배치만 골라 data/1_crawled/news.jsonl 로 내보낸다. pipeline.py의 step2 이후
단계는 이 news.jsonl을 그대로 입력으로 쓴다 — 오늘 크롤링분이 있으면 오늘
것, 없으면(예: 이번 실행에서 수집 결과가 0건) 마지막으로 성공한 크롤링
날짜의 기사들이 자동으로 쓰인다.

pipeline.py를 --steps 1,2,3,4로 통째로 돌릴 때도 동일한 누적 저장소/선택
로직(modules/clawler_ver2.py의 crawl_with_fallback 등)을 공유하므로, 이
스크립트를 크론으로 따로 돌리든 pipeline.py로 한 번에 돌리든 news.jsonl은
항상 "가장 최근 크롤링된 날짜"의 기사만 담는다.

다른 PC에서 실행하려면 이 파일과 modules/clawler_ver2.py 두 개만 복사하고,
requirements-crawler.txt 의 패키지(requests, beautifulsoup4, python-dotenv)만
설치하면 된다 (modules 패키지의 __init__.py를 거치지 않고 clawler_ver2.py를
직접 로드하므로 torch/transformers/umap 등은 필요 없음).
"""
import os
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
load_accum = _clawler_ver2.load_accum
append_accum = _clawler_ver2.append_accum
select_latest_batch = _clawler_ver2.select_latest_batch
write_jsonl = _clawler_ver2.write_jsonl
crawl_with_fallback = _clawler_ver2.crawl_with_fallback

KEYWORDS = ['정치', '국회', '대통령', '여야', '정당', '선거', '정책', '법안', '국정감사', '여론조사']
MAX_PER_KEYWORD = 100
ACCUM_PATH = "data/1_crawled/daily_accum.jsonl"
LATEST_BATCH_PATH = "data/1_crawled/news.jsonl"


def main():
    client_id = os.getenv("NAVER_CLIENT_ID")
    client_secret = os.getenv("NAVER_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 이 .env 에 설정되어 있어야 합니다.")

    existing_rows, seen_urls = load_accum(ACCUM_PATH)
    crawler = PoliticsNewsCrawler(client_id, client_secret)

    raw_articles = crawl_with_fallback(crawler, KEYWORDS, MAX_PER_KEYWORD, balanced_crawl=True)

    today = date.today().isoformat()
    new_rows = []
    for a in raw_articles:
        if a["url"] and a["url"] not in seen_urls:
            seen_urls.add(a["url"])
            a["crawled_date"] = today
            new_rows.append(a)

    total = append_accum(new_rows, ACCUM_PATH, prev_total=len(existing_rows))

    latest_date, latest_batch = select_latest_batch(existing_rows + new_rows)
    write_jsonl(latest_batch, LATEST_BATCH_PATH)

    print(f"[{today}] 신규 {len(new_rows)}건 추가 (누적 {total}건) -> {ACCUM_PATH}")
    print(f"최신 배치: {latest_date} 기준 {len(latest_batch)}건 -> {LATEST_BATCH_PATH}")


if __name__ == "__main__":
    main()
