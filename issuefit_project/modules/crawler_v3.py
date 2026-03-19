"""
Crawler v3: Outlet-specific politics section crawler.

Each outlet has its own list_url, link_selector, and optional article page
selectors (title_selector, content_selector, thumbnail_selector, date_selector).
"""

import os
import re
import json
import time
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List, Dict, Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Media stance classification
MEDIA_BY_STANCE = {
    "progressive": ["한겨레", "경향신문", "오마이뉴스", "프레시안"],
    "moderate": ["한국일보", "서울신문", "세계일보"],
    "conservative": ["조선일보", "중앙일보", "동아일보", "국민일보"],
}

# Domain -> outlet name
DOMAIN_TO_SOURCE = {
    "hani.co.kr": "한겨레",
    "khan.co.kr": "경향신문",
    "ohmynews.com": "오마이뉴스",
    "pressian.com": "프레시안",
    "hankookilbo.com": "한국일보",
    "seoul.co.kr": "서울신문",
    "segye.com": "세계일보",
    "chosun.com": "조선일보",
    "joongang.co.kr": "중앙일보",
    "donga.com": "동아일보",
    "kmib.co.kr": "국민일보",
    "mk.co.kr": "매일경제",
    "hankyung.com": "한국경제",
    "yonhapnews.co.kr": "연합뉴스",
    "yna.co.kr": "연합뉴스",
    "news1.kr": "뉴스1",
    "sbs.co.kr": "SBS",
    "kbs.co.kr": "KBS",
    "mbc.co.kr": "MBC",
    "ytn.co.kr": "YTN",
    "jtbc.co.kr": "JTBC",
    "channeltva.com": "채널A",
    "tvchosun.com": "TV조선",
    "mbn.co.kr": "MBN",
}

POLITICS_KEYWORDS = (
    "국회", "대통령", "정부", "정당", "의원", "선거", "여야", "국정",
    "여론", "정책", "법안", "청와대", "여권", "야당", "국무", "장관",
    "국정감사", "특검", "검찰", "대법원", "헌법", "정치인", "당대표",
    "영수회담", "국정농단", "여론조사", "지지율", "민주당", "국민의힘",
)

# ---------------------------------------------------------------------------
# 9대 언론사 통합 설정 (진보 3, 중도 3, 보수 3)
# ---------------------------------------------------------------------------
OUTLET_CONFIG = {
    # 🟦 진보 매체
    "한겨레": {
        "list_url": "https://www.hani.co.kr/arti/politics",
        "link_selector": "a.BaseArticleCard_link__Q3YFK[href*='/arti/politics/'][href$='.html']",
        "title_selector": "h3.ArticleDetailView_title__9kRU_",
        "content_selector": "div.article-text",
        "date_selector": ".ArticleDetailView_dateList__tniXJ span",
    },
    "경향신문": {
        # 리스트: li > article > div > a (정치 페이지). 본문 기사만 수집하려면 li article 내 링크만 사용
        "list_url": "https://www.khan.co.kr/politics",
        "link_selector": "li article a[href*='/article/']",
        "fallback_selector": "a[href*='/article/']",  # li article 없을 때(JS 렌더 등) 대체
        "title_selector": "h1",
        "content_selector": "p.content_text, div.art_body",
    },
    "오마이뉴스": {
        "list_url": "https://www.ohmynews.com/NWS_Web/ArticlePage/Total_Article.aspx?PAGE_CD=C0400",
        "link_selector": "a[href*='at_pg.aspx']",
        "title_selector": ".article_tit",
        "content_selector": ".article_body, .at_contents",
        "date_selector": ".date",
    },
    
    # 🟩 중도 매체
    "한국일보": {
        "list_url": "https://www.hankookilbo.com/news/politics",
        "link_selector": "a[href*='/news/article/']",
        "title_selector": "p[class*='font-extrabold']",
        "content_selector": "p.editor-p, div.article-view",
        "date_selector": "p[class*='leading-[170%]']",
    },
    "서울신문": {
        "list_url": "https://m.seoul.co.kr/newsList/politics/", # 💡 모바일 주소로 우회
        "link_selector": "a[href*='/news/politics/'], a[href*='/newsList/politics/']",
        "title_selector": "h1.h32, .article_title",
        "content_selector": ".viewContent, #v_article",
        "date_selector": ".updateInfo, .w_date",
    },
    "세계일보": {
        "list_url": "https://www.segye.com/newsList/0101010000000",
        "link_selector": "a[href*='/newsView/']",
        "title_selector": "h1",
        "content_selector": "article",
        "date_selector": "time[itemprop='datePublished']",
    },
    
    # 🟥 보수 매체
    "조선일보": {
        "list_url": "https://www.chosun.com/politics/",
        "link_selector": "a[class*='story-card__headline'][href^='/politics/']",
        "title_selector": "h1.article-header__headline",
        "content_selector": "section.article-body",
    },
    "중앙일보": {
        "list_url": "https://www.joongang.co.kr/politics",
        "link_selector": "a[href*='/article/']",
        "title_selector": "h1.headline",
        "content_selector": "#article_body",
    },
    "동아일보": {
        "list_url": "https://www.donga.com/news/Politics",
        "link_selector": "a[href*='/news/Politics/article/']",
        "title_selector": "h1",
        "content_selector": ".news_view",
        "date_selector": "span[aria-hidden='true']",
    }
}

