"""
IssueFit Streamlit 웹 UI (DB 없는 버전)
JSONL 파일을 직접 읽어서 표시
"""

import streamlit as st
import pandas as pd
import json
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter


# 페이지 설정 (모바일 퍼스트 느낌을 위해 기본 너비 제한)
st.set_page_config(
    page_title="IssueFit - 정치 뉴스 이슈 분석",
    page_icon="🗞️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 커스텀 CSS - 다크 테마
st.markdown("""
<style>
    /* 전체 배경 및 기본 스타일 */
    .main {
        background-color: #0e1117;
    }
    
    .stApp {
        background-color: #0e1117;
    }
    
    /* 모든 텍스트 기본 색상 */
    body, p, h1, h2, h3, h4, h5, h6, div, span, label {
        color: #ffffff !important;
    }
    
    /* Streamlit 기본 요소들 */
    .stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #ffffff !important;
    }
    
    .stHeader {
        color: #ffffff !important;
    }
    
    .stSubheader {
        color: #ffffff !important;
    }
    
    /* 메인 헤더 */
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    /* 서브타이틀 */
    .subtitle-text {
        color: #cccccc !important;
    }
    
    /* 성향 배지 */
    .stance-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        font-size: 0.875rem;
        font-weight: 600;
        margin: 0.25rem;
    }
    
    .badge-progressive {
        background-color: #FF6B6B;
        color: white;
    }
    
    .badge-conservative {
        background-color: #45B7D1;
        color: white;
    }
    
    .badge-neutral {
        background-color: #4ECDC4;
        color: white;
    }
    
    /* 요약 박스 - 다크 테마 */
    .summary-box {
        padding: 1rem;
        border-radius: 8px;
        background-color: #1e2130 !important;
        margin: 0.5rem 0;
        border-left: 4px solid;
        color: #ffffff !important;
    }
    
    .summary-box strong {
        color: #ffffff !important;
    }
    
    .summary-box p, .summary-box div {
        color: #ffffff !important;
    }
    
    .summary-progressive {
        border-left-color: #FF6B6B;
    }
    
    .summary-conservative {
        border-left-color: #45B7D1;
    }
    
    .summary-neutral {
        border-left-color: #4ECDC4;
    }
    
    .summary-overall {
        border-left-color: #764ba2;
    }
    
    /* 기사 카드 스타일 - 다크 테마 */
    .article-card {
        display: flex;
        gap: 1rem;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #2d3441;
        margin-bottom: 1rem;
        background-color: #1e2130 !important;
        transition: all 0.3s;
        cursor: pointer;
    }
    
    .article-card:hover {
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        border-color: #667eea;
        background-color: #262940 !important;
    }
    
    .article-thumbnail {
        width: 150px;
        height: 100px;
        object-fit: cover;
        border-radius: 8px;
        flex-shrink: 0;
    }
    
    .article-thumbnail-placeholder {
        width: 150px;
        height: 100px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 2rem;
        flex-shrink: 0;
    }
    
    .article-content {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    
    .article-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #ffffff !important;
        margin: 0;
        line-height: 1.4;
    }
    
    .article-preview {
        font-size: 0.9rem;
        color: #cccccc !important;
        line-height: 1.5;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }
    
    .article-meta {
        display: flex;
        gap: 1rem;
        align-items: center;
        font-size: 0.85rem;
        color: #aaaaaa !important;
    }
    
    .article-link {
        color: #667eea !important;
        text-decoration: none;
        font-weight: 500;
    }
    
    .article-link:hover {
        text-decoration: underline;
        color: #8a9eff !important;
    }
    
    /* Streamlit 컨테이너 및 블록 */
    .stContainer, .block-container {
        background-color: #0e1117;
    }
    
    /* 구분선 */
    hr {
        border-color: #2d3441 !important;
    }
    
    /* Info, Warning, Error 메시지 */
    .stInfo, .stWarning, .stError, .stSuccess {
        background-color: #1e2130 !important;
        color: #ffffff !important;
    }
    
    /* 사이드바 */
    .css-1d391kg, .css-1lcbmhc {
        background-color: #0e1117;
    }
    
    /* 메트릭 */
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
        color: #ffffff !important;
    }
    
    /* 입력 필드 */
    .stTextInput > div > div > input {
        background-color: #1e2130 !important;
        color: #ffffff !important;
        border-color: #2d3441 !important;
    }
    
    /* 버튼 */
    .stButton > button {
        background-color: #667eea !important;
        color: #ffffff !important;
        border: none;
    }
    
    .stButton > button:hover {
        background-color: #5568d3 !important;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background-color: #1e2130 !important;
        color: #ffffff !important;
    }
    
    .streamlit-expanderContent {
        background-color: #0e1117 !important;
        color: #ffffff !important;
    }
    
    /* 탭 */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #0e1117;
    }
    
    .stTabs [data-baseweb="tab"] {
        color: #ffffff !important;
    }
    
    /* 차트 컨테이너 */
    .js-plotly-plot {
        background-color: #1e2130 !important;
    }
    
    /* ===== 디자인 시안 스타일: 메인(라이트) ===== */
    .issuefit-main-light {
        background: #f8fafc;
        margin: -1rem -1rem 1rem -1rem;
        padding: 1rem 1rem 2rem 1rem;
        border-radius: 0 0 12px 12px;
    }
    .issuefit-app-header {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 12px 0 20px 0;
        background: transparent;
    }
    .issuefit-app-header .logo-check {
        width: 28px;
        height: 28px;
        background: #2563eb;
        border-radius: 6px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-weight: bold;
        font-size: 16px;
    }
    .issuefit-app-header .app-name {
        color: #2563eb;
        font-size: 1.35rem;
        font-weight: 700;
        margin: 0;
    }
    
    /* 이슈 캐러셀 카드 */
    .issue-carousel-wrap {
        max-width: 420px;
        margin: 0 auto 1.5rem;
        position: relative;
    }
    .issue-card-hero {
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        aspect-ratio: 3/4;
        max-height: 420px;
        background: linear-gradient(145deg, #1e3a5f 0%, #0f172a 100%);
        cursor: pointer;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    .issue-card-hero img {
        width: 100%;
        height: 100%;
        object-fit: cover;
    }
    .issue-card-hero .card-overlay {
        position: absolute;
        inset: 0;
        background: linear-gradient(to top, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.3) 50%, transparent 100%);
        display: flex;
        align-items: flex-end;
        padding: 24px;
        box-sizing: border-box;
    }
    .issue-card-hero .card-title {
        color: #fff;
        font-size: 1.25rem;
        font-weight: 700;
        line-height: 1.4;
        margin: 0;
        white-space: pre-line;
    }
    
    /* 캐러셀 좌우 패딩(옆 카드 살짝 보이게) */
    .carousel-dots {
        display: flex;
        justify-content: center;
        gap: 8px;
        margin-top: 16px;
    }
    .carousel-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #cbd5e1;
        border: none;
        padding: 0;
        cursor: pointer;
    }
    .carousel-dot.active {
        background: #2563eb;
        transform: scale(1.2);
    }
    
    /* 상세 화면: 디자인 시안 스타일 */
    .detail-header-bar {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 16px;
    }
    .detail-title-wrap {
        flex: 1;
    }
    .detail-title-wrap .detail-emoji { margin-right: 6px; }
    .detail-title-text {
        font-size: 1.5rem;
        font-weight: 800;
        color: #fff;
        margin: 0;
        line-height: 1.3;
    }
    .detail-section {
        margin-bottom: 24px;
    }
    .detail-section-title {
        font-size: 1rem;
        font-weight: 700;
        color: #fff;
        margin: 0 0 10px 0;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .detail-section ul {
        margin: 0;
        padding-left: 1.2rem;
        color: #e2e8f0;
        line-height: 1.7;
    }
    .stance-bar-wrap {
        margin-top: 12px;
    }
    .stance-bar-text {
        font-size: 0.95rem;
        color: #94a3b8;
        margin-bottom: 8px;
    }
    .stance-bar-track {
        height: 12px;
        border-radius: 6px;
        overflow: hidden;
        display: flex;
        background: #1e293b;
    }
    .stance-bar-track .segment {
        height: 100%;
        transition: width 0.3s ease;
    }
    
    /* ===== 모바일 규격 + 웹 반응형 ===== */
    /* 데스크톱: 모바일 규격(420px)으로 제한하고 중앙 정렬 → 웹에서도 동일한 화면으로 확인 가능 */
    @media (min-width: 640px) {
        section.main .block-container {
            max-width: 420px;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
            margin-left: auto;
            margin-right: auto;
        }
    }
    @media (max-width: 639px) {
        section.main .block-container {
            max-width: 100%;
            padding-left: 1rem;
            padding-right: 1rem;
        }
    }
    /* 모바일 뷰 영역: 웹에서 보일 때 살짝 그림자로 구분 (선택) */
    .issuefit-main-light {
        min-height: 0;
    }
    @media (min-width: 640px) {
        .issuefit-main-light {
            border-radius: 16px;
            box-shadow: 0 4px 24px rgba(0,0,0,0.08);
        }
    }
</style>
""", unsafe_allow_html=True)


def load_classified_articles(file_path):
    """분류된 기사 JSONL 로드"""
    import os
    articles = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:  # 빈 줄 제외
                    articles.append(json.loads(line))
        return pd.DataFrame(articles)
    except FileNotFoundError:
        st.error(f"❌ 파일을 찾을 수 없습니다: {file_path}")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"❌ 파일 로드 실패: {str(e)}")
        return pd.DataFrame()


