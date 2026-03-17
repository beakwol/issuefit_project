"""
IssueFit Tkinter 데스크톱 UI
- Streamlit과 동일한 데이터(classified.jsonl, summaries.json) 사용
- 모바일 규격(420x750) 창으로 동일한 화면 구성
"""

import os
import json
import tkinter as tk
from tkinter import ttk, font as tkfont, messagebox

# 데이터 로드는 pandas 사용 (프로젝트 공통)
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


# ----- 데이터 로드 (Streamlit app과 동일 로직) -----
def _data_dir():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_classified(path=None):
    if path is None:
        path = os.path.join(_data_dir(), "3_classified", "classified.jsonl")
    rows = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    except FileNotFoundError:
        return None, "파일을 찾을 수 없습니다: " + path
    except Exception as e:
        return None, str(e)
    if not HAS_PANDAS:
        return rows, None  # list of dicts
    return pd.DataFrame(rows), None


def load_summaries(path=None):
    if path is None:
        path = os.path.join(_data_dir(), "4_summarized", "summaries.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except FileNotFoundError:
        return {}, "요약 파일 없음"
    except Exception as e:
        return {}, str(e)


def get_issue_list(df):
    """이슈별 집계. 노이즈 제외."""
    if not HAS_PANDAS or df is None or "cluster_id" not in df.columns:
        return []
    df_valid = df[df["cluster_id"] >= 0]
    if len(df_valid) == 0:
        return []
    out = []
    for cid, grp in df_valid.groupby("cluster_id"):
        label = grp.iloc[0].get("cluster_label", f"이슈 {cid}")
        pro = (grp["political_stance"] == "progressive").sum()
        con = (grp["political_stance"] == "conservative").sum()
        neu = (grp["political_stance"] == "neutral").sum()
        total = len(grp)
        out.append({
            "cluster_id": int(cid),
            "cluster_label": label,
            "article_count": total,
            "progressive": pro,
            "conservative": con,
            "neutral": neu,
        })
    out.sort(key=lambda x: -x["article_count"])
    return out


# ----- Tkinter 앱 -----
WIDTH, HEIGHT = 420, 750
BG_MAIN = "#f8fafc"
BG_DARK = "#0e1117"
FG_DARK = "#ffffff"
ACCENT = "#2563eb"
BAR_LEFT = "#3b82f6"
BAR_MID = "#94a3b8"
BAR_RIGHT = "#ef4444"


class IssueFitApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("IssueFit")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.minsize(360, 600)
        self.root.configure(bg=BG_MAIN)

        self.df = None
        self.summaries = {}
        self.issues = []
        self.carousel_index = 0
        self.selected_cluster_id = None

        self._load_data()
        self._build_frames()
        self._show_main()

    def _load_data(self):
        self.df, err = load_classified()
        if err and self.df is None:
            messagebox.showerror("로드 실패", err)
            self.issues = []
            return
        if HAS_PANDAS and isinstance(self.df, pd.DataFrame) and self.df.empty:
            self.issues = []
            return
        self.summaries, _ = load_summaries()
        self.issues = get_issue_list(self.df)

    def _build_frames(self):
        self.container = tk.Frame(self.root, bg=BG_MAIN, padx=16, pady=12)
        self.container.pack(fill=tk.BOTH, expand=True)

        self.frm_main = tk.Frame(self.container, bg=BG_MAIN)
        self.frm_detail = tk.Frame(self.container, bg=BG_DARK)

        # 메인: 헤더
        header = tk.Frame(self.frm_main, bg=BG_MAIN)
        header.pack(fill=tk.X, pady=(0, 16))
        logo = tk.Label(header, text="✓", bg=ACCENT, fg="white", font=("Segoe UI", 14, "bold"), width=2)
        logo.pack(side=tk.LEFT, padx=(0, 8))
        title = tk.Label(header, text="IssueFit", fg=ACCENT, bg=BG_MAIN, font=("Segoe UI", 18, "bold"))
        title.pack(side=tk.LEFT)

        # 메인: 캐러셀 카드 영역 (모바일 카드 형태)
        self.card_frame = tk.Frame(self.frm_main, bg=BG_MAIN)
        self.card_frame.pack(fill=tk.BOTH, expand=True, pady=8)

        self.card_bg = tk.Frame(self.card_frame, bg="#1e3a5f", highlightthickness=0)
        self.card_bg.pack(fill=tk.BOTH, expand=True)
        self.lbl_card_title = tk.Label(
            self.card_bg,
            text="",
            bg="#1e3a5f",
            fg="white",
            font=("Segoe UI", 13, "bold"),
            wraplength=WIDTH - 48,
            justify=tk.LEFT,
            padx=20,
            pady=24,
        )
        self.lbl_card_title.pack(side=tk.BOTTOM, fill=tk.X, anchor=tk.SW)

        # 메인: 버튼 행
        btn_row = tk.Frame(self.frm_main, bg=BG_MAIN)
        btn_row.pack(fill=tk.X, pady=12)
        self.btn_prev = ttk.Button(btn_row, text="◀ 이전", command=self._on_prev)
        self.btn_prev.pack(side=tk.LEFT, padx=4)
        self.btn_enter = tk.Button(
            btn_row, text="이슈 상세 보기", bg=ACCENT, fg="white",
            font=("Segoe UI", 11, "bold"), relief=tk.FLAT, padx=16, pady=8,
            cursor="hand2", command=self._on_enter_detail
        )
        self.btn_enter.pack(side=tk.LEFT, expand=True, padx=4)
        self.btn_next = ttk.Button(btn_row, text="다음 ▶", command=self._on_next)
        self.btn_next.pack(side=tk.LEFT, padx=4)

        # 메인: 페이지 인디케이터
        self.dots_frame = tk.Frame(self.frm_main, bg=BG_MAIN)
        self.dots_frame.pack(pady=8)

        # 상세: 스크롤 가능 영역
        self.detail_canvas = tk.Canvas(self.frm_detail, bg=BG_DARK, highlightthickness=0)
        self.detail_scroll = ttk.Scrollbar(self.frm_detail, orient=tk.VERTICAL, command=self.detail_canvas.yview)
        self.detail_inner = tk.Frame(self.detail_canvas, bg=BG_DARK)
        self.detail_inner.bind("<Configure>", lambda e: self.detail_canvas.configure(scrollregion=self.detail_canvas.bbox("all")))
        self.detail_canvas.create_window((0, 0), window=self.detail_inner, anchor="nw")
        self.detail_canvas.configure(yscrollcommand=self.detail_scroll.set)

        self.detail_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.detail_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.detail_inner.bind("<MouseWheel>", self._on_detail_scroll)
        self.detail_canvas.bind("<MouseWheel>", self._on_detail_scroll)
        self.detail_inner.bind("<Button-4>", lambda e: self.detail_canvas.yview_scroll(-3, "units"))
        self.detail_inner.bind("<Button-5>", lambda e: self.detail_canvas.yview_scroll(3, "units"))

    def _on_detail_scroll(self, event):
        # Windows/Mac: MouseWheel delta; Linux: Button-4/5는 별도 바인딩
        try:
            delta = getattr(event, "delta", 0) or 0
            self.detail_canvas.yview_scroll(int(-1 * (delta / 120)), "units")
        except Exception:
            pass

    def _show_main(self):
        self.frm_detail.pack_forget()
        self.frm_main.pack(fill=tk.BOTH, expand=True)
        self._update_carousel()

    def _update_carousel(self):
        n = len(self.issues)
        if n == 0:
            self.lbl_card_title.configure(text="이슈가 없습니다.\n데이터를 확인해 주세요.")
            self.btn_prev.configure(state=tk.DISABLED)
            self.btn_next.configure(state=tk.DISABLED)
            self.btn_enter.configure(state=tk.DISABLED)
            return
        idx = max(0, min(self.carousel_index, n - 1))
        self.carousel_index = idx
        issue = self.issues[idx]
        self.lbl_card_title.configure(text=issue["cluster_label"])
        self.btn_prev.configure(state=tk.NORMAL if idx > 0 else tk.DISABLED)
        self.btn_next.configure(state=tk.NORMAL if idx < n - 1 else tk.DISABLED)
        self.btn_enter.configure(state=tk.NORMAL)

        for w in self.dots_frame.winfo_children():
            w.destroy()
        for i in range(min(n, 10)):
            dot = tk.Label(
                self.dots_frame,
                text="●" if i == idx else "○",
                fg=ACCENT if i == idx else "#cbd5e1",
                bg=BG_MAIN,
                font=("Segoe UI", 10),
            )
            dot.pack(side=tk.LEFT, padx=2)

    def _on_prev(self):
        if self.carousel_index > 0:
            self.carousel_index -= 1
            self._update_carousel()

    def _on_next(self):
        if self.carousel_index < len(self.issues) - 1:
            self.carousel_index += 1
            self._update_carousel()

    def _on_enter_detail(self):
        if not self.issues:
            return
        idx = max(0, min(self.carousel_index, len(self.issues) - 1))
        self.selected_cluster_id = self.issues[idx]["cluster_id"]
        self._show_detail()

    def _show_detail(self):
        self.frm_main.pack_forget()
        self.frm_detail.pack(fill=tk.BOTH, expand=True)
        self._fill_detail()

    def _fill_detail(self):
        for w in self.detail_inner.winfo_children():
            w.destroy()

        cid = self.selected_cluster_id
        if self.df is None or not HAS_PANDAS:
            tk.Label(self.detail_inner, text="데이터 없음", bg=BG_DARK, fg=FG_DARK).pack(pady=20)
            return
        issue_articles = self.df[self.df["cluster_id"] == cid]
        if len(issue_articles) == 0:
            tk.Label(self.detail_inner, text="이슈 정보 없음", bg=BG_DARK, fg=FG_DARK).pack(pady=20)
            return

        cluster_label = issue_articles.iloc[0]["cluster_label"]
        summary = self.summaries.get(str(cid), {})
        summaries_dict = summary.get("summaries", {})

        pro = (issue_articles["political_stance"] == "progressive").sum()
        con = (issue_articles["political_stance"] == "conservative").sum()
        neu = (issue_articles["political_stance"] == "neutral").sum()
        total = pro + con + neu or 1
        p_pro, p_con, p_neu = round(100 * pro / total), round(100 * con / total), round(100 * neu / total)

        # 버튼 행: 뒤로 / 닫기
        btn_row = tk.Frame(self.detail_inner, bg=BG_DARK)
        btn_row.pack(fill=tk.X, pady=(0, 12))
        ttk.Button(btn_row, text="← 뒤로", command=self._on_back).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_row, text="✕ 닫기", command=self._on_back).pack(side=tk.RIGHT, padx=4)

        # 제목
        tk.Label(
            self.detail_inner,
            text="👆 " + cluster_label,
            bg=BG_DARK,
            fg=FG_DARK,
            font=("Segoe UI", 16, "bold"),
            wraplength=WIDTH - 48,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 16))

        ttk.Separator(self.detail_inner, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

        def add_section(emoji_title, bullets):
            f = tk.Frame(self.detail_inner, bg=BG_DARK)
            f.pack(fill=tk.X, pady=12)
            tk.Label(f, text=emoji_title, bg=BG_DARK, fg=FG_DARK, font=("Segoe UI", 12, "bold")).pack(anchor=tk.W)
            for b in bullets[:5]:
                tk.Label(f, text="• " + b[:200] + ("..." if len(b) > 200 else ""), bg=BG_DARK, fg="#e2e8f0", wraplength=WIDTH - 48, justify=tk.LEFT).pack(anchor=tk.W, padx=12, pady=2)

        overall = summaries_dict.get("overall") or ""
        if overall:
            bullets = [s.strip() for s in overall.replace(".", ".\n").split("\n") if s.strip()] or [overall]
            add_section("✅ 공통 사실", bullets)
        prog = summaries_dict.get("progressive")
        if prog:
            add_section("🔵 진보 요약", [prog])
        cons = summaries_dict.get("conservative")
        if cons:
            add_section("🔴 보수 요약", [cons])

        # 성향 분포
        bar_f = tk.Frame(self.detail_inner, bg=BG_DARK)
        bar_f.pack(fill=tk.X, pady=16)
        tk.Label(bar_f, text="📊 성향 분포", bg=BG_DARK, fg=FG_DARK, font=("Segoe UI", 12, "bold")).pack(anchor=tk.W)
        tk.Label(bar_f, text=f"좌 {p_pro}% · 중도 {p_neu}% · 우 {p_con}%", bg=BG_DARK, fg="#94a3b8").pack(anchor=tk.W, pady=4)
        bar_w = 380
        bar_h = 14
        bar_canvas = tk.Canvas(bar_f, width=bar_w, height=bar_h, bg="#1e293b", highlightthickness=0)
        bar_canvas.pack(anchor=tk.W, pady=4)
        x = 0
        if p_pro > 0:
            w = bar_w * p_pro / 100
            bar_canvas.create_rectangle(0, 0, w, bar_h, fill=BAR_LEFT, outline="")
            x = w
        if p_neu > 0:
            w = bar_w * p_neu / 100
            bar_canvas.create_rectangle(x, 0, x + w, bar_h, fill=BAR_MID, outline="")
            x += w
        if p_con > 0:
            bar_canvas.create_rectangle(x, 0, bar_w, bar_h, fill=BAR_RIGHT, outline="")

        # 관련 기사
        tk.Label(self.detail_inner, text="📰 관련 기사", bg=BG_DARK, fg=FG_DARK, font=("Segoe UI", 12, "bold")).pack(anchor=tk.W, pady=(16, 8))
        for _, art in issue_articles.head(15).iterrows():
            t = art.get("title", "")[:70] + ("..." if len(str(art.get("title", ""))) > 70 else "")
            tk.Label(self.detail_inner, text="• " + t, bg=BG_DARK, fg="#94a3b8", wraplength=WIDTH - 48, justify=tk.LEFT).pack(anchor=tk.W, padx=8, pady=2)

        self.detail_canvas.yview_moveto(0)

    def _on_back(self):
        self.selected_cluster_id = None
        self._show_main()

    def run(self):
        self.root.mainloop()


def main():
    if not HAS_PANDAS:
        print("pandas가 필요합니다: pip install pandas")
        return
    app = IssueFitApp()
    app.run()


if __name__ == "__main__":
    main()