class OutletPoliticsCrawler:
    def __init__(self, naver_client_id: Optional[str] = None, naver_client_secret: Optional[str] = None):
        self.web_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        self.session = requests.Session()
        self.session.headers.update(self.web_headers)

    def fetch_article_links_from_outlet(self, outlet_name: str, max_articles: Optional[int] = None) -> List[str]:
        if outlet_name not in OUTLET_CONFIG:
            logger.warning("Outlet not in config: %s", outlet_name)
            return []
        conf = OUTLET_CONFIG[outlet_name]
        list_url = conf["list_url"]
        link_selector = conf["link_selector"]
        limit = max_articles if max_articles is not None else conf.get("max_articles", 25)
        try:
            resp = self.session.get(list_url, timeout=15)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding or "utf-8"
        except Exception as e:
            logger.error("List page request failed [%s] %s: %s", outlet_name, list_url, e)
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        links = soup.select(link_selector)
        # 경향신문 등: li article 없으면 fallback_selector로 재시도
        fallback = conf.get("fallback_selector")
        if fallback and len(links) < 2:
            links = soup.select(fallback)
            logger.info("[%s] Using fallback_selector (%d links)", outlet_name, len(links))
        seen = set()
        urls = []
        for a in links:
            href = (a.get("href") or "").strip()
            if not href:
                continue
            full = urljoin(list_url, href)
            if full in seen:
                continue
            if full == list_url or full.rstrip("/") == list_url.rstrip("/"):
                continue
            seen.add(full)
            urls.append(full)
            if len(urls) >= limit:
                break
        logger.info("[%s] Fetched %d article URLs from list", outlet_name, len(urls))
        return urls

    def extract_article_content(self, url: str, outlet_name: Optional[str] = None, max_retries: int = 2) -> Dict[str, Optional[str]]:
        for attempt in range(max_retries + 1):
            try:
                response = self.session.get(url, timeout=20)
                response.raise_for_status()
                response.encoding = "utf-8"
                soup = BeautifulSoup(response.text, "html.parser")

                title = self._extract_title(soup, outlet_name)
                content = self._extract_content(soup, outlet_name)
                thumbnail = self._extract_thumbnail(soup, outlet_name)
                pub_date = self._extract_date(soup, outlet_name)

                if (not title or not title.strip()) and content:
                    first_line = content.split("\n")[0].strip()
                    if first_line and len(first_line) > 10:
                        title = first_line[:80] + ("..." if len(first_line) > 80 else "")

                source = self._extract_source(soup, url)

                return {
                    "title": title,
                    "content": content,
                    "thumbnail": thumbnail,
                    "source": source,
                    "url": url,
                    "pubDate": pub_date,
                }
            except requests.exceptions.Timeout:
                if attempt < max_retries:
                    logger.warning("Timeout, retrying (%s/%s)", attempt + 1, max_retries)
                    time.sleep(1)
                    continue
                logger.error("Article fetch timeout: %s", url)
            except requests.exceptions.RequestException as e:
                logger.error("Article fetch failed %s: %s", url, e)
            except Exception as e:
                logger.error("Unexpected error fetching %s: %s", url, e)

        return {
            "title": None,
            "content": None,
            "thumbnail": None,
            "source": None,
            "url": url,
            "pubDate": None,
        }

    def _extract_title(self, soup: BeautifulSoup, outlet_name: Optional[str] = None) -> Optional[str]:
        bad_titles = {"창간 80주년", "경향신문", "창간 80주년\n경향신문"}

        # 1) og:title 우선: 매체 공통으로 가장 안정적인 기사 제목
        og = soup.select_one('meta[property="og:title"]')
        if og and og.get("content"):
            t = og.get("content", "").strip()
            if t and len(t) > 3 and t not in bad_titles:
                return t

        # 2) 매체별 selector
        if outlet_name and outlet_name in OUTLET_CONFIG:
            conf = OUTLET_CONFIG[outlet_name]
            sel = conf.get("title_selector")
            if sel:
                el = soup.select_one(sel)
                if el:
                    t = el.get_text().strip()
                    if t and len(t) > 3 and t not in bad_titles:
                        return t

        # 3) 일반 fallback
        for selector in ("#title_area h2", ".media_end_head_headline h2", "#articleTitle", "h1.title", "h1"):
            el = soup.select_one(selector)
            if el:
                title = el.get_text().strip()
                if title and len(title) > 5 and title not in bad_titles:
                    return title
        return None

    def _extract_content(self, soup: BeautifulSoup, outlet_name: Optional[str] = None) -> Optional[str]:
        if outlet_name and outlet_name in OUTLET_CONFIG:
            conf = OUTLET_CONFIG[outlet_name]
            sel = conf.get("content_selector")
            if sel:
                for s in sel.split(','):
                    el = soup.select_one(s.strip())
                    if el:
                        text = self._text_from_element(el)
                        if text and len(text) > 50:
                            return text

        for selector in ("#dic_area", "#articleBodyContents", ".article_body", "#article_body", "article", ".article_view"):
            el = soup.select_one(selector)
            if el:
                text = self._text_from_element(el)
                if text and len(text) > 50:
                    return text
        return None
        
    def _extract_thumbnail(self, soup: BeautifulSoup, outlet_name: Optional[str] = None) -> Optional[str]:
        if outlet_name and outlet_name in OUTLET_CONFIG:
            conf = OUTLET_CONFIG[outlet_name]
            sel = conf.get("thumbnail_selector")
            if sel:
                el = soup.select_one(sel)
                if el and el.name == 'img' and el.get("src"):
                    return el.get("src").strip()

        og_img = soup.select_one('meta[property="og:image"]')
        if og_img and og_img.get("content"):
            img_url = og_img.get("content").strip()
            if img_url:
                return img_url
        return None

    def _text_from_element(self, element) -> str:
        garbage_selectors = "script, style, .ad, .advertisement, .related, .comment, .byline, .reporter_area, .copyright, figure, figcaption, [class*='AudioPlayer'], [class*='BaseAd'], [class*='adWrap'], iframe, .mncAD, .view_adK, .view_m_adK, .ad_box"
        
        for unwanted in element.select(garbage_selectors):
            unwanted.decompose()
            
        text = element.get_text(separator="\n", strip=True)
        return "\n".join(line.strip() for line in text.split("\n") if line.strip())

    def _extract_source(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        for selector, attr in (('meta[property="og:site_name"]', "content"), ('meta[name="publisher"]', "content")):
            el = soup.select_one(selector)
            if el and el.get(attr):
                return el.get(attr)
        for domain, name in DOMAIN_TO_SOURCE.items():
            if domain in url:
                return name
        return None

    def _extract_date(self, soup: BeautifulSoup, outlet_name: Optional[str] = None) -> Optional[str]:
        if outlet_name and outlet_name in OUTLET_CONFIG:
            conf = OUTLET_CONFIG[outlet_name]
            sel = conf.get("date_selector")
            if sel:
                el = soup.select_one(sel)
                if el:
                    text = el.get_text().strip()
                    match = re.search(r'\d{4}[-./]\d{2}[-./]\d{2}', text)
                    if match:
                        return match.group(0).replace('.', '-').replace('/', '-')
                    return text

        for selector, attr in (
            ('meta[property="article:published_time"]', "content"),
            ('meta[name="publish_date"]', "content"),
            ('meta[property="og:published_time"]', "content"),
        ):
            el = soup.select_one(selector)
            if el and el.get(attr):
                date_str = el.get(attr)
                if "T" in date_str:
                    date_str = date_str.split("T")[0]
                return date_str
        return None

    def _get_source_from_url(self, url: str) -> Optional[str]:
        url_lower = url.lower()
        for domain, name in DOMAIN_TO_SOURCE.items():
            if domain in url_lower:
                return name
        return None

    def _is_political_content(self, title: str, content: str, min_keywords: int = 2) -> bool:
        text = (title or "") + " " + (content or "")
        return sum(1 for kw in POLITICS_KEYWORDS if kw in text) >= min_keywords

    def crawl_politics_from_outlets(self, outlet_names: List[str], max_per_outlet: int = 25, filter_political_content: bool = True) -> List[Dict]:
        all_articles = []
        seen_urls = set()
        for outlet in outlet_names:
            if outlet not in OUTLET_CONFIG:
                logger.warning("Skipping unknown outlet: %s", outlet)
                continue
            urls = self.fetch_article_links_from_outlet(outlet, max_articles=max_per_outlet)
            for url in urls:
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                logger.info("Crawling [%s] %s...", outlet, url[:60])
                data = self.extract_article_content(url, outlet_name=outlet)
                if not data.get("content"):
                    continue
                if filter_political_content and not self._is_political_content(
                    data.get("title") or "", data.get("content") or ""
                ):
                    continue
                source = data.get("source") or self._get_source_from_url(url)
                data["source"] = source
                data["media_stance"] = next(
                    (s for s, names in MEDIA_BY_STANCE.items() if source in names),
                    None,
                )
                all_articles.append(data)
                time.sleep(0.5)
        logger.info("Outlet politics crawl done: %d articles", len(all_articles))
        return all_articles

    def save_to_json(self, articles: List[Dict], filename: str = "politics_news.json") -> None:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        logger.info("Saved: %s", filename)

    def save_to_jsonl(self, articles: List[Dict], filename: str = "politics_news.jsonl") -> None:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            for article in articles:
                f.write(json.dumps(article, ensure_ascii=False) + "\n")
        logger.info("Saved: %s (%d articles)", filename, len(articles))


if __name__ == "__main__":
    crawler = OutletPoliticsCrawler()
    
    # 💡 9개 언론사 통합 크롤링 테스트 (일단 언론사당 3개씩만 빠르게 테스트)
    # 진짜 운영할 땐 max_per_outlet 숫자를 늘리시면 하루치 기사를 다 쓸어 담습니다.
    target_outlets = [
        "한겨레", "경향신문", "오마이뉴스", 
        "한국일보", "서울신문", "세계일보", 
        "조선일보", "중앙일보", "동아일보"
    ]
    
    articles = crawler.crawl_politics_from_outlets(
        target_outlets,
        max_per_outlet=3, 
    )
    
    save_path = "data/1_crawled/outlet_news_test.jsonl"
    crawler.save_to_jsonl(articles, save_path)
    print("Done:", len(articles), "articles")