def load_summaries(file_path):
    """요약 JSON 로드"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        st.warning(f"⚠️ 요약 파일을 찾을 수 없습니다: {file_path}")
        return {}
    except Exception as e:
        st.error(f"❌ 요약 로드 실패: {str(e)}")
        return {}


def get_statistics(df):
    """전체 통계 계산"""
    stats = {
        'total_issues': df['cluster_id'].nunique() if 'cluster_id' in df.columns else 0,
        'total_articles': len(df),
        'progressive': len(df[df['political_stance'] == 'progressive']),
        'conservative': len(df[df['political_stance'] == 'conservative']),
        'neutral': len(df[df['political_stance'] == 'neutral'])
    }
    return stats


def get_issue_stats_df(df):
    """이슈별 집계 (캐러셀/목록용). 노이즈 제외."""
    df_valid = df[df['cluster_id'] >= 0]
    if len(df_valid) == 0:
        return pd.DataFrame()
    agg = df_valid.groupby(['cluster_id', 'cluster_label']).agg({
        'title': 'count',
        'political_stance': lambda x: (
            (x == 'progressive').sum(),
            (x == 'conservative').sum(),
            (x == 'neutral').sum()
        )
    }).reset_index()
    agg.columns = ['cluster_id', 'cluster_label', 'article_count', 'stance_counts']
    agg[['progressive_count', 'conservative_count', 'neutral_count']] = pd.DataFrame(
        agg['stance_counts'].tolist(), index=agg.index
    )
    return agg.sort_values('article_count', ascending=False).reset_index(drop=True)


def show_main_design(df, summaries, stats):
    """디자인 시안 메인: IssueFit 헤더 + 이슈 캐러셀 카드 + 페이지 인디케이터"""
    issue_stats = get_issue_stats_df(df)
    if len(issue_stats) == 0:
        st.info("클러스터링된 이슈가 없습니다. 테스트 데이터를 선택하거나 파이프라인을 실행해 주세요.")
        return
    
    n = len(issue_stats)
    if 'carousel_index' not in st.session_state:
        st.session_state.carousel_index = 0
    idx = max(0, min(st.session_state.carousel_index, n - 1))
    st.session_state.carousel_index = idx
    
    row = issue_stats.iloc[idx]
    cid = int(row['cluster_id'])
    label = row['cluster_label']
    # 해당 이슈의 첫 기사 썸네일
    first_article = df[df['cluster_id'] == cid].iloc[0]
    thumb = first_article.get('thumbnail') or first_article.get('image') or ''
    
    # 메인 라이트 영역 (헤더 + 캐러셀)
    st.markdown('<div class="issuefit-main-light">', unsafe_allow_html=True)
    # 헤더: 파란 체크 + IssueFit
    st.markdown("""
    <div class="issuefit-app-header">
        <span class="logo-check">✓</span>
        <h1 class="app-name">IssueFit</h1>
    </div>
    """, unsafe_allow_html=True)
    
    # 캐러셀 한 장 카드 (히어로)
    title_display = label.replace("/", " / ").strip()
    card_html = f'''
    <div class="issue-carousel-wrap">
        <div class="issue-card-hero" id="hero-card">
            {f'<img src="{thumb}" alt="" />' if thumb else ''}
            <div class="card-overlay">
                <h2 class="card-title">{title_display}</h2>
            </div>
        </div>
    </div>
    '''
    st.markdown(card_html, unsafe_allow_html=True)
    
    col_prev, col_btn, col_next = st.columns([1, 2, 1])
    with col_prev:
        if st.button("◀ 이전", key="carousel_prev"):
            st.session_state.carousel_index = max(0, idx - 1)
            st.rerun()
    with col_btn:
        if st.button("이슈 상세 보기", type="primary", key="carousel_enter"):
            st.session_state.selected_issue = cid
            st.rerun()
    with col_next:
        if st.button("다음 ▶", key="carousel_next"):
            st.session_state.carousel_index = min(n - 1, idx + 1)
            st.rerun()
    
    # 페이지 인디케이터 (점)
    dots_html = '<div class="carousel-dots">'
    for i in range(min(n, 10)):
        cls = " carousel-dot active" if i == idx else " carousel-dot"
        dots_html += f'<span class="{cls}" aria-label="페이지 {i+1}"></span>'
    dots_html += '</div>'
    st.markdown(dots_html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def show_issue_detail_design(df, summaries, cluster_id):
    """디자인 시안 상세: 다크 테마, 공통 사실 / 진보·보수 요약 / 성향 분포 막대"""
    issue_articles = df[df['cluster_id'] == cluster_id]
    if len(issue_articles) == 0:
        st.error("이슈 정보를 찾을 수 없습니다.")
        return
    
    cluster_label = issue_articles.iloc[0]['cluster_label']
    summary = summaries.get(str(cluster_id), {})
    summaries_dict = summary.get('summaries', {})
    
    # 성향 수
    pro = (issue_articles['political_stance'] == 'progressive').sum()
    con = (issue_articles['political_stance'] == 'conservative').sum()
    neu = (issue_articles['political_stance'] == 'neutral').sum()
    total = pro + con + neu or 1
    p_pro, p_con, p_neu = round(100 * pro / total), round(100 * con / total), round(100 * neu / total)
    
    # 상단: 뒤로가기 + 닫기
    col_back, col_close = st.columns([1, 1])
    with col_back:
        if st.button("← 뒤로", key=f"back_{cluster_id}"):
            del st.session_state.selected_issue
            st.rerun()
    with col_close:
        if st.button("✕ 닫기", key=f"close_{cluster_id}"):
            del st.session_state.selected_issue
            st.rerun()
    
    # 제목 + 👆
    st.markdown(f'<div class="detail-title-wrap"><span class="detail-emoji">👆</span><h2 class="detail-title-text">{cluster_label}</h2></div>', unsafe_allow_html=True)
    st.markdown("---")
    
    # 공통 사실 (overall 요약을 불릿으로)
    overall = summaries_dict.get('overall') or ''
    if overall:
        bullets = [s.strip() for s in overall.replace(".", ".\n").split("\n") if s.strip()]
        if not bullets:
            bullets = [overall]
        ul = "".join(f"<li>{b}</li>" for b in bullets[:5])
        st.markdown(f'''
        <div class="detail-section">
            <h3 class="detail-section-title">✅ 공통 사실</h3>
            <ul>{ul}</ul>
        </div>
        ''', unsafe_allow_html=True)
    
    # 진보 요약
    prog = summaries_dict.get('progressive')
    if prog:
        st.markdown(f'''
        <div class="detail-section">
            <h3 class="detail-section-title">🔵 진보 요약</h3>
            <ul><li>{prog}</li></ul>
        </div>
        ''', unsafe_allow_html=True)
    
    # 보수 요약
    cons = summaries_dict.get('conservative')
    if cons:
        st.markdown(f'''
        <div class="detail-section">
            <h3 class="detail-section-title">🔴 보수 요약</h3>
            <ul><li>{cons}</li></ul>
        </div>
        ''', unsafe_allow_html=True)
    
    # 성향 분포 (좌/중도/우 = 진보/중립/보수)
    st.markdown(f'''
    <div class="detail-section">
        <h3 class="detail-section-title">📊 성향 분포</h3>
        <p class="stance-bar-text">좌 {p_pro}% · 중도 {p_neu}% · 우 {p_con}%</p>
        <div class="stance-bar-track">
            <span class="segment" style="width:{p_pro}%; background:#3b82f6;"></span>
            <span class="segment" style="width:{p_neu}%; background:#94a3b8;"></span>
            <span class="segment" style="width:{p_con}%; background:#ef4444;"></span>
        </div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 관련 기사 접기
    with st.expander("📰 관련 기사"):
        for _, art in issue_articles.head(20).iterrows():
            st.caption(f"• {art['title'][:80]}...")
            if art.get('url'):
                st.markdown(f"[원문 보기]({art['url']})")


def main():
    """메인 앱"""
    
    # 사이드바 - 파일 경로
    st.sidebar.title("⚙️ 설정")
    
    data_preset = st.sidebar.selectbox(
        "데이터 선택",
        ["기본 (classified.jsonl)", "테스트 데이터 (test_classified.jsonl)"],
        help="클러스터링된 이슈가 없다면 '테스트 데이터'를 선택해 보세요."
    )
    
    if "테스트 데이터" in data_preset:
        classified_path = "data/3_classified/test_classified.jsonl"
        summary_path = "data/4_summarized/summaries.json"
    else:
        classified_path = "data/3_classified/classified.jsonl"
        summary_path = "data/4_summarized/summaries.json"
    
    st.sidebar.text(f"분류: {classified_path}")
    
    # 데이터 로드
    df = load_classified_articles(classified_path)
    summaries = load_summaries(summary_path)
    
    if df.empty:
        st.warning("⚠️ 데이터를 로드할 수 없습니다. 파일 경로를 확인하세요.")
        st.stop()
    
    st.sidebar.success("✅ 데이터 로드 성공")
    
    # 통계
    stats = get_statistics(df)
    
    st.sidebar.markdown("---")
    if stats['total_articles'] < 20:
        st.sidebar.caption("💡 기사가 적을 땐: 터미널에서 `python pipeline.py --all-sources` 실행")
    # 언론사별 기사 수
    if 'source' in df.columns and not df['source'].isna().all():
        src_counts = df['source'].value_counts()
        with st.sidebar.expander("📰 언론사별 기사 수"):
            for src, cnt in src_counts.items():
                sub = df[df['source']==src]
                stance = sub['media_stance'].iloc[0] if 'media_stance' in df.columns and len(sub) and pd.notna(sub['media_stance'].iloc[0]) else ''
                badge = {'progressive':'🔴', 'moderate':'⚪', 'conservative':'🔵'}.get(stance, '')
                st.caption(f"{badge} {str(src)}: {cnt}개")
    st.sidebar.markdown("### 📊 전체 통계")
    st.sidebar.metric("총 이슈", f"{stats['total_issues']}개")
    st.sidebar.metric("총 기사", f"{stats['total_articles']:,}개")
    
    st.sidebar.markdown("**성향별 분포:**")
    col1, col2, col3 = st.sidebar.columns(3)
    col1.metric("진보", stats['progressive'])
    col2.metric("보수", stats['conservative'])
    col3.metric("중립", stats['neutral'])
    
    # 메인 탭: 첫 탭은 디자인 시안 UI(캐러셀 → 상세), 나머지는 기존
    tab1, tab2, tab3 = st.tabs(["🏠 이슈 목록", "📊 대시보드", "ℹ️ 정보"])
    
    with tab1:
        if st.session_state.get('selected_issue') is not None:
            show_issue_detail_design(df, summaries, st.session_state.selected_issue)
        else:
            show_main_design(df, summaries, stats)
            st.markdown("---")
            st.markdown("### 📋 전체 이슈 목록 (기존 보기)")
            show_issue_list(df, summaries)
    
    with tab2:
        show_dashboard(df, stats)
    
    with tab3:
        show_info()


def show_issue_list(df, summaries):
    """이슈 목록 페이지"""
    
    st.header("📰 최신 정치 이슈")
    
    # 선택된 이슈 상세 - 먼저 표시 (스크롤 없이 바로 보이도록)
    if 'selected_issue' in st.session_state:
        show_issue_detail(df, summaries, st.session_state.selected_issue)
        st.markdown("---")
        st.markdown("### 📋 다른 이슈")
    
    # 이슈별 집계 (노이즈 제외)
    df_valid = df[df['cluster_id'] >= 0]
    issue_stats = df_valid.groupby(['cluster_id', 'cluster_label']).agg({
        'title': 'count',
        'political_stance': lambda x: (
            (x == 'progressive').sum(),
            (x == 'conservative').sum(),
            (x == 'neutral').sum()
        )
    }).reset_index()
    
    if len(issue_stats) == 0:
        st.info("""클러스터링된 이슈가 없습니다.
        
