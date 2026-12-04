"""
IssueFit - 정치 뉴스 이슈 분석 시스템
크롤링 -> 클러스터링 -> 정치성향 분류 -> 다관점 요약
"""

from .clawler_ver2 import PoliticsNewsCrawler
from .clusterer import cluster_news_articles
from .classifier import PoliticalClassifier
from .summarizer import PoliticalNewsSummarizer

__version__ = "1.1.0"
__all__ = [
    "PoliticsNewsCrawler",
    "cluster_news_articles",
    "PoliticalClassifier",
    "PoliticalNewsSummarizer",
]
