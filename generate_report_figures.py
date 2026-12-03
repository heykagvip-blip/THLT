"""
Sinh bộ 5 hình minh hoạ học thuật độc lập (300 DPI) cho báo cáo Word.
Toàn bộ ví dụ được thiết kế riêng từ nfa_engine.py, không trùng với báo cáo mẫu.
"""

from __future__ import annotations

import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

from nfa_engine import EPSILON, parse_nfa_txt, regex_to_nfa

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "report_assets")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Serif"
plt.rcParams["mathtext.fontset"] = "stix"


def draw_state(ax, x: float, y: float, label: str, r: float = 0.34,
               is_accept: bool = False, is_active: bool = False) -> None:
    face = "#FFF4E5" if is_active else "#FFFFFF"
    edge = "#C05621" if is_active else "#1A202C"
    lw = 2.0 if is_active else 1.4
    c = Circle((x, y), r, facecolor=face, edgecolor=edge, linewidth=lw, zorder=4)
    ax.add_patch(c)
    if is_accept:
        c2 = Circle((x, y), r - 0.07, facecolor="none", edgecolor=edge, linewidth=1.2, zorder=5)
        ax.add_patch(c2)
    ax.text(x, y, label, ha="center", va="center", fontsize=11, fontweight="bold",
            color="#1A202C", zorder=6)


def draw_start_arrow(ax, x: float, y: float, r: float = 0.34) -> None:
    arr = FancyArrowPatch(
        (x - 0.95, y), (x - r - 0.02, y),
        arrowstyle="-|>", mutation_scale=13, linewidth=1.4, color="#1A202C", zorder=3
    )
    ax.add_patch(arr)
    ax.text(x - 0.72, y + 0.16, "Start", ha="center", va="bottom", fontsize=9.5, style="italic")


def draw_edge(ax, p1: tuple[float, float], p2: tuple[float, float], label: str,
              r: float = 0.34, rad: float = 0.0, dashed: bool = False,
              highlight: bool = False, label_offset: tuple[float, float] = (0.0, 0.16)) -> None:
    x1, y1 = p1
    x2, y2 = p2
    color = "#C05621" if highlight else ("#2B6CB0" if dashed else "#1A202C")
    ls = (0, (4, 3)) if dashed else "-"
    lw = 1.8 if highlight else 1.3

    dx, dy = x2 - x1, y2 - y1
    angle = math.atan2(dy, dx)
    bend_angle = rad * 0.85
    sx = x1 + r * math.cos(angle - bend_angle)
    sy = y1 + r * math.sin(angle - bend_angle)
    ex = x2 - (r + 0.03) * math.cos(angle + bend_angle)
    ey = y2 - (r + 0.03) * math.sin(angle + bend_angle)

    arr = FancyArrowPatch(
        (sx, sy), (ex, ey),
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>", mutation_scale=12,
        linewidth=lw, linestyle=ls, color=color, zorder=3
    )
    ax.add_patch(arr)

    mx = (sx + ex) / 2.0 + dy * rad * 0.5 + label_offset[0]
    my = (sy + ey) / 2.0 - dx * rad * 0.5 + label_offset[1]
    ax.text(
        mx, my, label, ha="center", va="center", fontsize=10.5,
        color=color, fontweight="bold" if highlight else "normal",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.88),
        zorder=7
    )


def draw_self_loop(ax, x: float, y: float, label: str, r: float = 0.34) -> None:
    sx, sy = x - 0.17, y + r - 0.03
    ex, ey = x + 0.17, y + r - 0.03
    arr = FancyArrowPatch(
        (sx, sy), (ex, ey),
        connectionstyle="arc3,rad=-1.6",
        arrowstyle="-|>", mutation_scale=11,
        linewidth=1.3, color="#1A202C", zorder=3
    )
    ax.add_patch(arr)
    ax.text(x, y + r + 0.44, label, ha="center", va="center", fontsize=10.5, zorder=7)


