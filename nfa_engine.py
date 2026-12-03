"""
Lõi xử lý Automat hữu hạn không đơn định có dịch chuyển epsilon (NFA-ε):
M = (Q, Σ, δ, q0, F)
Hỗ trợ:
- Tính ε-closure(S), move(S, a)
- Mô phỏng từng bước kiểm tra chuỗi thuộc NFA-ε
- Xây dựng NFA-ε từ biểu thức chính quy (thuật toán Thompson)
- Đọc / xuất định dạng tệp văn bản nfa.txt (theo quy ước báo cáo THLT 22)
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

EPSILON = "ε"


@dataclass
class SimulationStep:
    step_index: int
    symbol: Optional[str]
    consumed_prefix: str
    remaining_suffix: str
    before_move: Set[str]
    after_move: Set[str]
    active_states: Set[str]
    used_edges: List[Tuple[str, str, str]]  # (from, symbol, to)
    description: str


@dataclass
class SimulationResult:
    input_str: str
    accepted: bool
    unknown_symbols: List[str]
    final_states: Set[str]
    accepting_overlap: Set[str]
    steps: List[SimulationStep]


def format_set(states: Iterable[str]) -> str:
    items = list(states)
    if not items:
        return "∅"
    return ", ".join(items)


class NFA:
    """Biểu diễn 5-bộ NFA-ε: M = (Q, Σ, δ, q0, F)."""

    def __init__(
        self,
        states: Iterable[str],
        alphabet: Iterable[str],
        transitions: Optional[Dict[str, Dict[str, Iterable[str]]]] = None,
        start_state: str = "",
        accept_states: Iterable[str] = (),
    ) -> None:
        self.states_order: List[str] = []
        self.states: Set[str] = set()
        self.alphabet_order: List[str] = []
        self.alphabet: Set[str] = set()
        self.start_state: str = start_state
        self.accept_states: Set[str] = set(accept_states)
        self.transitions: Dict[str, Dict[str, Set[str]]] = {}

        for q in states:
            self.add_state(q)
        for sym in alphabet:
            if sym and sym != EPSILON:
                self._add_symbol(sym)

        if transitions:
            for src, sym_map in transitions.items():
                self.add_state(src)
                for sym, targets in sym_map.items():
                    target_list = [targets] if isinstance(targets, str) else list(targets)
                    for dst in target_list:
                        self.add_transition(src, sym, dst)

        if self.start_state:
            self.add_state(self.start_state)
        for f in self.accept_states:
            self.add_state(f)

    def _add_symbol(self, sym: str) -> None:
        if sym != EPSILON and sym not in self.alphabet:
            self.alphabet.add(sym)
            self.alphabet_order.append(sym)

    def add_state(self, state: str) -> None:
        if state and state not in self.states:
            self.states.add(state)
            self.states_order.append(state)
            self.transitions[state] = {}

    def add_transition(self, src: str, symbol: str, dst: str) -> None:
        self.add_state(src)
        self.add_state(dst)
        sym = EPSILON if symbol in ("", EPSILON) else symbol
        if sym != EPSILON:
            self._add_symbol(sym)
        sym_map = self.transitions[src]
        if sym not in sym_map:
            sym_map[sym] = set()
        sym_map[sym].add(dst)

    def get_transitions(self, src: str, symbol: str) -> Set[str]:
        return self.transitions.get(src, {}).get(symbol, set())

    def epsilon_closure(self, input_states: Iterable[str]) -> Set[str]:
        """Tính ε-closure(S): mọi trạng thái đi tới được từ S bằng 0 hoặc nhiều bước ε."""
        closure: Set[str] = set()
        stack: List[str] = []

        for q in input_states:
            if q in self.states and q not in closure:
                closure.add(q)
                stack.append(q)

        while stack:
            curr = stack.pop()
            for nxt in self.get_transitions(curr, EPSILON):
                if nxt not in closure:
                    closure.add(nxt)
                    stack.append(nxt)

        return closure

    def all_epsilon_closures(self) -> Dict[str, Set[str]]:
        return {q: self.epsilon_closure([q]) for q in self.states_order}

    def move(self, states: Iterable[str], symbol: str) -> Set[str]:
        """Tính move(S, a) = ⋃_{q ∈ S} δ(q, a)."""
        nxt_states: Set[str] = set()
        for q in states:
            nxt_states.update(self.get_transitions(q, symbol))
        return nxt_states

    def _collect_epsilon_edges(
        self, sources: Iterable[str], closure_set: Set[str]
    ) -> List[Tuple[str, str, str]]:
        edges: List[Tuple[str, str, str]] = []
        visited: Set[str] = set(sources)
        queue: deque[str] = deque(sources)

        while queue:
            u = queue.popleft()
            for v in self.get_transitions(u, EPSILON):
                if v in closure_set:
                    edges.append((u, EPSILON, v))
                    if v not in visited:
                        visited.add(v)
                        queue.append(v)
        return edges

    def simulate(self, input_str: str) -> SimulationResult:
        """Mô phỏng NFA-ε trên chuỗi w và trả về toàn bộ vết từng bước."""
        w = "" if input_str == EPSILON else str(input_str or "")
        chars = list(w)
        unknown_symbols = [c for c in chars if c not in self.alphabet]

        initial_closure = self.epsilon_closure([self.start_state])
        steps: List[SimulationStep] = [
            SimulationStep(
                step_index=0,
                symbol=None,
                consumed_prefix="",
                remaining_suffix=w,
                before_move={self.start_state},
                after_move={self.start_state},
                active_states=initial_closure,
                used_edges=self._collect_epsilon_edges([self.start_state], initial_closure),
                description=f"Khởi tạo: ε-closure({{{self.start_state}}}) = {{{format_set(self._ordered(initial_closure))}}}",
            )
        ]

        current = initial_closure
        for i, ch in enumerate(chars):
            moved = self.move(current, ch)
            closed = self.epsilon_closure(moved)

            move_edges: List[Tuple[str, str, str]] = []
            for u in current:
                for v in self.get_transitions(u, ch):
                    move_edges.append((u, ch, v))
            eps_edges = self._collect_epsilon_edges(moved, closed)

            steps.append(
                SimulationStep(
                    step_index=i + 1,
                    symbol=ch,
                    consumed_prefix="".join(chars[: i + 1]),
                    remaining_suffix="".join(chars[i + 1 :]),
                    before_move=set(current),
                    after_move=moved,
                    active_states=closed,
                    used_edges=move_edges + eps_edges,
                    description=(
                        f"Đọc '{ch}': move({{{format_set(self._ordered(current))}}}, '{ch}') = "
                        f"{{{format_set(self._ordered(moved))}}} → ε-closure = "
                        f"{{{format_set(self._ordered(closed))}}}"
                    ),
                )
            )
            current = closed

        overlap = current & self.accept_states
        return SimulationResult(
            input_str=w,
            accepted=len(overlap) > 0,
            unknown_symbols=unknown_symbols,
            final_states=current,
            accepting_overlap=overlap,
            steps=steps,
        )

    def accepts(self, input_str: str) -> bool:
        return self.simulate(input_str).accepted

    def _ordered(self, subset: Set[str]) -> List[str]:
        return [q for q in self.states_order if q in subset]


# =========================================================================
# Thuật toán Thompson: Biểu thức chính quy (Regex) -> NFA-ε
# Hỗ trợ: | hoặc + (hợp), nối trực tiếp hoặc ·, * (Kleene star), ? (0/1), (), ε/@
# =========================================================================

def tokenize_regex(regex: str) -> List[Tuple[str, str]]:
    raw = "".join((regex or "").split())
    if not raw:
        raise ValueError("Biểu thức chính quy không được để trống.")

    tokens: List[Tuple[str, str]] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\":
            if i + 1 >= len(raw):
                raise ValueError('Dấu "\\" ở cuối biểu thức không hợp lệ.')
            tokens.append(("LITERAL", raw[i + 1]))
            i += 2
            continue
        if ch == "(":
            tokens.append(("LPAREN", "("))
        elif ch == ")":
            tokens.append(("RPAREN", ")"))
        elif ch in ("|", "+", "∪"):
            tokens.append(("UNION", "|"))
        elif ch == "*":
            tokens.append(("STAR", "*"))
        elif ch == "?":
            tokens.append(("OPT", "?"))
        elif ch in ("·", "."):
            tokens.append(("CONCAT", "·"))
        elif ch in (EPSILON, "@"):
            tokens.append(("LITERAL", EPSILON))
        else:
            tokens.append(("LITERAL", ch))
        i += 1

    # Chèn toán tử nối ngầm định
    out: List[Tuple[str, str]] = []
    can_end = {"LITERAL", "RPAREN", "STAR", "OPT"}
    can_start = {"LITERAL", "LPAREN"}
    for idx, tok in enumerate(tokens):
        out.append(tok)
        if idx + 1 < len(tokens):
            if tok[0] in can_end and tokens[idx + 1][0] in can_start:
                out.append(("CONCAT", "·"))
    return out


def to_postfix(tokens: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    prec = {"UNION": 1, "CONCAT": 2, "STAR": 3, "OPT": 3}
    unary = {"STAR", "OPT"}

    output: List[Tuple[str, str]] = []
    stack: List[Tuple[str, str]] = []

    for tok in tokens:
        ttype = tok[0]
        if ttype == "LITERAL":
            output.append(tok)
        elif ttype == "LPAREN":
            stack.append(tok)
        elif ttype == "RPAREN":
            found = False
            while stack:
                top = stack.pop()
                if top[0] == "LPAREN":
                    found = True
                    break
                output.append(top)
            if not found:
                raise ValueError('Dấu ngoặc ")" không khớp.')
        elif ttype in prec:
            if ttype in unary:
                while stack and stack[-1][0] != "LPAREN" and prec[stack[-1][0]] > prec[ttype]:
                    output.append(stack.pop())
                output.append(tok)
            else:
                while stack and stack[-1][0] != "LPAREN" and prec[stack[-1][0]] >= prec[ttype]:
                    output.append(stack.pop())
                stack.append(tok)

    while stack:
        top = stack.pop()
        if top[0] in ("LPAREN", "RPAREN"):
            raise ValueError('Dấu ngoặc "(" không khớp.')
        output.append(top)

    return output


def regex_to_nfa(regex: str) -> NFA:
    tokens = tokenize_regex(regex)
    postfix = to_postfix(tokens)

    counter = 0

    def new_state() -> str:
        nonlocal counter
        name = f"q{counter}"
        counter += 1
        return name

    transitions: Dict[str, Dict[str, List[str]]] = {}
    alphabet: List[str] = []

    def add_edge(src: str, sym: str, dst: str) -> None:
        transitions.setdefault(src, {}).setdefault(sym, []).append(dst)
        if sym != EPSILON and sym not in alphabet:
            alphabet.append(sym)

    stack: List[Tuple[str, str]] = []
    for ttype, tval in postfix:
        if ttype == "LITERAL":
            s, e = new_state(), new_state()
            add_edge(s, tval, e)
            stack.append((s, e))
        elif ttype == "CONCAT":
            if len(stack) < 2:
                raise ValueError("Biểu thức nối không hợp lệ.")
            b_s, b_e = stack.pop()
            a_s, a_e = stack.pop()
            add_edge(a_e, EPSILON, b_s)
            stack.append((a_s, b_e))
        elif ttype == "UNION":
            if len(stack) < 2:
                raise ValueError('Biểu thức hợp "+" / "|" không hợp lệ.')
            b_s, b_e = stack.pop()
            a_s, a_e = stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, a_s)
            add_edge(s, EPSILON, b_s)
            add_edge(a_e, EPSILON, e)
            add_edge(b_e, EPSILON, e)
            stack.append((s, e))
        elif ttype == "STAR":
            if not stack:
                raise ValueError('Toán tử "*" thiếu toán hạng.')
            a_s, a_e = stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, a_s)
            add_edge(s, EPSILON, e)
            add_edge(a_e, EPSILON, a_s)
            add_edge(a_e, EPSILON, e)
            stack.append((s, e))
        elif ttype == "OPT":
            if not stack:
                raise ValueError('Toán tử "?" thiếu toán hạng.')
            a_s, a_e = stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, a_s)
            add_edge(s, EPSILON, e)
            add_edge(a_e, EPSILON, e)
            stack.append((s, e))

    if len(stack) != 1:
        raise ValueError("Biểu thức chính quy không hợp lệ.")

    start, end = stack[0]
    states = [f"q{i}" for i in range(counter)]
    return NFA(
        states=states,
        alphabet=alphabet,
        transitions=transitions,
        start_state=start,
        accept_states=[end],
    )


# =========================================================================
# Đọc / Xuất file văn bản nfa.txt (quy ước báo cáo THLT 22)
# =========================================================================

def parse_nfa_txt(text: str) -> NFA:
    lines = [
        line.strip()
        for line in str(text or "").splitlines()
        if line.strip() and not line.strip().startswith("//")
    ]
    if len(lines) < 4:
        raise ValueError(
            "File không hợp lệ, vui lòng chọn file khác (cần ít nhất 4 dòng cho Q, Σ, q₀, F)."
        )

    states = lines[0].split()
    alphabet = lines[1].split()
    start_state = lines[2]
    accept_states = lines[3].split()

    if not states or not alphabet or not start_state or not accept_states:
        raise ValueError(
            "File không hợp lệ, vui lòng chọn file khác (thiếu dữ liệu Q, Σ, q₀ hoặc F)."
        )

    state_set = set(states)
    if start_state not in state_set:
        raise ValueError(f'File không hợp lệ: trạng thái bắt đầu "{start_state}" không thuộc Q.')
    for f in accept_states:
        if f not in state_set:
            raise ValueError(f'File không hợp lệ: trạng thái kết thúc "{f}" không thuộc Q.')

    nfa = NFA(
        states=states,
        alphabet=alphabet,
        transitions={},
        start_state=start_state,
        accept_states=accept_states,
    )

    current_source: Optional[str] = None
    for idx in range(4, len(lines)):
        parts = lines[idx].split()
        if len(parts) == 1:
            current_source = parts[0]
            if current_source not in state_set:
                raise ValueError(
                    f'File không hợp lệ: trạng thái "{current_source}" ở dòng {idx + 1} không thuộc Q.'
                )
        elif len(parts) >= 2:
            if not current_source:
                raise ValueError(f'File không hợp lệ: thiếu trạng thái nguồn trước dòng "{lines[idx]}".')
            raw_sym = parts[0]
            sym = EPSILON if raw_sym in ("e", "eps", "@", EPSILON) else raw_sym
            if sym != EPSILON and sym not in nfa.alphabet:
                raise ValueError(f'File không hợp lệ: nhãn "{sym}" không nằm trong bảng chữ cái Σ.')
            for target in parts[1:]:
                if target not in state_set:
                    raise ValueError(f'File không hợp lệ: trạng thái đích "{target}" không thuộc Q.')
                nfa.add_transition(current_source, sym, target)

    return nfa


def export_nfa_txt(nfa: NFA) -> str:
    out = [
        " ".join(nfa.states_order),
        " ".join(nfa.alphabet_order),
        nfa.start_state,
        " ".join(q for q in nfa.states_order if q in nfa.accept_states),
    ]
    for q in nfa.states_order:
        sym_map = nfa.transitions.get(q, {})
        if not sym_map:
            continue
        out.append(q)
        for sym, targets in sym_map.items():
            label = "e" if sym == EPSILON else sym
            ordered_targets = [t for t in nfa.states_order if t in targets]
            out.append(f"{label} {' '.join(ordered_targets)}")
    return "\n".join(out)


# =========================================================================
# Các ví dụ mẫu (Presets)
# =========================================================================

PRESETS = [
    {
        "id": "a-star",
        "name": "Cơ bản: Sao Kleene — a*",
        "mode": "regex",
        "regex": "a*",
        "sample_tests": [("", True), ("a", True), ("aaa", True), ("b", False)],
    },
    {
        "id": "ends-abb",
        "name": 'Chuỗi kết thúc bằng "abb" — (a+b)*abb',
        "mode": "regex",
        "regex": "(a+b)*abb",
        "sample_tests": [
            ("abb", True),
            ("aabb", True),
            ("bababb", True),
            ("ab", False),
            ("", False),
        ],
    },
    {
        "id": "contains-abb",
        "name": 'Ví dụ 2: Chứa chuỗi con "abb" — (a+b)*abb(a+b)*',
        "mode": "regex",
        "regex": "(a+b)*abb(a+b)*",
        "sample_tests": [
            ("abb", True),
            ("aabba", True),
            ("babbb", True),
            ("aba", False),
            ("", False),
        ],
    },
    {
        "id": "report-fig1",
        "name": "Báo cáo THLT 22 (Hình 1): 0*1*2* có ε",
        "mode": "manual",
        "nfa_config": {
            "states": ["q0", "q1", "q2"],
            "alphabet": ["0", "1", "2"],
            "start_state": "q0",
            "accept_states": ["q2"],
            "transitions": {
                "q0": {"0": ["q0"], EPSILON: ["q1"]},
                "q1": {"1": ["q1"], EPSILON: ["q2"]},
                "q2": {"2": ["q2"]},
            },
        },
        "sample_tests": [("012", True), ("001122", True), ("", True), ("210", False)],
    },
    {
        "id": "report-fig4",
        "name": "Báo cáo THLT 22 (Hình 4): File nfa.txt mẫu",
        "mode": "manual",
        "nfa_config": {
            "states": ["1", "2", "3", "4", "5", "6", "7", "8"],
            "alphabet": ["a", "b", "c"],
            "start_state": "1",
            "accept_states": ["4"],
            "transitions": {
                "1": {EPSILON: ["2", "5"]},
                "2": {"a": ["3"]},
                "3": {"c": ["4"]},
                "5": {EPSILON: ["6", "7"]},
                "6": {"a": ["8"]},
                "7": {"b": ["8"]},
                "8": {EPSILON: ["1"]},
            },
        },
        "sample_tests": [("ac", True), ("aac", True), ("abac", True), ("bc", False), ("", False)],
    },
    {
        "id": "report-fig14",
        "name": "Báo cáo THLT 22 (Hình 14): 11 trạng thái (0..10)",
        "mode": "manual",
        "nfa_config": {
            "states": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
            "alphabet": ["a", "b"],
            "start_state": "0",
            "accept_states": ["5", "10"],
            "transitions": {
                "0": {EPSILON: ["1", "7"]},
                "1": {"a": ["1", "5"], EPSILON: ["2", "4"]},
                "2": {"a": ["3"]},
                "3": {EPSILON: ["6"]},
                "4": {"b": ["5"]},
                "5": {EPSILON: ["6"]},
                "6": {EPSILON: ["1", "7"]},
                "7": {"a": ["8"]},
                "8": {"b": ["9"]},
                "9": {"b": ["10"]},
            },
        },
        "sample_tests": [("abb", True), ("a", True), ("b", True), ("", False)],
    },
]
