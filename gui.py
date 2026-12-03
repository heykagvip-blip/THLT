"""
Giao diện đồ hoạ (GUI) hiện đại bằng Python Tkinter cho đề tài:
Chủ đề 2: Xây dựng NFA-ε và kiểm tra một chuỗi có thuộc NFA-ε đã cho không?
Chạy bằng: python3 gui.py
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Dict, List, Optional, Set, Tuple

from nfa_engine import (
    EPSILON,
    NFA,
    PRESETS,
    SimulationResult,
    export_nfa_txt,
    format_set,
    parse_nfa_txt,
    regex_to_nfa,
)

# Bảng màu Dark Slate hiện đại
BG = "#0f172a"
SURFACE = "#1e293b"
SURFACE_2 = "#0b1222"
SURFACE_3 = "#162033"
BORDER = "#334155"
TEXT = "#e2e8f0"
TEXT_BRIGHT = "#f8fafc"
MUTED = "#94a3b8"
PRIMARY = "#3b82f6"
PRIMARY_HOVER = "#2563eb"
SECONDARY = "#334155"
SECONDARY_HOVER = "#475569"
ACCENT = "#38bdf8"
SUCCESS = "#22c55e"
SUCCESS_BG = "#14532d"
SUCCESS_FG = "#86efac"
DANGER = "#ef4444"
DANGER_BG = "#450a0a"
DANGER_FG = "#fca5a5"
WARNING = "#f59e0b"

FONT_FAMILY = "Helvetica Neue"


def point_to_segment_dist(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> Tuple[float, float]:
    dx = x2 - x1
    dy = y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq == 0:
        return math.hypot(px - x1, py - y1), 0.0
    t = ((px - x1) * dx + (py - y1) * dy) / len_sq
    clamped = max(0.0, min(1.0, t))
    proj_x = x1 + clamped * dx
    proj_y = y1 + clamped * dy
    return math.hypot(px - proj_x, py - proj_y), t


class PillButton(tk.Canvas):
    """Nút bấm bo góc hiện đại vẽ bằng Canvas (không bị viền thô của ttk trên macOS)."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Optional[Callable[[], None]] = None,
        bg_color: str = SECONDARY,
        hover_color: str = SECONDARY_HOVER,
        fg_color: str = TEXT_BRIGHT,
        parent_bg: str = SURFACE,
        padx: int = 14,
        pady: int = 6,
        radius: int = 8,
        font: Tuple[str, int, str] = (FONT_FAMILY, 11, "bold"),
        width: Optional[int] = None,
    ) -> None:
        self._text = text
        self._command = command
        self._bg = bg_color
        self._hover = hover_color
        self._fg = fg_color
        self._disabled_bg = "#1e293b"
        self._disabled_fg = "#64748b"
        self._radius = radius
        self._font = font
        self._enabled = True

        # Đo kích thước chữ
        tmp = tk.Label(parent, text=text, font=font)
        req_w = width if width is not None else tmp.winfo_reqwidth() + padx * 2
        req_h = tmp.winfo_reqheight() + pady * 2
        tmp.destroy()

        super().__init__(
            parent,
            width=req_w,
            height=req_h,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._btn_w = req_w
        self._btn_h = req_h
        self._draw(self._bg, self._fg)

        self.bind("<Enter>", lambda _e: self._on_hover(True))
        self.bind("<Leave>", lambda _e: self._on_hover(False))
        self.bind("<ButtonRelease-1>", self._on_click)

    def _round_rect(self, x1: float, y1: float, x2: float, y2: float, r: float, **kw: object) -> int:
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(pts, smooth=True, **kw)

    def _draw(self, fill: str, fg: str) -> None:
        self.delete("all")
        self._round_rect(1, 1, self._btn_w - 1, self._btn_h - 1, self._radius, fill=fill, outline="")
        self.create_text(
            self._btn_w / 2, self._btn_h / 2, text=self._text, fill=fg, font=self._font
        )

    def _on_hover(self, entering: bool) -> None:
        if not self._enabled:
            return
        self._draw(self._hover if entering else self._bg, self._fg)

    def _on_click(self, event: tk.Event) -> None:
        if not self._enabled or not self._command:
            return
        if 0 <= event.x <= self._btn_w and 0 <= event.y <= self._btn_h:
            self._command()

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw(self._bg if self._enabled else self._disabled_bg, self._fg if self._enabled else self._disabled_fg)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw(self._bg if enabled else self._disabled_bg, self._fg if enabled else self._disabled_fg)


class SegmentedTabs(tk.Frame):
    """Thanh chuyển tab phẳng, không viền hộp xám."""

    def __init__(
        self,
        parent: tk.Widget,
        tabs: List[Tuple[str, str]],
        on_change: Callable[[str], None],
        bg_color: str = SURFACE,
    ) -> None:
        super().__init__(parent, bg=bg_color)
        self._on_change = on_change
        self._bg = bg_color
        self._buttons: Dict[str, tk.Label] = {}
        self._underlines: Dict[str, tk.Frame] = {}

        for key, label in tabs:
            cell = tk.Frame(self, bg=bg_color, cursor="hand2")
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            lbl = tk.Label(
                cell,
                text=label,
                bg=bg_color,
                fg=MUTED,
                font=(FONT_FAMILY, 11, "bold"),
                pady=7,
            )
            lbl.pack(fill=tk.X)
            bar = tk.Frame(cell, bg=BORDER, height=2)
            bar.pack(fill=tk.X)

            for w in (cell, lbl):
                w.bind("<Button-1>", lambda _e, k=key: self.select(k))
            self._buttons[key] = lbl
            self._underlines[key] = bar

        if tabs:
            self.select(tabs[0][0], trigger=False)

    def select(self, key: str, trigger: bool = True) -> None:
        for k, lbl in self._buttons.items():
            active = k == key
            lbl.configure(fg=ACCENT if active else MUTED)
            self._underlines[k].configure(bg=ACCENT if active else BORDER)
        if trigger:
            self._on_change(key)


class NFAGuiApp:
    NODE_RADIUS = 24

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Chủ đề 2: Xây dựng NFA-ε & Kiểm tra chuỗi")
        self.root.geometry("1380x860")
        self.root.minsize(1060, 680)
        self.root.configure(bg=BG)

        self.current_nfa: Optional[NFA] = None
        self.current_sim: Optional[SimulationResult] = None
        self.current_step: int = 0
        self.auto_play_job: Optional[str] = None

        self.node_positions: Dict[str, Tuple[float, float]] = {}
        self.canvas_size: Tuple[int, int] = (920, 580)
        self.zoom: float = 1.0
        self.dragging_state: Optional[str] = None
        self.drag_offset: Tuple[float, float] = (0.0, 0.0)

        self._setup_ttk_styles()
        self._build_ui()
        self.load_preset(PRESETS[0]["id"])

    # =========================================================================
    # Theme & UI
    # =========================================================================

    def _setup_ttk_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=BG, foreground=TEXT, bordercolor=BORDER, font=(FONT_FAMILY, 11))
        style.configure(
            "TCombobox",
            fieldbackground=SURFACE_2,
            background=SURFACE,
            foreground=TEXT,
            arrowcolor=ACCENT,
            bordercolor=BORDER,
            padding=6,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", SURFACE_2)],
            selectbackground=[("readonly", SURFACE_2)],
            selectforeground=[("readonly", TEXT)],
        )
        style.configure(
            "Treeview",
            background=SURFACE_2,
            fieldbackground=SURFACE_2,
            foreground=TEXT,
            bordercolor=BORDER,
            rowheight=26,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "Treeview.Heading",
            background=SURFACE_3,
            foreground=MUTED,
            bordercolor=BORDER,
            font=(FONT_FAMILY, 10, "bold"),
        )
        style.map("Treeview", background=[("selected", "#1d4ed8")], foreground=[("selected", "#ffffff")])
        style.configure("TScrollbar", background=SURFACE, troughcolor=SURFACE_2, bordercolor=BORDER, arrowcolor=MUTED)

    def _make_card(self, parent: tk.Widget, padding: int = 14) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=SURFACE,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=padding,
            pady=padding,
        )

    def _make_entry(self, parent: tk.Widget, var: tk.StringVar) -> tk.Entry:
        return tk.Entry(
            parent,
            textvariable=var,
            bg=SURFACE_2,
            fg=TEXT_BRIGHT,
            insertbackground=ACCENT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            font=(FONT_FAMILY, 11),
        )

    def _make_text(self, parent: tk.Widget, height: int) -> tk.Text:
        return tk.Text(
            parent,
            height=height,
            bg=SURFACE_2,
            fg=TEXT_BRIGHT,
            insertbackground=ACCENT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            font=("Courier", 11),
            padx=6,
            pady=6,
        )

    def _build_ui(self) -> None:
        # Header
        header = tk.Frame(self.root, bg=SURFACE, highlightthickness=0, padx=20, pady=12)
        header.pack(fill=tk.X)
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill=tk.X)

        left_h = tk.Frame(header, bg=SURFACE)
        left_h.pack(side=tk.LEFT, fill=tk.X, expand=True)

        badge = tk.Label(
            left_h,
            text="  LÝ THUYẾT TÍNH TOÁN • CHỦ ĐỀ 2  ",
            bg="#162d47",
            fg=ACCENT,
            font=(FONT_FAMILY, 9, "bold"),
            pady=2,
        )
        badge.pack(anchor=tk.W, pady=(0, 4))

        tk.Label(
            left_h,
            text="Xây dựng NFA-ε & Kiểm tra chuỗi thuộc ngôn ngữ",
            bg=SURFACE,
            fg=TEXT_BRIGHT,
            font=(FONT_FAMILY, 16, "bold"),
        ).pack(anchor=tk.W)
        tk.Label(
            left_h,
            text="Automat hữu hạn không đơn định có dịch chuyển epsilon: M = (Q, Σ, δ, q₀, F)",
            bg=SURFACE,
            fg=MUTED,
            font=(FONT_FAMILY, 10),
        ).pack(anchor=tk.W, pady=(2, 0))

        right_h = tk.Frame(header, bg=SURFACE)
        right_h.pack(side=tk.RIGHT)
        tk.Label(right_h, text="Ví dụ mẫu:", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 11)).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        self.preset_names = [p["name"] for p in PRESETS]
        self.preset_var = tk.StringVar(value=self.preset_names[0])
        self.preset_combo = ttk.Combobox(
            right_h,
            textvariable=self.preset_var,
            values=self.preset_names,
            state="readonly",
            width=38,
        )
        self.preset_combo.pack(side=tk.LEFT, padx=(0, 8))
        PillButton(right_h, "Nạp mẫu", self._on_load_preset, parent_bg=SURFACE).pack(side=tk.LEFT)

        # Thân chính 2 cột
        body = tk.Frame(self.root, bg=BG, padx=16, pady=14)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=0, minsize=410)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left_card = self._make_card(body, padding=14)
        left_card.configure(width=410)
        left_card.pack_propagate(False)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        right_col = tk.Frame(body, bg=BG)
        right_col.grid(row=0, column=1, sticky="nsew")

        self._build_left_panel(left_card)
        self._build_right_panel(right_col)

    def _build_left_panel(self, parent: tk.Frame) -> None:
        tk.Label(
            parent,
            text="1. Xây dựng NFA-ε",
            bg=SURFACE,
            fg=TEXT_BRIGHT,
            font=(FONT_FAMILY, 13, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        self.builder_pages: Dict[str, tk.Frame] = {}
        self.builder_nav = SegmentedTabs(
            parent,
            [("regex", "Từ Regex"), ("manual", "Nhập thủ công"), ("file", "Nạp file (.txt)")],
            self._switch_builder_tab,
            bg_color=SURFACE,
        )
        self.builder_nav.pack(fill=tk.X, pady=(0, 10))

        pages_host = tk.Frame(parent, bg=SURFACE)
        pages_host.pack(fill=tk.X)

        # --- Page 1: Regex ---
        p_regex = tk.Frame(pages_host, bg=SURFACE)
        self.builder_pages["regex"] = p_regex
        tk.Label(p_regex, text="Biểu thức chính quy (Regex):", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(
            anchor=tk.W, pady=(0, 4)
        )
        row_r = tk.Frame(p_regex, bg=SURFACE)
        row_r.pack(fill=tk.X)
        self.regex_var = tk.StringVar(value="a*")
        regex_entry = self._make_entry(row_r, self.regex_var)
        regex_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        regex_entry.bind("<Return>", lambda _e: self.build_from_regex())
        PillButton(
            row_r,
            "Xây dựng",
            self.build_from_regex,
            bg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            parent_bg=SURFACE,
        ).pack(side=tk.LEFT)

        chips = tk.Frame(p_regex, bg=SURFACE)
        chips.pack(fill=tk.X, pady=(8, 4))
        tk.Label(chips, text="Chèn:", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(side=tk.LEFT, padx=(0, 6))
        for sym in ("ε", "+", "|", "*", "?", "()"):
            PillButton(
                chips,
                sym,
                lambda s=sym, ent=regex_entry: self._insert_regex_symbol(ent, s),
                bg_color=SURFACE_2,
                hover_color=SECONDARY,
                fg_color=ACCENT,
                parent_bg=SURFACE,
                padx=9,
                pady=3,
                radius=10,
                font=(FONT_FAMILY, 10, "bold"),
            ).pack(side=tk.LEFT, padx=2)

        tk.Label(
            p_regex,
            text="Hỗ trợ: nối (ab), hợp (a+b hoặc a|b), sao (*), tuỳ chọn (?), ngoặc (), ε.",
            bg=SURFACE,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
            wraplength=360,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        # --- Page 2: Manual ---
        p_manual = tk.Frame(pages_host, bg=SURFACE)
        self.builder_pages["manual"] = p_manual
        tk.Label(p_manual, text="Tập trạng thái Q (dấu phẩy):", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(
            anchor=tk.W
        )
        self.manual_q_var = tk.StringVar()
        self._make_entry(p_manual, self.manual_q_var).pack(fill=tk.X, ipady=5, pady=(2, 6))

        row_sf = tk.Frame(p_manual, bg=SURFACE)
        row_sf.pack(fill=tk.X, pady=(0, 6))
        c1 = tk.Frame(row_sf, bg=SURFACE)
        c1.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        tk.Label(c1, text="Bắt đầu q₀:", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(anchor=tk.W)
        self.manual_start_var = tk.StringVar()
        self._make_entry(c1, self.manual_start_var).pack(fill=tk.X, ipady=5)

        c2 = tk.Frame(row_sf, bg=SURFACE)
        c2.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))
        tk.Label(c2, text="Kết thúc F:", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(anchor=tk.W)
        self.manual_accept_var = tk.StringVar()
        self._make_entry(c2, self.manual_accept_var).pack(fill=tk.X, ipady=5)

        tk.Label(p_manual, text="Hàm chuyển δ (nguồn, nhãn -> đích):", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10)).pack(
            anchor=tk.W
        )
        self.manual_trans_text = self._make_text(p_manual, height=5)
        self.manual_trans_text.configure(width=30)
        self.manual_trans_text.pack(fill=tk.X, pady=(2, 8))
        PillButton(
            p_manual,
            "Áp dụng NFA-ε",
            self.build_from_manual,
            bg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            parent_bg=SURFACE,
            width=360,
        ).pack(fill=tk.X)

        # --- Page 3: File (.txt) ---
        p_file = tk.Frame(pages_host, bg=SURFACE)
        self.builder_pages["file"] = p_file
        f_row = tk.Frame(p_file, bg=SURFACE)
        f_row.pack(fill=tk.X, pady=(0, 6))
        PillButton(f_row, "Chọn tệp .txt...", self.open_txt_file, parent_bg=SURFACE).pack(side=tk.LEFT, padx=(0, 6))
        PillButton(f_row, "Lưu nfa.txt...", self.save_txt_file, parent_bg=SURFACE).pack(side=tk.LEFT)
        self.file_name_label = tk.Label(p_file, text="Chưa chọn tệp", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 9))
        self.file_name_label.pack(anchor=tk.W, pady=(0, 4))
        self.txt_content_text = self._make_text(p_file, height=6)
        self.txt_content_text.configure(width=30)
        self.txt_content_text.pack(fill=tk.X, pady=(0, 8))
        PillButton(
            p_file,
            "Nạp NFA-ε từ nội dung trên",
            self.build_from_txt,
            bg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            parent_bg=SURFACE,
            width=360,
        ).pack(fill=tk.X)

        self._switch_builder_tab("regex")

        # Thông số 5-bộ
        sum_box = tk.Frame(
            parent,
            bg=SURFACE_2,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        sum_box.pack(fill=tk.X, pady=(12, 10))
        tk.Label(
            sum_box,
            text="Thông số NFA-ε hiện tại",
            bg=SURFACE_2,
            fg=ACCENT,
            font=(FONT_FAMILY, 10, "bold"),
        ).pack(anchor=tk.W, pady=(0, 4))
        self.summary_label = tk.Label(
            sum_box,
            text="-",
            bg=SURFACE_2,
            fg=TEXT,
            font=(FONT_FAMILY, 10),
            justify=tk.LEFT,
            wraplength=350,
        )
        self.summary_label.pack(anchor=tk.W)

        # Bảng δ và ε-closure
        self.table_pages: Dict[str, tk.Frame] = {}
        SegmentedTabs(
            parent,
            [("delta", "Bảng chuyển δ"), ("closure", "Bảng ε-closure(q)")],
            self._switch_table_tab,
            bg_color=SURFACE,
        ).pack(fill=tk.X, pady=(0, 6))

        tbl_host = tk.Frame(parent, bg=SURFACE)
        tbl_host.pack(fill=tk.BOTH, expand=True)

        p_delta = tk.Frame(tbl_host, bg=SURFACE)
        self.table_pages["delta"] = p_delta
        self.delta_tree = ttk.Treeview(p_delta, show="headings", height=8)
        d_vsb = ttk.Scrollbar(p_delta, orient=tk.VERTICAL, command=self.delta_tree.yview)
        self.delta_tree.configure(yscrollcommand=d_vsb.set)
        self.delta_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        d_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        p_clos = tk.Frame(tbl_host, bg=SURFACE)
        self.table_pages["closure"] = p_clos
        self.closure_tree = ttk.Treeview(p_clos, columns=("state", "closure"), show="headings", height=8)
        self.closure_tree.heading("state", text="q")
        self.closure_tree.heading("closure", text="ε-closure({q})")
        self.closure_tree.column("state", width=75, anchor=tk.CENTER)
        self.closure_tree.column("closure", width=260, anchor=tk.W)
        c_vsb = ttk.Scrollbar(p_clos, orient=tk.VERTICAL, command=self.closure_tree.yview)
        self.closure_tree.configure(yscrollcommand=c_vsb.set)
        self.closure_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        c_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self._switch_table_tab("delta")

    def _build_right_panel(self, parent: tk.Frame) -> None:
        nav_card = self._make_card(parent, padding=6)
        nav_card.pack(fill=tk.X, pady=(0, 12))

        self.right_pages: Dict[str, tk.Frame] = {}
        self.right_nav = SegmentedTabs(
            nav_card,
            [("graph", "2. Đồ thị trạng thái NFA-ε"), ("sim", "3. Kiểm tra chuỗi & Mô phỏng")],
            self._switch_right_tab,
            bg_color=SURFACE,
        )
        self.right_nav.pack(fill=tk.X)

        host = tk.Frame(parent, bg=BG)
        host.pack(fill=tk.BOTH, expand=True)

        # --- Page Graph ---
        p_graph = self._make_card(host, padding=14)
        self.right_pages["graph"] = p_graph

        top_g = tk.Frame(p_graph, bg=SURFACE)
        top_g.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            top_g,
            text="2. Đồ thị trạng thái NFA-ε",
            bg=SURFACE,
            fg=TEXT_BRIGHT,
            font=(FONT_FAMILY, 13, "bold"),
        ).pack(side=tk.LEFT)

        zoom_box = tk.Frame(top_g, bg=SURFACE)
        zoom_box.pack(side=tk.RIGHT)
        PillButton(zoom_box, "−", lambda: self._change_zoom(-0.15), parent_bg=SURFACE, padx=10, pady=4).pack(
            side=tk.LEFT, padx=2
        )
        self.zoom_btn = PillButton(
            zoom_box, "100%", lambda: self._set_zoom(1.0), parent_bg=SURFACE, padx=10, pady=4
        )
        self.zoom_btn.pack(side=tk.LEFT, padx=2)
        PillButton(zoom_box, "+", lambda: self._change_zoom(0.15), parent_bg=SURFACE, padx=10, pady=4).pack(
            side=tk.LEFT, padx=2
        )
        PillButton(zoom_box, "Căn lại bố cục", self._reset_layout, parent_bg=SURFACE, padx=12, pady=4).pack(
            side=tk.LEFT, padx=(8, 0)
        )

        legend = tk.Label(
            p_graph,
            text="● Cam: Đang hoạt động   |   ◎ Xanh lá: Trạng thái kết thúc (F)   |   ┈ Xanh dương: Chuyển ε   |   Kéo thả đỉnh để chỉnh vị trí",
            bg=SURFACE,
            fg=MUTED,
            font=(FONT_FAMILY, 10),
        )
        legend.pack(anchor=tk.W, pady=(0, 8))

        canvas_wrap = tk.Frame(p_graph, bg=SURFACE_2, highlightbackground=BORDER, highlightthickness=1)
        canvas_wrap.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(canvas_wrap, bg=SURFACE_2, highlightthickness=0, bd=0)
        hbar = ttk.Scrollbar(canvas_wrap, orient=tk.HORIZONTAL, command=self.canvas.xview)
        vbar = ttk.Scrollbar(canvas_wrap, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vbar.grid(row=0, column=1, sticky="ns")
        hbar.grid(row=1, column=0, sticky="ew")
        canvas_wrap.rowconfigure(0, weight=1)
        canvas_wrap.columnconfigure(0, weight=1)

        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)

        # --- Page Simulation ---
        p_sim = self._make_card(host, padding=14)
        self.right_pages["sim"] = p_sim

        tk.Label(
            p_sim,
            text="3. Kiểm tra chuỗi & Mô phỏng từng bước",
            bg=SURFACE,
            fg=TEXT_BRIGHT,
            font=(FONT_FAMILY, 13, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        in_row = tk.Frame(p_sim, bg=SURFACE)
        in_row.pack(fill=tk.X, pady=(0, 8))
        self.test_str_var = tk.StringVar()
        test_ent = self._make_entry(in_row, self.test_str_var)
        test_ent.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        test_ent.bind("<Return>", lambda _e: self.run_simulation())
        PillButton(in_row, "ε (rỗng)", self._test_empty_string, parent_bg=SURFACE).pack(side=tk.LEFT, padx=(0, 6))
        PillButton(
            in_row,
            "Kiểm tra ngay",
            self.run_simulation,
            bg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            parent_bg=SURFACE,
        ).pack(side=tk.LEFT)

        step_row = tk.Frame(p_sim, bg=SURFACE)
        step_row.pack(fill=tk.X, pady=(0, 10))
        self.btn_reset = PillButton(step_row, "⏮ Đầu", lambda: self.set_step(0), parent_bg=SURFACE, padx=10, pady=4)
        self.btn_prev = PillButton(
            step_row, "◀ Trước", lambda: self.set_step(self.current_step - 1), parent_bg=SURFACE, padx=10, pady=4
        )
        self.btn_next = PillButton(
            step_row, "▶ Tiếp", lambda: self.set_step(self.current_step + 1), parent_bg=SURFACE, padx=10, pady=4
        )
        self.btn_play = PillButton(step_row, "⏯ Tự động", self.toggle_auto_play, parent_bg=SURFACE, padx=10, pady=4)
        for b in (self.btn_reset, self.btn_prev, self.btn_next, self.btn_play):
            b.pack(side=tk.LEFT, padx=(0, 6))

        self.step_label = tk.Label(step_row, text="Bước 0 / 0", bg=SURFACE, fg=ACCENT, font=(FONT_FAMILY, 11, "bold"))
        self.step_label.pack(side=tk.RIGHT)

        # Băng ký tự + Huy hiệu kết quả
        status_row = tk.Frame(p_sim, bg=SURFACE)
        status_row.pack(fill=tk.X, pady=(0, 6))
        self.tape_frame = tk.Frame(status_row, bg=SURFACE)
        self.tape_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.result_badge = tk.Label(
            status_row,
            text="  Chưa kiểm tra  ",
            bg=SURFACE_2,
            fg=MUTED,
            font=(FONT_FAMILY, 11, "bold"),
            padx=12,
            pady=5,
        )
        self.result_badge.pack(side=tk.RIGHT)

        self.result_detail_label = tk.Label(
            p_sim, text="", bg=SURFACE, fg=MUTED, font=(FONT_FAMILY, 10), wraplength=820, justify=tk.LEFT
        )
        self.result_detail_label.pack(anchor=tk.W, pady=(0, 8))

        # Bảng vết
        trace_wrap = tk.Frame(p_sim, bg=SURFACE_2, highlightbackground=BORDER, highlightthickness=1)
        trace_wrap.pack(fill=tk.BOTH, expand=True)
        cols = ("step", "sym", "before", "move", "closure", "desc")
        self.trace_tree = ttk.Treeview(trace_wrap, columns=cols, show="headings", height=8)
        for cid, title, w in (
            ("step", "Bước", 50),
            ("sym", "Ký tự", 65),
            ("before", "Tập hiện tại S", 125),
            ("move", "move(S, a)", 125),
            ("closure", "ε-closure (S')", 135),
            ("desc", "Diễn giải", 320),
        ):
            self.trace_tree.heading(cid, text=title)
            self.trace_tree.column(cid, width=w, anchor=tk.W)
        t_vsb = ttk.Scrollbar(trace_wrap, orient=tk.VERTICAL, command=self.trace_tree.yview)
        self.trace_tree.configure(yscrollcommand=t_vsb.set)
        self.trace_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.trace_tree.bind("<<TreeviewSelect>>", self._on_trace_select)

        # Kiểm tra hàng loạt
        batch_box = tk.Frame(
            p_sim, bg=SURFACE_2, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8
        )
        batch_box.pack(fill=tk.X, pady=(10, 0))
        b_head = tk.Frame(batch_box, bg=SURFACE_2)
        b_head.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            b_head,
            text="Kiểm tra hàng loạt (mỗi dòng 1 chuỗi)",
            bg=SURFACE_2,
            fg=ACCENT,
            font=(FONT_FAMILY, 10, "bold"),
        ).pack(side=tk.LEFT)
        PillButton(
            b_head,
            "Chạy hàng loạt",
            self.run_batch_test,
            bg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            parent_bg=SURFACE_2,
            padx=10,
            pady=4,
            font=(FONT_FAMILY, 10, "bold"),
        ).pack(side=tk.RIGHT)

        b_body = tk.Frame(batch_box, bg=SURFACE_2)
        b_body.pack(fill=tk.X)
        self.batch_text = self._make_text(b_body, height=4)
        self.batch_text.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.batch_text.configure(width=24)

        self.batch_tree = ttk.Treeview(
            b_body, columns=("idx", "str", "res", "final"), show="headings", height=4
        )
        for cid, title, w in (
            ("idx", "#", 36),
            ("str", "Chuỗi w", 140),
            ("res", "Kết quả", 90),
            ("final", "Trạng thái cuối", 200),
        ):
            self.batch_tree.heading(cid, text=title)
            self.batch_tree.column(cid, width=w, anchor=tk.W)
        self.batch_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._switch_right_tab("graph")

    def _switch_builder_tab(self, key: str) -> None:
        for k, frame in self.builder_pages.items():
            if k == key:
                frame.pack(fill=tk.X)
            else:
                frame.pack_forget()

    def _switch_table_tab(self, key: str) -> None:
        for k, frame in self.table_pages.items():
            if k == key:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()

    def _switch_right_tab(self, key: str) -> None:
        for k, frame in self.right_pages.items():
            if k == key:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()

    # =========================================================================
    # Xử lý sự kiện xây dựng NFA-ε
    # =========================================================================

    def _insert_regex_symbol(self, entry: tk.Entry, sym: str) -> None:
        pos = entry.index(tk.INSERT)
        entry.insert(pos, sym)
        entry.focus_set()

    def _on_load_preset(self) -> None:
        name = self.preset_var.get()
        for p in PRESETS:
            if p["name"] == name:
                self.load_preset(p["id"])
                break

    def load_preset(self, preset_id: str) -> None:
        preset = next((p for p in PRESETS if p["id"] == preset_id), None)
        if not preset:
            return
        self.preset_var.set(preset["name"])

        if preset["mode"] == "regex":
            self.regex_var.set(preset["regex"])
            self.current_nfa = regex_to_nfa(preset["regex"])
            self.builder_nav.select("regex")
        else:
            self.current_nfa = NFA(**preset["nfa_config"])
            self.builder_nav.select("manual")

        self._sync_editors_from_nfa()
        samples = preset.get("sample_tests", [])
        if samples:
            self.test_str_var.set(samples[0][0])
            self.batch_text.delete("1.0", tk.END)
            self.batch_text.insert("1.0", "\n".join(s[0] for s in samples))

        self._on_nfa_changed()
        self.run_simulation()
        self.run_batch_test()

    def build_from_regex(self) -> None:
        try:
            self.current_nfa = regex_to_nfa(self.regex_var.get().strip())
            self._sync_editors_from_nfa()
            self._on_nfa_changed()
            self.run_simulation()
        except ValueError as err:
            messagebox.showerror("Lỗi biểu thức chính quy", str(err))

    def build_from_manual(self) -> None:
        try:
            states = [s.strip() for s in self.manual_q_var.get().split(",") if s.strip()]
            start = self.manual_start_var.get().strip()
            accepts = [s.strip() for s in self.manual_accept_var.get().split(",") if s.strip()]
            if not states:
                raise ValueError("Tập trạng thái Q không được để trống.")
            if start not in states:
                raise ValueError("Trạng thái bắt đầu q₀ phải thuộc Q.")
            for f in accepts:
                if f not in states:
                    raise ValueError(f'Trạng thái kết thúc "{f}" không thuộc Q.')

            nfa = NFA(states=states, alphabet=[], start_state=start, accept_states=accepts)
            raw_lines = self.manual_trans_text.get("1.0", tk.END).splitlines()
            for line in raw_lines:
                line = line.strip()
                if not line:
                    continue
                if "->" not in line or "," not in line.split("->", 1)[0]:
                    raise ValueError(f'Dòng "{line}" sai cú pháp. Dùng dạng: q0, a -> q1')
                left, right = line.split("->", 1)
                src, sym_raw = [x.strip() for x in left.split(",", 1)]
                dst = right.strip()
                sym = EPSILON if sym_raw in ("", "e", "eps", "@", EPSILON) else sym_raw
                nfa.add_transition(src, sym, dst)

            self.current_nfa = nfa
            self._sync_editors_from_nfa()
            self._on_nfa_changed()
            self.run_simulation()
        except ValueError as err:
            messagebox.showerror("Lỗi nhập thủ công", str(err))

    def open_txt_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Chọn tệp văn bản NFA-ε",
            filetypes=[("Text Document", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.file_name_label.config(text=f"Đã nạp: {path.rsplit('/', 1)[-1]}", fg=ACCENT)
            self.txt_content_text.delete("1.0", tk.END)
            self.txt_content_text.insert("1.0", content)
            self.build_from_txt()
        except OSError as err:
            messagebox.showerror("Lỗi đọc tệp", str(err))

    def save_txt_file(self) -> None:
        if not self.current_nfa:
            return
        path = filedialog.asksaveasfilename(
            title="Lưu cấu trúc nfa.txt",
            defaultextension=".txt",
            initialfile="nfa.txt",
            filetypes=[("Text Document", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(export_nfa_txt(self.current_nfa) + "\n")

    def build_from_txt(self) -> None:
        try:
            content = self.txt_content_text.get("1.0", tk.END)
            self.current_nfa = parse_nfa_txt(content)
            self._sync_editors_from_nfa()
            self._on_nfa_changed()
            self.run_simulation()
        except ValueError as err:
            messagebox.showerror("File không hợp lệ", str(err))

    def _sync_editors_from_nfa(self) -> None:
        if not self.current_nfa:
            return
        nfa = self.current_nfa
        self.manual_q_var.set(", ".join(nfa.states_order))
        self.manual_start_var.set(nfa.start_state)
        self.manual_accept_var.set(", ".join(q for q in nfa.states_order if q in nfa.accept_states))

        trans_lines: List[str] = []
        for q in nfa.states_order:
            for sym, targets in nfa.transitions.get(q, {}).items():
                for t in nfa.states_order:
                    if t in targets:
                        trans_lines.append(f"{q}, {sym} -> {t}")
        self.manual_trans_text.delete("1.0", tk.END)
        self.manual_trans_text.insert("1.0", "\n".join(trans_lines))

        self.txt_content_text.delete("1.0", tk.END)
        self.txt_content_text.insert("1.0", export_nfa_txt(nfa))

    def _on_nfa_changed(self) -> None:
        self._stop_auto_play()
        self._render_summary_and_tables()
        self._compute_layout()
        self._render_graph()

    def _render_summary_and_tables(self) -> None:
        nfa = self.current_nfa
        if not nfa:
            return
        q_str = format_set(nfa.states_order)
        sigma_str = format_set(nfa.alphabet_order)
        f_str = format_set(q for q in nfa.states_order if q in nfa.accept_states)
        self.summary_label.config(
            text=f"Q = {{{q_str}}}\nΣ = {{{sigma_str}}}\nq₀ = {nfa.start_state}   |   F = {{{f_str}}}"
        )

        cols = ["state"] + nfa.alphabet_order + [EPSILON]
        self.delta_tree.delete(*self.delta_tree.get_children())
        self.delta_tree["columns"] = cols
        self.delta_tree.heading("state", text="Trạng thái")
        self.delta_tree.column("state", width=85, anchor=tk.W)
        for c in nfa.alphabet_order + [EPSILON]:
            self.delta_tree.heading(c, text=c)
            self.delta_tree.column(c, width=75, anchor=tk.W)

        for q in nfa.states_order:
            prefix = ("→ " if q == nfa.start_state else "") + (
                f"*{q}" if q in nfa.accept_states else q
            )
            vals = [prefix]
            for c in nfa.alphabet_order + [EPSILON]:
                targets = nfa._ordered(nfa.get_transitions(q, c))
                vals.append(f"{{{', '.join(targets)}}}" if targets else "∅")
            self.delta_tree.insert("", tk.END, values=vals)

        self.closure_tree.delete(*self.closure_tree.get_children())
        for q, cset in nfa.all_epsilon_closures().items():
            ordered = nfa._ordered(cset)
            self.closure_tree.insert("", tk.END, values=(q, f"{{{format_set(ordered)}}}"))

    # =========================================================================
    # Mô phỏng kiểm tra chuỗi
    # =========================================================================

    def _test_empty_string(self) -> None:
        self.test_str_var.set("")
        self.run_simulation()

    def run_simulation(self) -> None:
        if not self.current_nfa:
            return
        self._stop_auto_play()
        self.current_sim = self.current_nfa.simulate(self.test_str_var.get())
        self._render_trace_table()
        self.set_step(len(self.current_sim.steps) - 1)

    def set_step(self, idx: int) -> None:
        if not self.current_sim:
            return
        max_idx = len(self.current_sim.steps) - 1
        self.current_step = max(0, min(idx, max_idx))
        self.step_label.config(text=f"Bước {self.current_step} / {max_idx}")

        self.btn_reset.set_enabled(self.current_step > 0)
        self.btn_prev.set_enabled(self.current_step > 0)
        self.btn_next.set_enabled(self.current_step < max_idx)

        self._render_tape()
        self._update_result_status()
        children = self.trace_tree.get_children()
        if 0 <= self.current_step < len(children):
            self.trace_tree.selection_set(children[self.current_step])
            self.trace_tree.see(children[self.current_step])
        self._render_graph()

    def _render_tape(self) -> None:
        for child in self.tape_frame.winfo_children():
            child.destroy()
        if not self.current_sim:
            return
        chars = list(self.current_sim.input_str)
        if not chars:
            tk.Label(
                self.tape_frame,
                text=f" {EPSILON} (chuỗi rỗng) ",
                bg="#162d47",
                fg=ACCENT,
                highlightbackground=ACCENT,
                highlightthickness=1,
                font=("Courier", 11, "bold"),
                padx=8,
                pady=4,
            ).pack(side=tk.LEFT)
            return

        for i, ch in enumerate(chars):
            if i < self.current_step - 1:
                bg_c, fg_c, bd_c = "#162d47", ACCENT, ACCENT
            elif i == self.current_step - 1:
                bg_c, fg_c, bd_c = "#452a08", "#fde68a", WARNING
            else:
                bg_c, fg_c, bd_c = SURFACE_2, TEXT, BORDER
            tk.Label(
                self.tape_frame,
                text=ch,
                bg=bg_c,
                fg=fg_c,
                highlightbackground=bd_c,
                highlightthickness=1,
                font=("Courier", 11, "bold"),
                width=3,
                pady=4,
            ).pack(side=tk.LEFT, padx=2)

    def _update_result_status(self) -> None:
        sim = self.current_sim
        if not sim or not self.current_nfa:
            return
        is_final = self.current_step == len(sim.steps) - 1
        step = sim.steps[self.current_step]

        if sim.unknown_symbols:
            uniq = ", ".join(dict.fromkeys(sim.unknown_symbols))
            self.result_badge.config(text="  TỪ CHỐI (REJECT)  ", bg=DANGER_BG, fg=DANGER_FG)
            self.result_detail_label.config(text=f"Chuỗi chứa ký tự không thuộc Σ: {uniq}")
            return

        if not is_final:
            self.result_badge.config(text="  ĐANG MÔ PHỎNG  ", bg=SURFACE_2, fg=MUTED)
            self.result_detail_label.config(text=step.description)
            return

        if sim.accepted:
            self.result_badge.config(text="  CHẤP NHẬN (ACCEPT)  ", bg=SUCCESS_BG, fg=SUCCESS_FG)
            self.result_detail_label.config(
                text=(
                    f"Tập trạng thái cuối S = {{{format_set(self.current_nfa._ordered(sim.final_states))}}} "
                    f"giao với F cho {{{format_set(self.current_nfa._ordered(sim.accepting_overlap))}}} ≠ ∅."
                )
            )
        else:
            self.result_badge.config(text="  TỪ CHỐI (REJECT)  ", bg=DANGER_BG, fg=DANGER_FG)
            self.result_detail_label.config(
                text=(
                    f"Tập trạng thái cuối S = {{{format_set(self.current_nfa._ordered(sim.final_states))}}} "
                    "không chứa trạng thái kết thúc nào thuộc F."
                )
            )

    def _render_trace_table(self) -> None:
        self.trace_tree.delete(*self.trace_tree.get_children())
        if not self.current_sim or not self.current_nfa:
            return
        for s in self.current_sim.steps:
            self.trace_tree.insert(
                "",
                tk.END,
                values=(
                    s.step_index,
                    "Khởi tạo" if s.symbol is None else s.symbol,
                    f"{{{format_set(self.current_nfa._ordered(s.before_move))}}}",
                    f"{{{format_set(self.current_nfa._ordered(s.after_move))}}}",
                    f"{{{format_set(self.current_nfa._ordered(s.active_states))}}}",
                    s.description,
                ),
            )

    def _on_trace_select(self, _evt: tk.Event) -> None:
        sel = self.trace_tree.selection()
        if not sel:
            return
        idx = self.trace_tree.index(sel[0])
        if idx != self.current_step:
            self._stop_auto_play()
            self.set_step(idx)

    def toggle_auto_play(self) -> None:
        if self.auto_play_job is not None:
            self._stop_auto_play()
            return
        if not self.current_sim:
            return
        if self.current_step >= len(self.current_sim.steps) - 1:
            self.set_step(0)
        self.btn_play.set_text("⏸ Tạm dừng")
        self._auto_step()

    def _auto_step(self) -> None:
        if not self.current_sim or self.current_step >= len(self.current_sim.steps) - 1:
            self._stop_auto_play()
            return
        self.set_step(self.current_step + 1)
        self.auto_play_job = self.root.after(900, self._auto_step)

    def _stop_auto_play(self) -> None:
        if self.auto_play_job is not None:
            self.root.after_cancel(self.auto_play_job)
            self.auto_play_job = None
        self.btn_play.set_text("⏯ Tự động")

    def run_batch_test(self) -> None:
        if not self.current_nfa:
            return
        self.batch_tree.delete(*self.batch_tree.get_children())
        lines = self.batch_text.get("1.0", tk.END).splitlines()
        for idx, raw in enumerate(lines, start=1):
            w = raw.rstrip("\r")
            sim = self.current_nfa.simulate(w)
            disp = f"{EPSILON} (rỗng)" if w == "" else w
            res = "ACCEPT" if sim.accepted else "REJECT"
            finals = f"{{{format_set(self.current_nfa._ordered(sim.final_states))}}}"
            self.batch_tree.insert("", tk.END, values=(idx, disp, res, finals))

    # =========================================================================
    # Bố trí & Vẽ đồ thị trên Tkinter Canvas (đường cong Bézier 20 điểm mượt)
    # =========================================================================

    def _compute_layout(self) -> None:
        if not self.current_nfa:
            return
        nfa = self.current_nfa
        states = nfa.states_order
        state_idx = {s: i for i, s in enumerate(states)}

        color: Dict[str, int] = {}
        back_edges: Set[Tuple[str, str]] = set()

        def dfs(u: str) -> None:
            color[u] = 1
            targets: List[str] = []
            for tset in nfa.transitions.get(u, {}).values():
                targets.extend(tset)
            targets.sort(key=lambda x: state_idx.get(x, 0))
            for v in targets:
                c = color.get(v, 0)
                if c == 1:
                    back_edges.add((u, v))
                elif c == 0:
                    dfs(v)
            color[u] = 2

        if nfa.start_state:
            dfs(nfa.start_state)
        for q in states:
            if q not in color:
                dfs(q)

        dag_adj: Dict[str, Set[str]] = {q: set() for q in states}
        dag_parents: Dict[str, List[str]] = {q: [] for q in states}
        in_deg: Dict[str, int] = {q: 0 for q in states}

        for u, sym_map in nfa.transitions.items():
            for targets in sym_map.values():
                for v in targets:
                    if u == v or (u, v) in back_edges:
                        continue
                    if v not in dag_adj[u]:
                        dag_adj[u].add(v)
                        dag_parents[v].append(u)
                        in_deg[v] += 1

        layers: Dict[str, int] = {q: 0 for q in states}
        queue = [q for q in states if in_deg[q] == 0]
        while queue:
            u = queue.pop(0)
            for v in dag_adj[u]:
                layers[v] = max(layers[v], layers[u] + 1)
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    queue.append(v)

        by_layer: Dict[int, List[str]] = {}
        for q, d in layers.items():
            by_layer.setdefault(d, []).append(q)

        max_per_layer = max((len(lst) for lst in by_layer.values()), default=1)
        total_layers = max(1, len(by_layer))

        col_spacing = 128
        row_spacing = 120
        x_pad = 95
        y_pad = 145

        width = max(920, x_pad * 2 + max(0, total_layers - 1) * col_spacing)
        height = max(600, y_pad * 2 + max(0, max_per_layer - 1) * row_spacing)
        self.canvas_size = (width, height)

        usable_w = width - x_pad * 2
        self.node_positions = {}
        sorted_depths = sorted(by_layer.keys())

        for col_idx, d in enumerate(sorted_depths):
            lst = by_layer[d]
            if col_idx > 0:
                def avg_y(node: str) -> float:
                    ps = [p for p in dag_parents[node] if p in self.node_positions]
                    if not ps:
                        return height / 2.0
                    return sum(self.node_positions[p][1] for p in ps) / len(ps)

                lst.sort(key=avg_y)

            x = width / 2.0 if total_layers == 1 else x_pad + (col_idx / (total_layers - 1)) * usable_w
            y_step = height / (len(lst) + 1)
            for row_idx, q in enumerate(lst):
                self.node_positions[q] = (x, y_step * (row_idx + 1))

    def _reset_layout(self) -> None:
        self._compute_layout()
        self._render_graph()

    def _change_zoom(self, delta: float) -> None:
        self._set_zoom(max(0.45, min(2.0, round(self.zoom + delta, 2))))

    def _set_zoom(self, z: float) -> None:
        self.zoom = z
        self.zoom_btn.set_text(f"{int(round(z * 100))}%")
        self._render_graph()

    def _render_graph(self) -> None:
        if not self.current_nfa:
            return
        self.canvas.delete("all")
        nfa = self.current_nfa
        z = self.zoom
        R = self.NODE_RADIUS * z
        w, h = self.canvas_size
        self.canvas.configure(scrollregion=(0, 0, w * z, h * z))

        # Lưới chấm nền nhẹ cho đồ thị nhìn chuyên nghiệp hơn
        step_g = int(40 * z)
        if step_g >= 18:
            for gx in range(step_g, int(w * z), step_g):
                for gy in range(step_g, int(h * z), step_g):
                    self.canvas.create_rectangle(gx, gy, gx + 1, gy + 1, fill="#1e293b", outline="")

        active_states = (
            self.current_sim.steps[self.current_step].active_states
            if self.current_sim
            else set()
        )
        used_edges = (
            self.current_sim.steps[self.current_step].used_edges
            if self.current_sim
            else []
        )

        edge_groups: Dict[Tuple[str, str], List[str]] = {}
        for src, sym_map in nfa.transitions.items():
            for sym, targets in sym_map.items():
                for dst in targets:
                    edge_groups.setdefault((src, dst), []).append(sym)

        # Mũi tên Start
        if nfa.start_state in self.node_positions:
            sx0, sy0 = self.node_positions[nfa.start_state]
            sx0, sy0 = sx0 * z, sy0 * z
            self.canvas.create_line(
                sx0 - 54 * z, sy0, sx0 - R - 2, sy0,
                fill=ACCENT, width=2.2, arrow=tk.LAST, arrowshape=(10, 12, 4),
            )
            self.canvas.create_text(
                sx0 - 44 * z, sy0 - 12 * z, text="Start",
                fill=ACCENT, font=(FONT_FAMILY, max(9, int(10 * z)), "bold"),
            )

        # Vẽ cạnh
        for (src, dst), symbols in edge_groups.items():
            if src not in self.node_positions or dst not in self.node_positions:
                continue
            p1x, p1y = self.node_positions[src]
            p2x, p2y = self.node_positions[dst]
            p1x, p1y, p2x, p2y = p1x * z, p1y * z, p2x * z, p2y * z

            label_text = ", ".join(symbols)
            only_eps = all(s == EPSILON for s in symbols)
            used = any(e[0] == src and e[2] == dst and e[1] in symbols for e in used_edges)

            color = WARNING if used else (ACCENT if only_eps else "#64748b")
            dash = (5, 4) if only_eps else ()
            width = 2.6 if used else 1.8

            if src == dst:
                lx, ly = p1x, p1y - R
                pts = [
                    lx - 10 * z, ly + 2,
                    lx - 22 * z, ly - 34 * z,
                    lx, ly - 42 * z,
                    lx + 22 * z, ly - 34 * z,
                    lx + 10 * z, ly - 1,
                ]
                self.canvas.create_line(
                    *pts, fill=color, width=width, dash=dash, smooth=True,
                    arrow=tk.LAST, arrowshape=(9, 11, 4),
                )
                self.canvas.create_text(
                    lx, ly - 46 * z, text=label_text,
                    fill="#fde68a" if used else TEXT_BRIGHT,
                    font=(FONT_FAMILY, max(9, int(11 * z)), "bold"),
                )
                continue

            dx, dy = p2x - p1x, p2y - p1y
            dist = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dist, dx / dist

            has_rev = (dst, src) in edge_groups
            has_inter = False
            min_x, max_x = min(p1x, p2x), max(p1x, p2x)
            mid_y = (p1y + p2y) / 2.0
            reach_y = min(140 * z, (50 + abs(dx / z) * 0.25) * z)

            span_min_y = min(p1y, p2y)
            span_max_y = max(p1y, p2y)

            for q, (qx, qy) in self.node_positions.items():
                if q in (src, dst):
                    continue
                qx, qy = qx * z, qy * z
                if min_x - R <= qx <= max_x + R:
                    if dx < -10 * z and mid_y - reach_y <= qy <= mid_y + 25 * z:
                        span_min_y = min(span_min_y, qy)
                    elif dx >= -10 * z and mid_y - 25 * z <= qy <= mid_y + reach_y:
                        span_max_y = max(span_max_y, qy)
                seg_dist, seg_t = point_to_segment_dist(qx, qy, p1x, p1y, p2x, p2y)
                if 0.05 < seg_t < 0.95 and seg_dist < R + 12 * z:
                    has_inter = True

            clearance = (95 if abs(dx / z) > 420 else 58) * z
            curve_offset = 0.0
            if dx < -10 * z:
                needed_apex = max((36 + abs(dx / z) * 0.06) * z, mid_y - (span_min_y - clearance))
                curve_offset = min(h * z * 0.95, 2.0 * needed_apex)
            elif has_inter:
                needed_apex = max((40 + abs(dx / z) * 0.06) * z, span_max_y + clearance - mid_y)
                curve_offset = min(h * z * 0.95, 2.0 * needed_apex)
            elif has_rev:
                curve_offset = 28 * z

            mx = (p1x + p2x) / 2.0 + nx * curve_offset
            my = (p1y + p2y) / 2.0 + ny * curve_offset

            d1 = math.hypot(mx - p1x, my - p1y) or 1.0
            d2 = math.hypot(p2x - mx, p2y - my) or 1.0
            sx = p1x + ((mx - p1x) / d1) * R
            sy = p1y + ((my - p1y) / d1) * R
            ex = p2x - ((p2x - mx) / d2) * (R + 2)
            ey = p2y - ((p2y - my) / d2) * (R + 2)

            if curve_offset == 0.0:
                self.canvas.create_line(
                    sx, sy, ex, ey, fill=color, width=width, dash=dash,
                    arrow=tk.LAST, arrowshape=(9, 11, 4),
                )
            else:
                # Lấy mẫu 20 điểm trên đường cong Bézier bậc 2 cho mượt và chuẩn góc mũi tên
                pts: List[float] = []
                steps_n = 20
                for k in range(steps_n + 1):
                    t = k / steps_n
                    mt = 1.0 - t
                    bx = mt * mt * sx + 2 * mt * t * mx + t * t * ex
                    by = mt * mt * sy + 2 * mt * t * my + t * t * ey
                    pts.extend((bx, by))
                self.canvas.create_line(
                    *pts, fill=color, width=width, dash=dash,
                    arrow=tk.LAST, arrowshape=(9, 11, 4),
                )

            label_x = (sx + 2 * mx + ex) / 4.0 + nx * (11 * z if curve_offset != 0 else 0)
            label_y = (sy + 2 * my + ey) / 4.0 + (
                ny * 11 * z if curve_offset != 0 else -12 * z
            )
            self.canvas.create_rectangle(
                label_x - 12 * z, label_y - 9 * z,
                label_x + 12 * z, label_y + 9 * z,
                fill=SURFACE_2, outline="",
            )
            self.canvas.create_text(
                label_x, label_y, text=label_text,
                fill="#fde68a" if used else TEXT_BRIGHT,
                font=(FONT_FAMILY, max(9, int(11 * z)), "bold"),
            )

        # Vẽ đỉnh
        for q in nfa.states_order:
            if q not in self.node_positions:
                continue
            px, py = self.node_positions[q]
            px, py = px * z, py * z
            is_active = q in active_states
            is_accept = q in nfa.accept_states

            fill = "#452a08" if is_active else BG
            stroke = WARNING if is_active else (SUCCESS if is_accept else MUTED)
            sw = 3 if is_active else 2

            if is_active:
                gr = R + 4 * z
                self.canvas.create_oval(
                    px - gr, py - gr, px + gr, py + gr,
                    fill="", outline="#78350f", width=2,
                )

            self.canvas.create_oval(
                px - R, py - R, px + R, py + R, fill=fill, outline=stroke, width=sw
            )
            if is_accept:
                ir = R - 5 * z
                self.canvas.create_oval(
                    px - ir, py - ir, px + ir, py + ir, fill="", outline=stroke, width=1.6
                )
            self.canvas.create_text(
                px, py, text=q, fill=TEXT_BRIGHT,
                font=(FONT_FAMILY, max(9, int(11 * z)), "bold"),
            )

    def _on_canvas_press(self, event: tk.Event) -> None:
        cx = self.canvas.canvasx(event.x) / self.zoom
        cy = self.canvas.canvasy(event.y) / self.zoom
        for q, (px, py) in self.node_positions.items():
            if math.hypot(cx - px, cy - py) <= self.NODE_RADIUS + 4:
                self.dragging_state = q
                self.drag_offset = (px - cx, py - cy)
                break

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if not self.dragging_state:
            return
        cx = self.canvas.canvasx(event.x) / self.zoom + self.drag_offset[0]
        cy = self.canvas.canvasy(event.y) / self.zoom + self.drag_offset[1]
        w, h = self.canvas_size
        self.node_positions[self.dragging_state] = (
            max(35.0, min(w - 35.0, cx)),
            max(35.0, min(h - 35.0, cy)),
        )
        self._render_graph()

    def _on_canvas_release(self, _event: tk.Event) -> None:
        self.dragging_state = None


def main() -> None:
    root = tk.Tk()
    NFAGuiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
