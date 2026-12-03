const test = require('node:test');
const assert = require('node:assert/strict');
const { NFA, EPSILON, regexToNFA, parseNfaTxt, exportNfaTxt, PRESETS } = require('./nfa.js');

test('NFA.epsilonClosure xử lý đúng chuỗi ε và chu trình ε', () => {
  const nfa = new NFA({
    states: ['q0', 'q1', 'q2', 'q3'],
    alphabet: ['a'],
    startState: 'q0',
    acceptStates: ['q3'],
    transitions: {
      q0: { [EPSILON]: ['q1'] },
      q1: { [EPSILON]: ['q0', 'q2'] },
      q2: { a: ['q3'] }
    }
  });

  const c0 = nfa.epsilonClosure(['q0']);
  assert.deepEqual(Array.from(c0).sort(), ['q0', 'q1', 'q2']);
  assert.equal(nfa.accepts('a'), true);
  assert.equal(nfa.accepts(''), false);
  assert.equal(nfa.accepts('aa'), false);
});

test('NFA.simulate trả về đầy đủ các bước và kết luận đúng', () => {
  const nfa = new NFA({
    states: ['q0', 'q1', 'q2'],
    alphabet: ['0', '1'],
    startState: 'q0',
    acceptStates: ['q2'],
    transitions: {
      q0: { '0': ['q0'], [EPSILON]: ['q1'] },
      q1: { '1': ['q1', 'q2'] }
    }
  });

  const res1 = nfa.simulate('0011');
  assert.equal(res1.accepted, true);
  assert.equal(res1.steps.length, 5);
  assert.deepEqual(Array.from(res1.steps[0].activeStates).sort(), ['q0', 'q1']);
  assert.deepEqual(Array.from(res1.finalStates).sort(), ['q1', 'q2']);

  const res2 = nfa.simulate('10');
  assert.equal(res2.accepted, false);
});

test('regexToNFA: Thompson construction cho (a|b)*abb', () => {
  const nfa = regexToNFA('(a|b)*abb');
  assert.equal(nfa.accepts('abb'), true);
  assert.equal(nfa.accepts('aabb'), true);
  assert.equal(nfa.accepts('babb'), true);
  assert.equal(nfa.accepts('abababb'), true);
  assert.equal(nfa.accepts('ab'), false);
  assert.equal(nfa.accepts('abba'), false);
  assert.equal(nfa.accepts(''), false);
});

test('regexToNFA: hỗ trợ + (hợp), ?, ε và ngoặc lồng nhau', () => {
  const nfaUnion = regexToNFA('(a+b)*abb(a+b)*');
  assert.equal(nfaUnion.accepts('abb'), true);
  assert.equal(nfaUnion.accepts('aabba'), true);
  assert.equal(nfaUnion.accepts('aba'), false);
  assert.equal(nfaUnion.accepts(''), false);

  const nfaNested = regexToNFA('(a*+b*)*');
  assert.equal(nfaNested.accepts(''), true);
  assert.equal(nfaNested.accepts('aaabbb'), true);
  assert.equal(nfaNested.accepts('abab'), true);

  const nfaOpt = regexToNFA('ab?');
  assert.equal(nfaOpt.accepts('a'), true);
  assert.equal(nfaOpt.accepts('ab'), true);
  assert.equal(nfaOpt.accepts('abb'), false);

  const nfaEps = regexToNFA('ε|ab');
  assert.equal(nfaEps.accepts(''), true);
  assert.equal(nfaEps.accepts('ab'), true);
  assert.equal(nfaEps.accepts('a'), false);
});

test('Tất cả PRESETS vượt qua các sampleTests', () => {
  for (const preset of PRESETS) {
    const nfa =
      preset.mode === 'regex' ? regexToNFA(preset.regex) : new NFA(preset.nfaConfig);
    for (const tc of preset.sampleTests) {
      assert.equal(
        nfa.accepts(tc.input),
        tc.expected,
        `Preset ${preset.id} thất bại ở input "${tc.input}"`
      );
    }
  }
});

test('parseNfaTxt & exportNfaTxt đúng quy ước nfa.txt trong báo cáo THLT 22', () => {
  const sampleTxt = `1 2 3 4 5 6 7 8
a b c
1
4
1
e 2 5
2
a 3
3
c 4
5
e 6 7
6
a 8
7
b 8
8
e 1`;

  const nfa = parseNfaTxt(sampleTxt);
  assert.equal(nfa.accepts('ac'), true);
  assert.equal(nfa.accepts('aac'), true);
  assert.equal(nfa.accepts('bc'), false);

  const exported = exportNfaTxt(nfa);
  const reparsed = parseNfaTxt(exported);
  assert.equal(reparsed.accepts('abac'), true);

  assert.throws(() => parseNfaTxt('1 2\na b'), /File không hợp lệ/);
});
