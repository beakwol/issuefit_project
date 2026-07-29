"""
IssueFit 전체 파이프라인
크롤링 -> 클러스터링 -> 분류 -> 요약

각 단계별로 폴더를 생성하여 JSON 파일 저장
"""

import os
import sys
import argparse
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 모듈 임포트
from modules.clawler_ver2 import (
    PoliticsNewsCrawler,
    load_accum,
    append_accum,
    select_latest_batch,
    write_jsonl,
    crawl_with_fallback,
    ACCUM_DEFAULT_PATH,
    LATEST_BATCH_DEFAULT_PATH,
)
from modules.classifier import PoliticalClassifier
from modules.summarizer import PoliticalNewsSummarizer
from modules.clusterer import cluster_news_articles


def create_directories():
    """
    단계별 디렉토리 생성
    
    data/
    ├── 1_crawled/
    ├── 2_clustered/
    ├── 3_classified/
    └── 4_summarized/
    """
    folders = [
        'data/1_crawled',
        'data/2_clustered',
        'data/3_classified',
        'data/4_summarized',
    ]
    
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"{folder}")


# ─────────────────────────────────────────────────────────────────
# 단계 의존성 검증 헬퍼
#
# 파이프라인 각 단계는 이전 단계의 출력을 입력으로 받는다.
# 사용자가 중간 단계를 건너뛰면(예: --steps 1,3,4) Step 1로 새로
# 만든 데이터가 Step 3의 입력에 반영되지 않은 채 stale 데이터로
# 작업하는 문제가 생긴다. 아래 헬퍼는 이를 탐지/경고/자동복구한다.
# ─────────────────────────────────────────────────────────────────

DEFAULT_PATHS = {
    '1': LATEST_BATCH_DEFAULT_PATH,
    '2': 'data/2_clustered/clustered.jsonl',
    '3': 'data/3_classified/classified.jsonl',
    '4': 'data/4_summarized/summaries.json',
}

STEP_NAMES = {
    '1': '크롤링',
    '2': '클러스터링',
    '3': '분류',
    '4': '요약',
}


def _is_stale(input_path: str, reference_path: str) -> bool:
    """input_path 가 reference_path 보다 오래되었으면 True."""
    if not os.path.exists(input_path) or not os.path.exists(reference_path):
        return False
    return os.path.getmtime(input_path) < os.path.getmtime(reference_path)


def _ensure_input_fresh(step, input_path, prev_step, executed, auto_deps,
                        run_prev_callable=None, reference_path=None):
    """
    Step `step` 실행 전에 입력 파일을 검증.

    Args:
        step: 현재 실행하려는 단계 번호 ('2','3','4')
        input_path: 현재 단계의 입력 = 이전 단계(prev_step)의 출력
        prev_step: 직전 단계 번호
        executed: 이번 실행에서 이미 수행된 단계 번호 집합
        auto_deps: True 면 누락/stale 시 prev 단계를 자동 실행
        run_prev_callable: prev 단계를 실행하는 콜러블
        reference_path: stale 판단 기준 파일 (보통 prev-prev 단계의 출력).
            None 이면 stale 검사 생략 (입력 존재만 확인).
    """
    # ① 입력 파일 없음
    if not os.path.exists(input_path):
        if auto_deps and run_prev_callable is not None:
            print(f"\n[{step}단계 가드] 입력 파일이 없습니다: {input_path}")
            print(f"   --auto-deps 옵션에 따라 {prev_step}단계({STEP_NAMES[prev_step]})를 먼저 실행합니다.")
            run_prev_callable()
            executed.add(prev_step)
        else:
            raise FileNotFoundError(
                f"\n[{step}단계 가드] 입력 파일을 찾을 수 없습니다: {input_path}\n"
                f"   먼저 {prev_step}단계({STEP_NAMES[prev_step]})를 실행하거나,\n"
                f"     --auto-deps 옵션을 추가해 자동으로 이전 단계를 실행하세요."
            )
        return

    # ② stale (reference_path 보다 오래됨) + 이번 실행에서 prev 미수행
    if (reference_path
            and prev_step not in executed
            and _is_stale(input_path, reference_path)):
        in_t = datetime.fromtimestamp(os.path.getmtime(input_path))
        ref_t = datetime.fromtimestamp(os.path.getmtime(reference_path))
        warning = (
            f"\n[{step}단계 가드] 입력 파일이 더 이전 단계의 출력보다 오래되었습니다.\n"
            f"   입력 : {input_path}  (mtime: {in_t:%Y-%m-%d %H:%M:%S})\n"
            f"   기준 : {reference_path}  (mtime: {ref_t:%Y-%m-%d %H:%M:%S})\n"
            f"   {prev_step}단계({STEP_NAMES[prev_step]})를 다시 돌리지 않으면 새 데이터가 반영되지 않습니다."
        )
        if auto_deps and run_prev_callable is not None:
            print(warning)
            print(f"   --auto-deps 옵션에 따라 {prev_step}단계({STEP_NAMES[prev_step]})를 먼저 실행합니다.")
            run_prev_callable()
            executed.add(prev_step)
        else:
            print(warning)
            print(f"   해결: --steps 에 {prev_step} 을 포함하거나, --auto-deps 옵션을 추가하세요.")


