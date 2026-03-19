"""
IssueFit - 정치 뉴스 이슈 분석 시스템
크롤링 → 클러스터링 → 정치성향 분류 → 다관점 요약
"""

from .crawler import NaverNewsCrawler, crawl_political_news
from .crawler_v3 import OutletPoliticsCrawler, OUTLET_CONFIG
from .db_loader import load_to_database

# classifier, summarizer는 torch/ollama 의존이 있어 필요 시 직접 import: from modules.classifier import PoliticalClassifier

__version__ = "1.0.0"
__all__ = [
    'NaverNewsCrawler',
    'crawl_political_news',
    'OutletPoliticsCrawler',
    'OUTLET_CONFIG',
    'load_to_database',
]