def make_fig1_signed_binary() -> None:
    """Ví dụ riêng: NFA-ε nhận hằng số nhị phân có dấu tuỳ chọn (+|-|ε)(0|1)+."""
    fig, ax = plt.subplots(figsize=(6.8, 2.5), dpi=300)
    ax.set_xlim(-1.4, 5.4)
    ax.set_ylim(-0.85, 1.35)
    ax.set_aspect("equal")
    ax.axis("off")

    pts = {"q0": (0.0, 0.1), "q1": (2.3, 0.1), "q2": (4.5, 0.1)}
    draw_start_arrow(ax, *pts["q0"])
    draw_state(ax, *pts["q0"], "$q_0$")
    draw_state(ax, *pts["q1"], "$q_1$")
    draw_state(ax, *pts["q2"], "$q_2$", is_accept=True)

    # q0 -> q1 qua +, - (cung trên) và ε (cung dưới nét đứt)
    draw_edge(ax, pts["q0"], pts["q1"], "$+, -$", rad=-0.28, dashed=False, label_offset=(0, 0.18))
    draw_edge(ax, pts["q0"], pts["q1"], "$\\varepsilon$", rad=0.28, dashed=True, label_offset=(0, -0.18))

    # q1 -> q2 qua 0, 1 và khuyên tại q2 qua 0, 1
    draw_edge(ax, pts["q1"], pts["q2"], "$0, 1$", dashed=False, label_offset=(0, 0.18))
    draw_self_loop(ax, *pts["q2"], "$0, 1$")

    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT_DIR, "fig1_signed_binary.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig2_thompson() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 4.6), dpi=300)
    titles = [
        "(a) Ký tự cơ sở $a \\in \\Sigma \\cup \\{\\varepsilon\\}$",
        "(b) Phép nối $R_1 \\cdot R_2$",
        "(c) Phép hợp $R_1 + R_2$",
        "(d) Bao đóng Kleene $R^*$",
    ]

    for ax, title in zip(axes.flat, titles):
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, fontsize=10, pad=6)

    ax = axes[0, 0]
    ax.set_xlim(-1.2, 3.0)
    ax.set_ylim(-0.8, 0.9)
    draw_start_arrow(ax, 0.0, 0.0, r=0.28)
    draw_state(ax, 0.0, 0.0, "$s$", r=0.28)
    draw_state(ax, 2.0, 0.0, "$f$", r=0.28, is_accept=True)
    draw_edge(ax, (0.0, 0.0), (2.0, 0.0), "$a$", r=0.28, label_offset=(0, 0.18))

    ax = axes[0, 1]
    ax.set_xlim(-1.1, 4.8)
    ax.set_ylim(-0.8, 0.9)
    draw_start_arrow(ax, 0.0, 0.0, r=0.25)
    for x, lbl, acc in [(0.0, "$s_1$", False), (1.3, "$f_1$", False), (2.7, "$s_2$", False), (4.0, "$f_2$", True)]:
        draw_state(ax, x, 0.0, lbl, r=0.25, is_accept=acc)
    draw_edge(ax, (0.0, 0.0), (1.3, 0.0), "$R_1$", r=0.25, label_offset=(0, 0.2))
    draw_edge(ax, (1.3, 0.0), (2.7, 0.0), "$\\varepsilon$", r=0.25, dashed=True, label_offset=(0, 0.2))
    draw_edge(ax, (2.7, 0.0), (4.0, 0.0), "$R_2$", r=0.25, label_offset=(0, 0.2))

    ax = axes[1, 0]
    ax.set_xlim(-1.1, 4.5)
    ax.set_ylim(-1.15, 1.15)
    draw_start_arrow(ax, 0.0, 0.0, r=0.24)
    pts_u = {
        "s": (0.0, 0.0),
        "s1": (1.2, 0.65), "f1": (2.6, 0.65),
        "s2": (1.2, -0.65), "f2": (2.6, -0.65),
        "f": (3.8, 0.0),
    }
    for k, (x, y) in pts_u.items():
        lbl = f"${k[0]}_{k[1]}$" if len(k) == 2 else f"${k}$"
        draw_state(ax, x, y, lbl, r=0.24, is_accept=(k == "f"))
    draw_edge(ax, pts_u["s"], pts_u["s1"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(-0.1, 0.14))
    draw_edge(ax, pts_u["s"], pts_u["s2"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(-0.1, -0.16))
    draw_edge(ax, pts_u["s1"], pts_u["f1"], "$R_1$", r=0.24, label_offset=(0, 0.2))
    draw_edge(ax, pts_u["s2"], pts_u["f2"], "$R_2$", r=0.24, label_offset=(0, 0.2))
    draw_edge(ax, pts_u["f1"], pts_u["f"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(0.1, 0.14))
    draw_edge(ax, pts_u["f2"], pts_u["f"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(0.1, -0.16))

    ax = axes[1, 1]
    ax.set_xlim(-1.1, 4.8)
    ax.set_ylim(-1.15, 1.15)
    draw_start_arrow(ax, 0.0, 0.0, r=0.24)
    pts_k = {"s": (0.0, 0.0), "s1": (1.35, 0.0), "f1": (2.75, 0.0), "f": (4.1, 0.0)}
    for k, (x, y) in pts_k.items():
        lbl = f"${k[0]}_{k[1]}$" if len(k) == 2 else f"${k}$"
        draw_state(ax, x, y, lbl, r=0.24, is_accept=(k == "f"))
    draw_edge(ax, pts_k["s"], pts_k["s1"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(0, 0.18))
    draw_edge(ax, pts_k["s1"], pts_k["f1"], "$R$", r=0.24, label_offset=(0, 0.18))
    draw_edge(ax, pts_k["f1"], pts_k["f"], "$\\varepsilon$", r=0.24, dashed=True, label_offset=(0, 0.18))
    draw_edge(ax, pts_k["f1"], pts_k["s1"], "$\\varepsilon$", r=0.24, rad=0.72, dashed=True, label_offset=(0, 0.16))
    draw_edge(ax, pts_k["s"], pts_k["f"], "$\\varepsilon$", r=0.24, rad=0.45, dashed=True, label_offset=(0, -0.16))

    fig.tight_layout(pad=0.4)
    fig.savefig(os.path.join(OUT_DIR, "fig2_thompson_rules.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig3_architecture() -> None:
    fig, ax = plt.subplots(figsize=(7.6, 2.9), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    boxes = [
        (0.2, 1.95, 2.45, 1.25, "#EDF2F7", "Nguồn đặc tả đầu vào\n• Biểu thức chính quy\n• Tệp đặc tả (.txt)\n• Bảng 5-bộ thủ công"),
        (3.35, 1.85, 3.25, 1.4, "#EBF8FF", "Tầng lõi (nfa_engine.py)\n• regex_to_nfa / parse_nfa_txt\n• Lớp NFA: epsilon_closure,\n  move, simulate, accepts"),
        (7.3, 1.95, 2.5, 1.25, "#F0FFF4", "Tầng hiển thị (gui.py)\n• Phân tầng DAG & Bézier\n• Bảng δ, ε-closure(q)\n• Băng ký tự & vết từng bước"),
        (3.35, 0.2, 3.25, 1.05, "#FAF5FF", "Kiểm chứng (test_nfa_engine.py)\n• 5 nhóm ca kiểm thử unittest\n• Kiểm tra chu trình ε & biên"),
    ]
    for x, y, w, h, fc, txt in boxes:
        patch = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=fc, edgecolor="#2D3748", linewidth=1.2
        )
        ax.add_patch(patch)
        lines = txt.split("\n")
        ax.text(x + w / 2, y + h - 0.24, lines[0], ha="center", va="center",
                fontsize=9.2, fontweight="bold", color="#1A202C")
        ax.text(x + 0.16, y + h - 0.48, "\n".join(lines[1:]), ha="left", va="top",
                fontsize=8.5, color="#2D3748", linespacing=1.35)

    arrows = [
        ((2.75, 2.55), (3.25, 2.55)),
        ((6.7, 2.55), (7.2, 2.55)),
        ((4.98, 1.33), (4.98, 1.77)),
    ]
    for s, e in arrows:
        ax.add_patch(FancyArrowPatch(s, e, arrowstyle="<|-|>", mutation_scale=12,
                                     linewidth=1.3, color="#2D3748"))

    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT_DIR, "fig3_architecture.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig4_abb_simulation() -> None:
    nfa = regex_to_nfa("(a+b)*abb")
    sim = nfa.simulate("abb")
    active_final = sim.final_states

    fig, ax = plt.subplots(figsize=(8.6, 3.5), dpi=300)
    ax.set_xlim(-1.0, 11.1)
    ax.set_ylim(-1.75, 2.05)
    ax.set_aspect("equal")
    ax.axis("off")

    pos = {
        "q6": (0.0, 0.0),
        "q4": (1.05, 0.0),
        "q0": (2.05, 0.75),
        "q1": (3.15, 0.75),
        "q2": (2.05, -0.75),
        "q3": (3.15, -0.75),
        "q5": (4.15, 0.0),
        "q7": (5.15, 0.0),
        "q8": (6.1, 0.0),
        "q9": (7.0, 0.0),
        "q10": (7.9, 0.0),
        "q11": (8.8, 0.0),
        "q12": (9.65, 0.0),
        "q13": (10.55, 0.0),
    }

    draw_start_arrow(ax, *pos[nfa.start_state], r=0.28)
    for q in nfa.states_order:
        if q not in pos:
            continue
        draw_state(
            ax, *pos[q], q, r=0.28,
            is_accept=(q in nfa.accept_states),
            is_active=(q in active_final),
        )

    for src, sym_map in nfa.transitions.items():
        for sym, targets in sym_map.items():
            for dst in targets:
                if src not in pos or dst not in pos:
                    continue
                is_eps = (sym == EPSILON)
                lbl = "$\\varepsilon$" if is_eps else sym
                rad = 0.0
                off = (0.0, 0.17)
                if src == "q5" and dst == "q4":
                    rad = 1.12
                    off = (0.0, 0.22)
                elif src == "q6" and dst == "q7":
                    rad = 0.62
                    off = (0.0, -0.2)
                elif pos[dst][1] > pos[src][1] + 0.1:
                    off = (-0.08, 0.14)
                elif pos[dst][1] < pos[src][1] - 0.1:
                    off = (-0.08, -0.15)
                draw_edge(ax, pos[src], pos[dst], lbl, r=0.28, rad=rad, dashed=is_eps, label_offset=off)

    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT_DIR, "fig4_abb_simulation.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig5_demo_txt_graph() -> None:
    """Đồ thị từ tệp nfa_demo.txt riêng: ngôn ngữ (ab)*(a+ε)c gồm 6 trạng thái s0..s5."""
    with open(os.path.join(BASE_DIR, "nfa_demo.txt"), "r", encoding="utf-8") as f:
        nfa = parse_nfa_txt(f.read())
    sim = nfa.simulate("abc")

    fig, ax = plt.subplots(figsize=(7.4, 3.3), dpi=300)
    ax.set_xlim(-1.1, 6.2)
    ax.set_ylim(-1.45, 1.9)
    ax.set_aspect("equal")
    ax.axis("off")

    pos = {
        "s0": (0.0, 0.0),
        "s1": (1.6, 0.85),
        "s2": (3.4, 0.85),
        "s3": (1.6, -0.7),
        "s4": (3.4, -0.7),
        "s5": (5.1, -0.7),
    }
    draw_start_arrow(ax, *pos["s0"], r=0.3)
    for q in nfa.states_order:
        draw_state(
            ax, *pos[q], q, r=0.3,
            is_accept=(q in nfa.accept_states),
            is_active=(q in sim.final_states),
        )

    for src, sym_map in nfa.transitions.items():
        for sym, targets in sym_map.items():
            for dst in targets:
                is_eps = (sym == EPSILON)
                lbl = "$\\varepsilon$" if is_eps else sym
                rad = 0.0
                off = (0.0, 0.17)
                if src == "s2" and dst == "s0":
                    rad = 0.68
                    off = (-0.15, 0.24)
                elif src == "s3" and dst == "s4" and not is_eps:
                    rad = -0.26
                    off = (0.0, 0.18)
                elif src == "s3" and dst == "s4" and is_eps:
                    rad = 0.26
                    off = (0.0, -0.18)
                draw_edge(ax, pos[src], pos[dst], lbl, r=0.3, rad=rad, dashed=is_eps, label_offset=off)

    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT_DIR, "fig5_demo_txt_graph.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_signed_binary()
    make_fig2_thompson()
    make_fig3_architecture()
    make_fig4_abb_simulation()
    make_fig5_demo_txt_graph()
    print("Generated 5 original figures in", OUT_DIR)