def step1_crawling(keywords, max_per_keyword=100, all_sources=False, balanced_crawl=True):
    """
    Step 1: 크롤링 (clawler_ver2 - 진보/중도/보수 11곳 균형 수집)

    crawl_daily.py와 동일한 누적 저장소(data/1_crawled/daily_accum.jsonl)에
    이어붙인 뒤, 그중 가장 최근 crawled_date 배치만 골라 news.jsonl로
    내보낸다. 오늘 크롤링분이 있으면 오늘 것, 없으면(예: 이번 실행에서
    크롤링 결과가 0건이지만 crawl_daily.py가 최근에 이미 수집해 둔 경우)
    마지막으로 성공한 크롤링 날짜의 기사들이 자동으로 쓰인다.

    Args:
        keywords: 검색 키워드 리스트
        max_per_keyword: 키워드당 최대 기사 수
        balanced_crawl: True면 한겨레·경향·오마이·프레시안·한국일보·서울·세계·조선·중앙·동아·국민일보에서 균형 수집
    """
    print("\n" + "="*70)
    mode = "균형(진보/중도/보수 11곳)" if balanced_crawl else ("전체 언론사" if all_sources else "주요 언론사")
    print("크롤링 단계 (clawler_ver2) - " + mode)
    print("="*70)

    client_id = os.getenv('NAVER_CLIENT_ID')
    client_secret = os.getenv('NAVER_CLIENT_SECRET')

    if not client_id or not client_secret:
        raise ValueError("NAVER_CLIENT_ID, NAVER_CLIENT_SECRET을 .env에 설정해주세요.")

    crawler = PoliticsNewsCrawler(client_id, client_secret)

    existing_rows, seen_urls = load_accum(ACCUM_DEFAULT_PATH)

    raw_articles = crawl_with_fallback(
        crawler, keywords, max_per_keyword,
        all_sources=all_sources, balanced_crawl=balanced_crawl and not all_sources,
    )

    today = datetime.now().strftime('%Y-%m-%d')
    new_rows = []
    for a in raw_articles:
        if a["url"] and a["url"] not in seen_urls:
            seen_urls.add(a["url"])
            a["crawled_date"] = today
            new_rows.append(a)

    total = append_accum(new_rows, ACCUM_DEFAULT_PATH, prev_total=len(existing_rows))
    print(f"\n크롤링 완료! 신규 {len(new_rows)}개 (누적 {total}개) -> {ACCUM_DEFAULT_PATH}")

    latest_date, latest_batch = select_latest_batch(existing_rows + new_rows)
    write_jsonl(latest_batch, LATEST_BATCH_DEFAULT_PATH)
    print(f"최신 배치: {latest_date or '(날짜 태그 없음)'} 기준 {len(latest_batch)}개 -> {LATEST_BATCH_DEFAULT_PATH}")

    return LATEST_BATCH_DEFAULT_PATH


def step2_clustering(input_file):
    """
    Step 2: 클러스터링
    
    Args:
        input_file: 크롤링 결과 파일
    
    Returns:
        str: 출력 파일 경로
    """
    # 입력 파일 확인
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file}")
    
    output_file = 'data/2_clustered/clustered.jsonl'
    
    # 클러스터링 실행
    cluster_news_articles(input_file, output_file)
    
    return output_file


