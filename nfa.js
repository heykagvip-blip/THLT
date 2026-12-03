(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.NFALib = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const EPSILON = 'ε';

  /**
   * Biểu diễn một Automat hữu hạn không đơn định có dịch chuyển epsilon (NFA-ε):
   * M = (Q, Σ, δ, q0, F)
   */
  class NFA {
    /**
     * @param {Object} config
     * @param {Iterable<string>} config.states - Tập trạng thái Q
     * @param {Iterable<string>} config.alphabet - Bảng chữ cái Σ (không chứa ε)
     * @param {Object|Map} config.transitions - Hàm chuyển δ: state -> { symbol -> [nextStates] }
     * @param {string} config.startState - Trạng thái bắt đầu q0
     * @param {Iterable<string>} config.acceptStates - Tập trạng thái kết thúc F
     */
    constructor({ states, alphabet, transitions, startState, acceptStates }) {
      this.states = new Set(states);
      this.alphabet = new Set(Array.from(alphabet).filter((s) => s !== EPSILON && s !== ''));
      this.startState = startState;
      this.acceptStates = new Set(acceptStates);
      this.transitions = new Map();

      for (const q of this.states) {
        this.transitions.set(q, new Map());
      }

      if (transitions instanceof Map) {
        for (const [from, symMap] of transitions.entries()) {
          if (!this.states.has(from)) this.addState(from);
          for (const [sym, targets] of symMap.entries()) {
            for (const to of targets) {
              this.addTransition(from, sym, to);
            }
          }
        }
      } else if (transitions && typeof transitions === 'object') {
        for (const [from, symObj] of Object.entries(transitions)) {
          if (!this.states.has(from)) this.addState(from);
          for (const [sym, targets] of Object.entries(symObj || {})) {
            const list = Array.isArray(targets) ? targets : [targets];
            for (const to of list) {
              this.addTransition(from, sym, to);
            }
          }
        }
      }

      if (this.startState && !this.states.has(this.startState)) {
        this.states.add(this.startState);
        this.transitions.set(this.startState, new Map());
      }
      for (const f of this.acceptStates) {
        if (!this.states.has(f)) {
          this.states.add(f);
          this.transitions.set(f, new Map());
        }
      }
    }

    addState(state) {
      if (!this.states.has(state)) {
        this.states.add(state);
        this.transitions.set(state, new Map());
      }
    }

    addTransition(from, symbol, to) {
      this.addState(from);
      this.addState(to);
      const sym = symbol === '' || symbol === EPSILON ? EPSILON : symbol;
      if (sym !== EPSILON) {
        this.alphabet.add(sym);
      }
      const symMap = this.transitions.get(from);
      if (!symMap.has(sym)) {
        symMap.set(sym, new Set());
      }
      symMap.get(sym).add(to);
    }

    getTransitions(from, symbol) {
      const symMap = this.transitions.get(from);
      if (!symMap) return new Set();
      return symMap.get(symbol) || new Set();
    }

    /**
     * Tính ε-closure(S): tập tất cả các trạng thái có thể đi tới từ S
     * chỉ bằng 0 hoặc nhiều bước chuyển ε.
     * @param {Iterable<string>|string} inputStates
     * @returns {Set<string>}
     */
    epsilonClosure(inputStates) {
      const initial = typeof inputStates === 'string' ? [inputStates] : Array.from(inputStates);
      const closure = new Set();
      const stack = [];

      for (const q of initial) {
        if (this.states.has(q) && !closure.has(q)) {
          closure.add(q);
          stack.push(q);
        }
      }

      while (stack.length > 0) {
        const current = stack.pop();
        const epsTargets = this.getTransitions(current, EPSILON);
        for (const next of epsTargets) {
          if (!closure.has(next)) {
            closure.add(next);
            stack.push(next);
          }
        }
      }

      return closure;
    }

    /**
     * Tính bảng ε-closure(q) cho mọi trạng thái q ∈ Q.
     * @returns {Map<string, Set<string>>}
     */
    allEpsilonClosures() {
      const result = new Map();
      for (const q of this.states) {
        result.set(q, this.epsilonClosure([q]));
      }
      return result;
    }

    /**
     * Tính move(S, a) = ⋃_{q ∈ S} δ(q, a).
     * @param {Iterable<string>} states
     * @param {string} symbol
     * @returns {Set<string>}
     */
    move(states, symbol) {
      const nextStates = new Set();
      for (const q of states) {
        const targets = this.getTransitions(q, symbol);
        for (const t of targets) {
          nextStates.add(t);
        }
      }
      return nextStates;
    }

    /**
     * Mô phỏng NFA-ε trên chuỗi đầu vào w, trả về toàn bộ vết (trace) từng bước.
     * @param {string} input
     * @returns {Object}
     */
    simulate(input) {
      const w = input === EPSILON ? '' : String(input ?? '');
      const chars = Array.from(w);

      // Kiểm tra xem chuỗi có ký tự ngoài bảng chữ cái không
      const unknownSymbols = chars.filter((c) => !this.alphabet.has(c));

      const initialClosure = this.epsilonClosure([this.startState]);
      const steps = [
        {
          stepIndex: 0,
          symbol: null,
          consumedPrefix: '',
          remainingSuffix: w,
          beforeMove: new Set([this.startState]),
          afterMove: new Set([this.startState]),
          activeStates: initialClosure,
          usedEdges: this._collectEpsilonEdges([this.startState], initialClosure),
          description: `Khởi tạo: ε-closure({${this.startState}}) = {${formatSet(initialClosure)}}`
        }
      ];

      let currentStates = initialClosure;

      for (let i = 0; i < chars.length; i++) {
        const ch = chars[i];
        const moved = this.move(currentStates, ch);
        const closed = this.epsilonClosure(moved);

        const moveEdges = [];
        for (const from of currentStates) {
          for (const to of this.getTransitions(from, ch)) {
            moveEdges.push({ from, symbol: ch, to });
          }
        }
        const epsEdges = this._collectEpsilonEdges(moved, closed);

        steps.push({
          stepIndex: i + 1,
          symbol: ch,
          consumedPrefix: chars.slice(0, i + 1).join(''),
          remainingSuffix: chars.slice(i + 1).join(''),
          beforeMove: new Set(currentStates),
          afterMove: moved,
          activeStates: closed,
          usedEdges: [...moveEdges, ...epsEdges],
          description:
            `Đọc '${ch}': move({${formatSet(currentStates)}}, '${ch}') = {${formatSet(moved)}}` +
            ` → ε-closure = {${formatSet(closed)}}`
        });

        currentStates = closed;
      }

      const acceptingOverlap = new Set(
        Array.from(currentStates).filter((q) => this.acceptStates.has(q))
      );
      const accepted = acceptingOverlap.size > 0;

      return {
        input: w,
        accepted,
        unknownSymbols,
        finalStates: currentStates,
        acceptingOverlap,
        steps
      };
    }

    _collectEpsilonEdges(sources, closureSet) {
      const edges = [];
      const visited = new Set(sources);
      const queue = Array.from(sources);

      while (queue.length > 0) {
        const u = queue.shift();
        for (const v of this.getTransitions(u, EPSILON)) {
          if (closureSet.has(v)) {
            edges.push({ from: u, symbol: EPSILON, to: v });
            if (!visited.has(v)) {
              visited.add(v);
              queue.push(v);
            }
          }
        }
      }
      return edges;
    }

    /**
     * Kiểm tra nhanh chuỗi có thuộc ngôn ngữ của NFA-ε không.
     * @param {string} input
     * @returns {boolean}
     */
    accepts(input) {
      return this.simulate(input).accepted;
    }

    /**
     * Xuất cấu trúc dạng JSON thuần để hiển thị hoặc chỉnh sửa.
     */
    toPlainObject() {
      const transObj = {};
      for (const q of this.states) {
        const symMap = this.transitions.get(q);
        if (symMap && symMap.size > 0) {
          transObj[q] = {};
          for (const [sym, targets] of symMap.entries()) {
            transObj[q][sym] = Array.from(targets);
          }
        }
      }
      return {
        states: Array.from(this.states),
        alphabet: Array.from(this.alphabet),
        startState: this.startState,
        acceptStates: Array.from(this.acceptStates),
        transitions: transObj
      };
    }
  }

  function formatSet(set) {
    if (!set || set.size === 0) return '∅';
    return Array.from(set).join(', ');
  }

  // =========================================================================
  // Thompson's Construction: Biểu thức chính quy (Regex) -> NFA-ε
  // Hỗ trợ: | (hợp), nối ngầm định hoặc ·, * (Kleene star), + (1+), ? (0/1), (), ε
  // =========================================================================

  function tokenizeRegex(regex) {
    const raw = (regex || '').replace(/\s+/g, '');
    if (!raw) {
      throw new Error('Biểu thức chính quy không được để trống.');
    }

    const tokens = [];
    for (let i = 0; i < raw.length; i++) {
      const ch = raw[i];
      if (ch === '\\') {
        if (i + 1 >= raw.length) {
          throw new Error('Dấu "\\" ở cuối biểu thức không hợp lệ.');
        }
        tokens.push({ type: 'LITERAL', value: raw[i + 1] });
        i++;
      } else if (ch === '(') {
        tokens.push({ type: 'LPAREN', value: '(' });
      } else if (ch === ')') {
        tokens.push({ type: 'RPAREN', value: ')' });
      } else if (ch === '|' || ch === '+' || ch === '∪') {
        tokens.push({ type: 'UNION', value: '|' });
      } else if (ch === '*') {
        tokens.push({ type: 'STAR', value: '*' });
      } else if (ch === '?') {
        tokens.push({ type: 'OPT', value: '?' });
      } else if (ch === '·' || ch === '.') {
        tokens.push({ type: 'CONCAT', value: '·' });
      } else if (ch === EPSILON || ch === '@') {
        tokens.push({ type: 'LITERAL', value: EPSILON });
      } else {
        tokens.push({ type: 'LITERAL', value: ch });
      }
    }

    // Chèn toán tử nối ngầm định (CONCAT)
    const output = [];
    const canEndAtom = (t) =>
      t.type === 'LITERAL' ||
      t.type === 'RPAREN' ||
      t.type === 'STAR' ||
      t.type === 'PLUS' ||
      t.type === 'OPT';
    const canStartAtom = (t) => t.type === 'LITERAL' || t.type === 'LPAREN';

    for (let i = 0; i < tokens.length; i++) {
      const curr = tokens[i];
      output.push(curr);
      if (i + 1 < tokens.length) {
        const next = tokens[i + 1];
        if (canEndAtom(curr) && canStartAtom(next)) {
          output.push({ type: 'CONCAT', value: '·' });
        }
      }
    }

    return output;
  }

  function toPostfix(tokens) {
    const precedence = {
      UNION: 1,
      CONCAT: 2,
      STAR: 3,
      PLUS: 3,
      OPT: 3
    };
    const isUnary = (t) => t.type === 'STAR' || t.type === 'PLUS' || t.type === 'OPT';
    const isOperator = (t) => t.type in precedence;

    const output = [];
    const stack = [];

    for (const token of tokens) {
      if (token.type === 'LITERAL') {
        output.push(token);
      } else if (token.type === 'LPAREN') {
        stack.push(token);
      } else if (token.type === 'RPAREN') {
        let found = false;
        while (stack.length > 0) {
          const top = stack.pop();
          if (top.type === 'LPAREN') {
            found = true;
            break;
          }
          output.push(top);
        }
        if (!found) {
          throw new Error('Dấu ngoặc ")" không khớp.');
        }
      } else if (isOperator(token)) {
        if (isUnary(token)) {
          // Toán tử hậu tố 1 ngôi áp dụng trực tiếp cho toán hạng vừa đẩy ra
          while (
            stack.length > 0 &&
            stack[stack.length - 1].type !== 'LPAREN' &&
            precedence[stack[stack.length - 1].type] > precedence[token.type]
          ) {
            output.push(stack.pop());
          }
          output.push(token);
        } else {
          while (
            stack.length > 0 &&
            stack[stack.length - 1].type !== 'LPAREN' &&
            precedence[stack[stack.length - 1].type] >= precedence[token.type]
          ) {
            output.push(stack.pop());
          }
          stack.push(token);
        }
      }
    }

    while (stack.length > 0) {
      const top = stack.pop();
      if (top.type === 'LPAREN' || top.type === 'RPAREN') {
        throw new Error('Dấu ngoặc "(" không khớp.');
      }
      output.push(top);
    }

    return output;
  }

  /**
   * Xây dựng NFA-ε từ biểu thức chính quy bằng thuật toán Thompson.
   * @param {string} regex
   * @returns {NFA}
   */
  function regexToNFA(regex) {
    const tokens = tokenizeRegex(regex);
    const postfix = toPostfix(tokens);

    let stateCounter = 0;
    const newState = () => `q${stateCounter++}`;
    const transitions = new Map();
    const alphabet = new Set();

    const addEdge = (from, sym, to) => {
      if (!transitions.has(from)) transitions.set(from, new Map());
      const symMap = transitions.get(from);
      if (!symMap.has(sym)) symMap.set(sym, new Set());
      symMap.get(sym).add(to);
      if (sym !== EPSILON) alphabet.add(sym);
    };

    const stack = [];

    for (const token of postfix) {
      if (token.type === 'LITERAL') {
        const start = newState();
        const end = newState();
        addEdge(start, token.value, end);
        stack.push({ start, end });
      } else if (token.type === 'CONCAT') {
        if (stack.length < 2) throw new Error('Biểu thức nối không hợp lệ.');
        const b = stack.pop();
        const a = stack.pop();
        // Nối đầu ra của a sang đầu vào của b bằng ε
        addEdge(a.end, EPSILON, b.start);
        stack.push({ start: a.start, end: b.end });
      } else if (token.type === 'UNION') {
        if (stack.length < 2) throw new Error('Biểu thức hợp "|" không hợp lệ.');
        const b = stack.pop();
        const a = stack.pop();
        const start = newState();
        const end = newState();
        addEdge(start, EPSILON, a.start);
        addEdge(start, EPSILON, b.start);
        addEdge(a.end, EPSILON, end);
        addEdge(b.end, EPSILON, end);
        stack.push({ start, end });
      } else if (token.type === 'STAR') {
        if (stack.length < 1) throw new Error('Toán tử "*" thiếu toán hạng.');
        const a = stack.pop();
        const start = newState();
        const end = newState();
        addEdge(start, EPSILON, a.start);
        addEdge(start, EPSILON, end);
        addEdge(a.end, EPSILON, a.start);
        addEdge(a.end, EPSILON, end);
        stack.push({ start, end });
      } else if (token.type === 'PLUS') {
        if (stack.length < 1) throw new Error('Toán tử "+" thiếu toán hạng.');
        const a = stack.pop();
        const start = newState();
        const end = newState();
        addEdge(start, EPSILON, a.start);
        addEdge(a.end, EPSILON, a.start);
        addEdge(a.end, EPSILON, end);
        stack.push({ start, end });
      } else if (token.type === 'OPT') {
        if (stack.length < 1) throw new Error('Toán tử "?" thiếu toán hạng.');
        const a = stack.pop();
        const start = newState();
        const end = newState();
        addEdge(start, EPSILON, a.start);
        addEdge(start, EPSILON, end);
        addEdge(a.end, EPSILON, end);
        stack.push({ start, end });
      }
    }

    if (stack.length !== 1) {
      throw new Error('Biểu thức chính quy không hợp lệ.');
    }

    const finalFrag = stack[0];
    const states = Array.from({ length: stateCounter }, (_, i) => `q${i}`);

    return new NFA({
      states,
      alphabet,
      transitions,
      startState: finalFrag.start,
      acceptStates: [finalFrag.end]
    });
  }

  // =========================================================================
  // Đọc / Xuất định dạng file văn bản nfa.txt (theo quy ước báo cáo THLT 22)
  // Dòng 1: Tập trạng thái Q (cách nhau bởi khoảng trắng)
  // Dòng 2: Bảng chữ cái Σ (cách nhau bởi khoảng trắng)
  // Dòng 3: Trạng thái bắt đầu q0
  // Dòng 4: Tập trạng thái kết thúc F (cách nhau bởi khoảng trắng)
  // Dòng 5+: Trạng thái nguồn (1 token) hoặc "nhãn đích1 đích2 ..." (e = ε)
  // =========================================================================
  function parseNfaTxt(text) {
    const lines = String(text ?? '')
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.length > 0 && !l.startsWith('//'));

    if (lines.length < 4) {
      throw new Error('File không hợp lệ, vui lòng chọn file khác (cần ít nhất 4 dòng cho Q, Σ, q₀, F).');
    }

    const states = lines[0].split(/\s+/).filter(Boolean);
    const alphabet = lines[1].split(/\s+/).filter(Boolean);
    const startState = lines[2];
    const acceptStates = lines[3].split(/\s+/).filter(Boolean);

    if (states.length === 0 || alphabet.length === 0 || !startState || acceptStates.length === 0) {
      throw new Error('File không hợp lệ, vui lòng chọn file khác (thiếu dữ liệu Q, Σ, q₀ hoặc F).');
    }

    const stateSet = new Set(states);
    if (!stateSet.has(startState)) {
      throw new Error(`File không hợp lệ: trạng thái bắt đầu "${startState}" không thuộc Q.`);
    }
    for (const f of acceptStates) {
      if (!stateSet.has(f)) {
        throw new Error(`File không hợp lệ: trạng thái kết thúc "${f}" không thuộc Q.`);
      }
    }

    const nfa = new NFA({
      states,
      alphabet,
      startState,
      acceptStates,
      transitions: {}
    });

    let currentSource = null;
    for (let i = 4; i < lines.length; i++) {
      const parts = lines[i].split(/\s+/).filter(Boolean);
      if (parts.length === 1) {
        currentSource = parts[0];
        if (!stateSet.has(currentSource)) {
          throw new Error(`File không hợp lệ: trạng thái "${currentSource}" ở dòng ${i + 1} không thuộc Q.`);
        }
      } else if (parts.length >= 2) {
        if (!currentSource) {
          throw new Error(`File không hợp lệ: thiếu trạng thái nguồn trước dòng "${lines[i]}".`);
        }
        const rawSym = parts[0];
        const sym = rawSym === 'e' || rawSym === 'eps' || rawSym === '@' || rawSym === EPSILON
          ? EPSILON
          : rawSym;
        if (sym !== EPSILON && !nfa.alphabet.has(sym)) {
          throw new Error(`File không hợp lệ: nhãn "${sym}" không nằm trong bảng chữ cái Σ.`);
        }
        for (let j = 1; j < parts.length; j++) {
          const target = parts[j];
          if (!stateSet.has(target)) {
            throw new Error(`File không hợp lệ: trạng thái đích "${target}" không thuộc Q.`);
          }
          nfa.addTransition(currentSource, sym, target);
        }
      }
    }

    return nfa;
  }

  function exportNfaTxt(nfa) {
    const plain = nfa.toPlainObject();
    const out = [
      plain.states.join(' '),
      plain.alphabet.join(' '),
      plain.startState,
      plain.acceptStates.join(' ')
    ];
    for (const q of plain.states) {
      const symObj = plain.transitions[q];
      if (!symObj) continue;
      out.push(q);
      for (const [sym, targets] of Object.entries(symObj)) {
        const label = sym === EPSILON ? 'e' : sym;
        out.push(`${label} ${targets.join(' ')}`);
      }
    }
    return out.join('\n');
  }

  // =========================================================================
  // Các ví dụ mẫu (Presets) phục vụ trình diễn
  // =========================================================================
  const PRESETS = [
    {
      id: 'a-star',
      name: 'Cơ bản: Sao Kleene — a*',
      description: 'Minh hoạ cấu trúc Thompson chuẩn cho a* (gồm 4 trạng thái và 2 nhánh ε trên/dưới).',
      mode: 'regex',
      regex: 'a*',
      sampleTests: [
        { input: '', expected: true },
        { input: 'a', expected: true },
        { input: 'aaa', expected: true },
        { input: 'b', expected: false }
      ]
    },
    {
      id: 'ends-abb',
      name: 'Chuỗi kết thúc bằng "abb" — (a+b)*abb',
      description: 'Ví dụ kinh điển trong giáo trình Lý thuyết tính toán (thuật toán Thompson).',
      mode: 'regex',
      regex: '(a+b)*abb',
      sampleTests: [
        { input: 'abb', expected: true },
        { input: 'aabb', expected: true },
        { input: 'bababb', expected: true },
        { input: 'ab', expected: false },
        { input: '', expected: false }
      ]
    },
    {
      id: 'contains-abb',
      name: 'Ví dụ 2: Chứa chuỗi con "abb" — (a+b)*abb(a+b)*',
      description: 'Ví dụ trong vở: nhận mọi chuỗi trên {a, b} có chứa chuỗi con "abb".',
      mode: 'regex',
      regex: '(a+b)*abb(a+b)*',
      sampleTests: [
        { input: 'abb', expected: true },
        { input: 'aabba', expected: true },
        { input: 'babbb', expected: true },
        { input: 'aba', expected: false },
        { input: '', expected: false }
      ]
    },
    {
      id: 'signed-int',
      name: 'Số nguyên có dấu tuỳ chọn — (+|-|ε)(0|1)+',
      description: 'NFA-ε nhận dạng số nhị phân có dấu +, - hoặc không dấu (sử dụng ε-transition ở bước đầu).',
      mode: 'manual',
      nfaConfig: {
        states: ['q0', 'q1', 'q2'],
        alphabet: ['+', '-', '0', '1'],
        startState: 'q0',
        acceptStates: ['q2'],
        transitions: {
          q0: { '+': ['q1'], '-': ['q1'], 'ε': ['q1'] },
          q1: { '0': ['q2'], '1': ['q2'] },
          q2: { '0': ['q2'], '1': ['q2'] }
        }
      },
      sampleTests: [
        { input: '+101', expected: true },
        { input: '-0', expected: true },
        { input: '110', expected: true },
        { input: '+', expected: false },
        { input: '', expected: false }
      ]
    },
    {
      id: 'even-zeros-or-ones',
      name: 'Chuỗi gồm toàn 0 hoặc toàn 1 (có ε-nhánh)',
      description: 'NFA-ε phân nhánh ngay từ q0 bằng hai chuyển dịch ε tới nhánh toàn "0" hoặc toàn "1".',
      mode: 'manual',
      nfaConfig: {
        states: ['q0', 'q1', 'q2'],
        alphabet: ['0', '1'],
        startState: 'q0',
        acceptStates: ['q1', 'q2'],
        transitions: {
          q0: { 'ε': ['q1', 'q2'] },
          q1: { '0': ['q1'] },
          q2: { '1': ['q2'] }
        }
      },
      sampleTests: [
        { input: '', expected: true },
        { input: '000', expected: true },
        { input: '1111', expected: true },
        { input: '01', expected: false }
      ]
    },
    {
      id: 'eps-cycle',
      name: 'Chu trình ε & nhận diện "ab" hoặc "ba"',
      description: 'Minh hoạ việc tính ε-closure không bị lặp vô hạn khi đồ thị có chu trình ε.',
      mode: 'manual',
      nfaConfig: {
        states: ['q0', 'q1', 'q2', 'q3', 'q4', 'q5'],
        alphabet: ['a', 'b'],
        startState: 'q0',
        acceptStates: ['q5'],
        transitions: {
          q0: { 'ε': ['q1', 'q3'] },
          q1: { 'a': ['q2'], 'ε': ['q0'] },
          q2: { 'b': ['q5'] },
          q3: { 'b': ['q4'] },
          q4: { 'a': ['q5'] }
        }
      },
      sampleTests: [
        { input: 'ab', expected: true },
        { input: 'ba', expected: true },
        { input: 'aa', expected: false },
        { input: '', expected: false }
      ]
    },
    {
      id: 'report-fig1',
      name: 'Báo cáo THLT 22 (Hình 1): 0*1*2* có ε',
      description: 'Ví dụ Hình 1 trong tài liệu THLT 22: Q={q0, q1, q2}, Σ={0, 1, 2}, kiểm tra w=012.',
      mode: 'manual',
      nfaConfig: {
        states: ['q0', 'q1', 'q2'],
        alphabet: ['0', '1', '2'],
        startState: 'q0',
        acceptStates: ['q2'],
        transitions: {
          q0: { '0': ['q0'], 'ε': ['q1'] },
          q1: { '1': ['q1'], 'ε': ['q2'] },
          q2: { '2': ['q2'] }
        }
      },
      sampleTests: [
        { input: '012', expected: true },
        { input: '001122', expected: true },
        { input: '', expected: true },
        { input: '210', expected: false },
        { input: '012a', expected: false }
      ]
    },
    {
      id: 'report-fig4',
      name: 'Báo cáo THLT 22 (Hình 4): File nfa.txt mẫu',
      description: 'Ví dụ tệp văn bản đầu vào Hình 4 trong tài liệu THLT 22 (Q={1..8}, Σ={a,b,c}).',
      mode: 'manual',
      nfaConfig: {
        states: ['1', '2', '3', '4', '5', '6', '7', '8'],
        alphabet: ['a', 'b', 'c'],
        startState: '1',
        acceptStates: ['4'],
        transitions: {
          '1': { 'ε': ['2', '5'] },
          '2': { 'a': ['3'] },
          '3': { 'c': ['4'] },
          '5': { 'ε': ['6', '7'] },
          '6': { 'a': ['8'] },
          '7': { 'b': ['8'] },
          '8': { 'ε': ['1'] }
        }
      },
      sampleTests: [
        { input: 'ac', expected: true },
        { input: 'aac', expected: true },
        { input: 'abac', expected: true },
        { input: 'bc', expected: false },
        { input: '', expected: false }
      ]
    },
    {
      id: 'report-fig14',
      name: 'Báo cáo THLT 22 (Hình 14): 11 trạng thái (0..10)',
      description: 'Đồ thị NFA-ε trong Hình 14/15 của báo cáo THLT 22: Q={0..10}, Σ={a,b}, F={5,10}.',
      mode: 'manual',
      nfaConfig: {
        states: ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10'],
        alphabet: ['a', 'b'],
        startState: '0',
        acceptStates: ['5', '10'],
        transitions: {
          '0': { 'ε': ['1', '7'] },
          '1': { 'a': ['1', '5'], 'ε': ['2', '4'] },
          '2': { 'a': ['3'] },
          '3': { 'ε': ['6'] },
          '4': { 'b': ['5'] },
          '5': { 'ε': ['6'] },
          '6': { 'ε': ['1', '7'] },
          '7': { 'a': ['8'] },
          '8': { 'b': ['9'] },
          '9': { 'b': ['10'] }
        }
      },
      sampleTests: [
        { input: 'abb', expected: true },
        { input: 'a', expected: true },
        { input: 'b', expected: true },
        { input: '', expected: false }
      ]
    }
  ];

  return {
    EPSILON,
    NFA,
    regexToNFA,
    tokenizeRegex,
    toPostfix,
    parseNfaTxt,
    exportNfaTxt,
    PRESETS
  };
}));
