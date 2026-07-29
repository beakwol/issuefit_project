"""
전체 파이프라인 자동 실행: 크롤링 -> 클러스터링 -> 분류 -> 요약 -> Streamlit 앱 실행.

python run_all.py 한 번으로 pipeline.py의 1~4단계를 순서대로 돌리고,
성공하면 이어서 streamlit run app.py 까지 띄운다.

마지막 크롤링(data/1_crawled/news.jsonl 갱신 시각 기준)이 1시간 이내라면
파이프라인을 다시 돌리지 않고 바로 앱만 띄운다 (짧은 간격으로 반복 실행할 때
불필요한 재크롤링/재처리를 피하기 위함). --force 를 주면 1시간 이내여도
파이프라인을 강제로 재실행한다.

pipeline.py가 받는 옵션은 그대로 전달할 수 있다. 예:
    python run_all.py --device cpu --skip-summarize
    python run_all.py --steps 2,3,4        (크롤링은 건너뛰고 나머지만)

데이터만 준비하고 앱은 띄우지 않으려면 --no-app 을 추가한다:
    python run_all.py --no-app
"""
import argparse
import os
import subprocess
import sys
import time

NEWS_JSONL_PATH = "data/1_crawled/news.jsonl"
SKIP_THRESHOLD_SECONDS = 60 * 60  # 1시간


def _seconds_since_last_crawl():
    """마지막 크롤링(news.jsonl 갱신) 후 경과 시간(초). 파일이 없으면 None."""
    if not os.path.exists(NEWS_JSONL_PATH):
        return None
    return time.time() - os.path.getmtime(NEWS_JSONL_PATH)


def main():
    parser = argparse.ArgumentParser(
        description="크롤링~요약~앱 실행을 한 번에 처리 (나머지 옵션은 pipeline.py로 그대로 전달)",
        add_help=False,
    )
    parser.add_argument("--no-app", action="store_true", help="파이프라인만 실행하고 Streamlit 앱은 띄우지 않음")
    parser.add_argument("--force", action="store_true", help="마지막 크롤링이 1시간 이내여도 파이프라인을 강제로 재실행")
    args, pipeline_args = parser.parse_known_args()

    elapsed = _seconds_since_last_crawl()
    skip_pipeline = (not args.force) and elapsed is not None and elapsed < SKIP_THRESHOLD_SECONDS

    if skip_pipeline:
        print(f"마지막 크롤링이 {elapsed / 60:.0f}분 전(1시간 이내)이라 파이프라인을 건너뛰고 바로 앱을 띄웁니다.")
        print("    (강제로 다시 돌리려면 --force 를 추가하세요)")
    else:
        print("=" * 70)
        print("1/2 단계: 전체 파이프라인 실행 (크롤링 -> 클러스터링 -> 분류 -> 요약)")
        print("=" * 70)
        result = subprocess.run([sys.executable, "pipeline.py", *pipeline_args])
        if result.returncode != 0:
            print(f"\n파이프라인이 실패했습니다 (exit code {result.returncode}). 앱을 실행하지 않습니다.")
            sys.exit(result.returncode)

    if args.no_app:
        print("\n--no-app 옵션이 지정되어 앱은 실행하지 않습니다.")
        return

    print("\n" + "=" * 70)
    print("2/2 단계: Streamlit 앱 실행 (streamlit run app.py)")
    print("=" * 70)
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])


if __name__ == "__main__":
    main()