def step3_classification(input_file, model_dir, device='cuda', batch_size=32, mock=False):
    """
    Step 3: 정치 성향 분류
    
    Args:
        input_file: 클러스터링 결과 파일
        model_dir: 모델 디렉토리
        device: 디바이스 ('cuda' 또는 'cpu')
        batch_size: 배치 크기
        mock: True면 모델 없이 neutral로 통과 (테스트용)
    
    Returns:
        str: 출력 파일 경로
    """
    print("\n" + "="*70)
    print("정치 성향 분류 단계" + (" [Mock]" if mock else ""))
    print("="*70)
    
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file}")
    
    output_file = 'data/3_classified/classified.jsonl'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    if mock:
        articles = []
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    articles.append(json.loads(line))
        with open(output_file, 'w', encoding='utf-8') as f:
            for a in articles:
                a['political_stance'] = 'neutral'
                a['stance_confidence'] = 0.5
                f.write(json.dumps(a, ensure_ascii=False) + '\n')
        print(f"{len(articles)}개 기사 Mock 분류 (neutral) 완료")
        return output_file
    
    classifier = PoliticalClassifier(model_dir=model_dir, device=device)
    classifier.classify_jsonl(input_file, output_file, batch_size=batch_size)
    return output_file


def step4_summarization(input_file, model_name=None):
    """
    Step 4: 다관점 요약
    
    Args:
        input_file: 분류 결과 파일
        model_name: Ollama 모델 이름
    
    Returns:
        str: 출력 파일 경로
    """
    print("\n" + "="*70)
    print("다관점 요약 단계")
    print("="*70)
    
    # 입력 파일 확인
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file}")
    
    # 모델 이름 설정 (기본값 또는 환경 변수)
    if model_name is None:
        model_name = os.getenv('OLLAMA_MODEL', 'gemma2:2b')
    
    # 요약 생성기 초기화
    summarizer = PoliticalNewsSummarizer(model_name=model_name)
    
    # 요약 실행
    output_file = 'data/4_summarized/summaries.json'
    summarizer.summarize_all(input_file, output_file)
    
    return output_file