**원인:** 모든 기사가 노이즈로 분류되었거나 데이터가 너무 적을 수 있습니다.

**해결 방법:**
1. **테스트 데이터 사용**: 왼쪽 사이드바에서 "데이터 선택" → **테스트 데이터** 를 선택하세요.
2. **파이프라인 재실행**: 더 많은 기사를 크롤링한 뒤 `python pipeline.py`를 실행하세요.
3. **기사 수 확보**: 현재 기사 수가 적으면(예: 9개) 유사 주제가 2~3개 이상 있어야 클러스터가 형성됩니다.""")
        return
    
    issue_stats.columns = ['cluster_id', 'cluster_label', 'article_count', 'stance_counts']
    issue_stats[['progressive_count', 'conservative_count', 'neutral_count']] = pd.DataFrame(
        issue_stats['stance_counts'].tolist(), index=issue_stats.index
    )
    
    # 검색 및 필터
    col1, col2 = st.columns([3, 1])
    with col1:
        search = st.text_input("🔍 이슈 검색", placeholder="키워드를 입력하세요...")
    with col2:
        sort_by = st.selectbox("정렬", ["기사 수", "이슈 번호"])
    
    # 필터링
    if search:
        issue_stats = issue_stats[issue_stats['cluster_label'].str.contains(search, case=False, na=False)]
    
    # 정렬
    if sort_by == "기사 수":
        issue_stats = issue_stats.sort_values('article_count', ascending=False)
    else:
        issue_stats = issue_stats.sort_values('cluster_id')
    
    # 이슈 카드 표시
    if len(issue_stats) == 0:
        st.info("검색 결과가 없습니다.")
    else:
        for _, issue in issue_stats.iterrows():
            with st.container():
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"### {issue['cluster_label']}")
                    
                    # 성향 배지
                    badges = []
                    if issue['progressive_count'] > 0:
                        badges.append(f'<span class="stance-badge badge-progressive">진보 {issue["progressive_count"]}</span>')
                    if issue['conservative_count'] > 0:
                        badges.append(f'<span class="stance-badge badge-conservative">보수 {issue["conservative_count"]}</span>')
                    if issue['neutral_count'] > 0:
                        badges.append(f'<span class="stance-badge badge-neutral">중립 {issue["neutral_count"]}</span>')
                    
                    st.markdown(" ".join(badges), unsafe_allow_html=True)
                
                with col2:
                    st.metric("총 기사", f"{issue['article_count']}개")
                    
                    # 이미 선택된 이슈는 "선택됨" 표시, 아니면 상세보기
                    is_selected = st.session_state.get('selected_issue') == int(issue['cluster_id'])
                    btn_label = "✓ 선택됨" if is_selected else "상세보기"
                    if st.button(btn_label, key=f"btn_{issue['cluster_id']}"):
                        if is_selected:
                            del st.session_state.selected_issue
                        else:
                            st.session_state.selected_issue = int(issue['cluster_id'])
                        st.rerun()
                
                st.markdown("---")


def show_issue_detail(df, summaries, cluster_id):
    """이슈 상세 페이지"""
    
    # 이슈 기사 필터링
    issue_articles = df[df['cluster_id'] == cluster_id]
    
    if len(issue_articles) == 0:
        st.error("이슈 정보를 찾을 수 없습니다.")
        return
    
    cluster_label = issue_articles.iloc[0]['cluster_label']
    
    # 요약 정보
    summary = summaries.get(str(cluster_id), {})
    
    # 상세 정보 모달
    with st.expander(f"📋 {cluster_label} - 상세 정보", expanded=True):
        
        # 닫기 버튼
        if st.button("❌ 닫기", key=f"close_{cluster_id}"):
            del st.session_state.selected_issue
            st.rerun()
        
        st.markdown(f"**총 기사:** {len(issue_articles)}개")
        
        # 관점별 요약
        if summary:
            st.markdown("### 📝 다관점 요약")
            
            summaries_dict = summary.get('summaries', {})
            
            # 전체 요약
            if summaries_dict.get('overall'):
                st.markdown(f'<div class="summary-box summary-overall"><strong>🌐 전체 요약</strong><br>{summaries_dict["overall"]}</div>', unsafe_allow_html=True)
            
            # 3단 레이아웃
            col1, col2, col3 = st.columns(3)
            
            with col1:
                progressive_summary = summaries_dict.get('progressive')
                if progressive_summary and progressive_summary is not None:
                    st.markdown(f'<div class="summary-box summary-progressive"><strong>🔴 진보 관점</strong><br>{progressive_summary}</div>', unsafe_allow_html=True)
                else:
                    st.info("진보 관점 요약 없음")
            
            with col2:
                conservative_summary = summaries_dict.get('conservative')
                if conservative_summary and conservative_summary is not None:
                    st.markdown(f'<div class="summary-box summary-conservative"><strong>🔵 보수 관점</strong><br>{conservative_summary}</div>', unsafe_allow_html=True)
                else:
                    st.info("보수 관점 요약 없음")
            
            with col3:
                neutral_summary = summaries_dict.get('neutral')
                if neutral_summary and neutral_summary is not None:
                    st.markdown(f'<div class="summary-box summary-neutral"><strong>⚪ 중립 관점</strong><br>{neutral_summary}</div>', unsafe_allow_html=True)
                else:
                    st.info("중립 관점 요약 없음")
        
        # 기사 목록
        st.markdown("### 📰 관련 기사")
        
        # 성향 필터
        stance_filter = st.multiselect(
            "성향 필터",
            ["progressive", "conservative", "neutral"],
            default=["progressive", "conservative", "neutral"],
            format_func=lambda x: {"progressive": "진보", "conservative": "보수", "neutral": "중립"}[x]
        )
        
        filtered_articles = issue_articles[issue_articles['political_stance'].isin(stance_filter)]
        filtered_articles = filtered_articles.sort_values('stance_confidence', ascending=False)
        
        if len(filtered_articles) > 0:
            for idx, article in filtered_articles.iterrows():
                stance_color = {
                    'progressive': '#FF6B6B',
                    'conservative': '#45B7D1',
                    'neutral': '#4ECDC4'
                }.get(article['political_stance'], '#999')
                
                stance_text = {
                    'progressive': '진보',
                    'conservative': '보수',
                    'neutral': '중립'
                }.get(article['political_stance'], '알 수 없음')
                
                # 썸네일 HTML
                thumbnail_html = ""
                if pd.notna(article.get('thumbnail')) and article['thumbnail']:
                    thumbnail_html = f'<img src="{article["thumbnail"]}" class="article-thumbnail" />'
                else:
                    thumbnail_html = '<div class="article-thumbnail-placeholder">🗞️</div>'
                
                # URL 처리
                article_url = article.get('url', '')
                url_link = f'<a href="{article_url}" target="_blank" class="article-link">원문 보기 →</a>' if article_url else ''
                
                # 발행일 처리 (published_at 또는 pubDate)
                published_date = article.get('published_at') or article.get('pubDate', '')
                if published_date:
                    date_display = f'<span style="color: #aaaaaa;">📅 {published_date}</span>'
                else:
                    date_display = ''
                
                # 내용 미리보기
                preview = article.get('content', '')[:150] if article.get('content') else ''
                
                # 카드 HTML
                card_html = f"""
                <div class="article-card" onclick="window.open('{article_url}', '_blank')">
                    {thumbnail_html}
                    <div class="article-content">
                        <h4 class="article-title">{article['title']}</h4>
                        <p class="article-preview">{preview}...</p>
                        <div class="article-meta">
                            <span style="color: {stance_color}; font-weight: 600;">● {stance_text}</span>
                            <span style="color: #aaaaaa;">신뢰도: {article['stance_confidence']:.1%}</span>
                            {date_display}
                            {url_link}
                        </div>
                    </div>
                </div>
                """
                
                st.markdown(card_html, unsafe_allow_html=True)
        else:
            st.info("선택한 성향의 기사가 없습니다.")


def show_dashboard(df, stats):
    """대시보드 페이지"""
    
    st.header("📊 통계 대시보드")
    
    # KPI 카드
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("총 이슈", f"{stats['total_issues']}개")
    col2.metric("총 기사", f"{stats['total_articles']:,}개")
    col3.metric("평균 기사/이슈", f"{stats['total_articles'] / max(stats['total_issues'], 1):.1f}개")
    col4.metric("분류 정확도", f"{df['stance_confidence'].mean():.1%}")
    
    st.markdown("---")
    
    # 차트 영역
    col1, col2 = st.columns(2)
    
    with col1:
        # 성향별 분포 파이 차트
        st.subheader("🎯 성향별 기사 분포")
        
        stance_data = pd.DataFrame({
            '성향': ['진보', '보수', '중립'],
            '기사 수': [stats['progressive'], stats['conservative'], stats['neutral']],
        })
        
        fig_pie = px.pie(
            stance_data, 
            values='기사 수', 
            names='성향',
            color='성향',
            color_discrete_map={'진보': '#FF6B6B', '보수': '#45B7D1', '중립': '#4ECDC4'},
            hole=0.4
        )
        fig_pie.update_traces(textposition='inside', textinfo='percent+label')
        fig_pie.update_layout(showlegend=False)
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # 이슈별 기사 수 막대 차트
        st.subheader("📈 이슈별 기사 수")
        
        issue_counts = df.groupby('cluster_label').size().reset_index(name='count')
        top_issues = issue_counts.nlargest(10, 'count')
        
        fig_bar = px.bar(
            top_issues,
            x='count',
            y='cluster_label',
            orientation='h',
            color='count',
            color_continuous_scale='Viridis',
            labels={'count': '기사 수', 'cluster_label': '이슈'}
        )
        fig_bar.update_layout(showlegend=False, yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_bar, use_container_width=True)


def show_info():
    """정보 페이지"""
    
    st.header("ℹ️ IssueFit 소개")
    
    st.markdown("""
    ### 📋 프로젝트 개요
    
    **IssueFit**은 대량의 정치 뉴스를 자동으로 분석하여 이슈별로 분류하고, 
    각 이슈에 대한 다관점 요약을 제공하는 AI 기반 뉴스 분석 시스템입니다.
    
    ### 🎯 주요 기능
    
    1. **이슈 클러스터링**: 유사한 주제의 뉴스를 자동으로 그룹화
    2. **정치 성향 분류**: BERT + TextCNN으로 진보/보수/중립 분류
    3. **다관점 요약**: Ollama LLM으로 각 성향별 + 전체 요약
    
    ### 💾 DB 없는 버전
    
    이 버전은 **SQLite DB 없이 JSONL 파일을 직접 읽어서 표시**합니다.
    
    - ✅ 간단한 구조
    - ✅ 빠른 시작
    - ✅ 파일 하나만 관리
    
    ### 📁 필요한 파일
    
    - `data/classified.jsonl` - 분류된 기사
    - `data/summaries.json` - 요약 결과
    
    ---
    
    **IssueFit v1.0 (DB 없는 버전)** | Made with ❤️
    """)


if __name__ == "__main__":
    main()