def main():
    """메인 함수"""
    
    parser = argparse.ArgumentParser(description='IssueFit 파이프라인')
    
    # 실행 단계 선택
    parser.add_argument(
        '--steps',
        type=str,
        default='1,2,3,4',
        help='실행할 단계 (쉼표로 구분, 예: 1,2,3,4 또는 all)'
    )
    
    # 크롤링 옵션
    parser.add_argument(
        '--keywords',
        nargs='+',
        default=['정치', '국회', '대통령', '여야', '정당', '선거', '정책', '법안', '국정감사', '여론조사'],
        help='크롤링 키워드'
    )
    parser.add_argument(
        '--max-articles',
        type=int,
        default=100,
        help='키워드당 최대 기사 수'
    )
    
    # 분류 옵션
    parser.add_argument(
        '--model-dir',
        type=str,
        default='models/political_classifier',
        help='분류 모델 디렉토리'
    )
    parser.add_argument(
        '--device',
        type=str,
        default='cuda',
        help='디바이스 (cuda 또는 cpu)'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=32,
        help='분류 배치 크기'
    )
    
    # 요약 옵션
    parser.add_argument(
        '--ollama-model',
        type=str,
        default=None,
        help='Ollama 모델 이름 (기본값: .env 파일 또는 gemma2:2b)'
    )
    parser.add_argument(
        '--mock-classify',
        action='store_true',
        help='분류 모델 없이 neutral로 통과 (테스트용)'
    )
    parser.add_argument(
        '--skip-summarize',
        action='store_true',
        help='요약 단계 건너뛰기 (Ollama 없을 때)'
    )
    parser.add_argument(
        '--all-sources',
        action='store_true',
        help='주요 언론사 필터 없이 전체 수집 (균형 크롤링 비활성화)'
    )
    parser.add_argument(
        '--no-balanced',
        action='store_true',
        help='균형 크롤링 비활성화 (기존 주요 언론사 방식)'
    )
    parser.add_argument(
        '--auto-deps',
        action='store_true',
        help='입력 파일이 없거나 stale 하면 누락된 이전 단계를 자동으로 실행한다 '
             '(기본: 경고만 출력하고 계속 진행)'
    )
    
    args = parser.parse_args()
    
    # 디렉토리 생성
    print("\\n디렉토리 생성")
    create_directories()
    
    # 실행할 단계 파싱
    if args.steps == 'all':
        steps = ['1', '2', '3', '4']
    else:
        steps = args.steps.split(',')
    
    print(f"\\n실행 단계: {', '.join(steps)}")
    
    # 파일 경로 추적
    crawled_file = DEFAULT_PATHS['1']
    clustered_file = DEFAULT_PATHS['2']
    classified_file = DEFAULT_PATHS['3']
    summarized_file = DEFAULT_PATHS['4']

    # 이번 실행에서 실제로 수행된 단계 (가드가 신선도 판단에 사용)
    executed = set()

    # 단계별 실행 함수 (auto-deps 가 호출할 수 있도록 클로저로 저장)
    def _run_step1():
        nonlocal crawled_file
        crawled_file = step1_crawling(
            args.keywords, args.max_articles,
            all_sources=args.all_sources,
            balanced_crawl=not args.all_sources and not args.no_balanced
        )
        print(f"\nStep 1 완료: {crawled_file}")

    def _run_step2():
        nonlocal clustered_file
        clustered_file = step2_clustering(crawled_file)
        print(f"\nStep 2 완료: {clustered_file}")

    def _run_step3():
        nonlocal classified_file
        classified_file = step3_classification(
            clustered_file,
            args.model_dir,
            args.device,
            args.batch_size,
            mock=args.mock_classify
        )
        print(f"\nStep 3 완료: {classified_file}")

    # 단계별 실행
    try:
        if '1' in steps:
            _run_step1()
            executed.add('1')

        if '2' in steps:
            # Step 2 입력은 Step 1 출력. Step 1 은 외부 데이터라 stale 비교 불필요.
            _ensure_input_fresh(
                step='2', input_path=crawled_file, prev_step='1',
                executed=executed, auto_deps=args.auto_deps,
                run_prev_callable=_run_step1, reference_path=None,
            )
            _run_step2()
            executed.add('2')

        if '3' in steps:
            # Step 3 입력(clustered.jsonl)이 Step 1 출력(news.jsonl)보다
            # 오래되었으면 Step 2 가 새 데이터를 반영하지 않은 stale 상태.
            _ensure_input_fresh(
                step='3', input_path=clustered_file, prev_step='2',
                executed=executed, auto_deps=args.auto_deps,
                run_prev_callable=_run_step2, reference_path=crawled_file,
            )
            _run_step3()
            executed.add('3')

        if '4' in steps:
            # Step 4 입력(classified.jsonl)이 Step 2 출력(clustered.jsonl)보다
            # 오래되었으면 Step 3 가 새 클러스터를 반영하지 않은 stale 상태.
            _ensure_input_fresh(
                step='4', input_path=classified_file, prev_step='3',
                executed=executed, auto_deps=args.auto_deps,
                run_prev_callable=_run_step3, reference_path=clustered_file,
            )

            if args.skip_summarize:
                # 요약 건너뛰기: 플레이스홀더 summaries.json 생성
                from collections import defaultdict
                clusters = defaultdict(lambda: {'article_count': 0, 'cluster_label': ''})
                with open(classified_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            a = json.loads(line)
                            cid = a.get('cluster_id', -1)
                            if cid >= 0:
                                clusters[cid]['article_count'] += 1
                                clusters[cid]['cluster_label'] = a.get('cluster_label', '')
                summaries = {str(cid): {'cluster_label': info['cluster_label'], 'article_count': info['article_count'], 'summaries': {'progressive': None, 'conservative': None, 'neutral': '(요약 생략)', 'overall': None}} for cid, info in clusters.items()}
                os.makedirs(os.path.dirname(summarized_file), exist_ok=True)
                with open(summarized_file, 'w', encoding='utf-8') as f:
                    json.dump(summaries, f, ensure_ascii=False, indent=2)
                print(f"\\nStep 4 건너뜀 (플레이스홀더 생성): {summarized_file}")
            else:
                summarized_file = step4_summarization(classified_file, args.ollama_model)
                print(f"\nStep 4 완료: {summarized_file}")
            executed.add('4')

        # 최종 결과
        print("\\n" + "="*70)
        print("파이프라인 완료!")
        print("="*70)
        print("\\n생성된 파일:")
        if '1' in steps:
            print(f"   {crawled_file}")
        if '2' in steps:
            print(f"   {clustered_file}")
        if '3' in steps:
            print(f"   {classified_file}")
        if '4' in steps:
            print(f"   {summarized_file}")
        
        print("\\nUI 실행:")
        print("   streamlit run app.py")
        
    except Exception as e:
        print(f"\\n오류 발생: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
