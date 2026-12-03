(function () {
  'use strict';

  const { NFA, EPSILON, regexToNFA, parseNfaTxt, exportNfaTxt, PRESETS } = window.NFALib;

  // Trạng thái ứng dụng
  let currentNFA = null;
  let currentSimulation = null;
  let currentStepIndex = 0;
  let playTimer = null;
  let nodePositions = new Map();

  // DOM elements
  const presetSelect = document.getElementById('preset-select');
  const btnLoadPreset = document.getElementById('btn-load-preset');
  const regexInput = document.getElementById('regex-input');
  const btnBuildRegex = document.getElementById('btn-build-regex');

  const manualStatesInput = document.getElementById('manual-states');
  const manualStartInput = document.getElementById('manual-start');
  const manualAcceptInput = document.getElementById('manual-accept');
  const manualTransList = document.getElementById('manual-transitions-list');
  const btnAddTrans = document.getElementById('btn-add-trans');
  const btnBuildManual = document.getElementById('btn-build-manual');

  const txtFileInput = document.getElementById('txt-file-input');
  const txtFileName = document.getElementById('txt-file-name');
  const txtContentInput = document.getElementById('txt-content-input');
  const btnBuildTxt = document.getElementById('btn-build-txt');
  const btnDownloadTxt = document.getElementById('btn-download-txt');

  const builderError = document.getElementById('builder-error');
  const sumStates = document.getElementById('sum-states');
  const sumAlphabet = document.getElementById('sum-alphabet');
  const sumStart = document.getElementById('sum-start');
  const sumAccept = document.getElementById('sum-accept');
  const deltaTableContainer = document.getElementById('delta-table-container');
  const closureTableContainer = document.getElementById('closure-table-container');

  const nfaSvg = document.getElementById('nfa-svg');
  const btnResetLayout = document.getElementById('btn-reset-layout');
  const btnZoomOut = document.getElementById('btn-zoom-out');
  const btnZoomReset = document.getElementById('btn-zoom-reset');
  const btnZoomIn = document.getElementById('btn-zoom-in');
  const btnZoomFit = document.getElementById('btn-zoom-fit');

  const testStringInput = document.getElementById('test-string');
  const btnEmptyString = document.getElementById('btn-empty-string');
  const btnCheckString = document.getElementById('btn-check-string');
  const btnStepReset = document.getElementById('btn-step-reset');
  const btnStepPrev = document.getElementById('btn-step-prev');
  const btnStepNext = document.getElementById('btn-step-next');
  const btnStepPlay = document.getElementById('btn-step-play');
  const stepIndicator = document.getElementById('step-indicator');
  const tapeView = document.getElementById('tape-view');
  const resultBadge = document.getElementById('result-badge');
  const resultDetail = document.getElementById('result-detail');
  const traceTableBody = document.querySelector('#trace-table tbody');

  const batchInput = document.getElementById('batch-input');
  const btnRunBatch = document.getElementById('btn-run-batch');
  const batchResults = document.getElementById('batch-results');

  // =========================================================================
  // Khởi tạo & Tabs
  // =========================================================================
  function init() {
    PRESETS.forEach((p) => {
      const opt = document.createElement('option');
      opt.value = p.id;
      opt.textContent = p.name;
      presetSelect.appendChild(opt);
    });

    setupTabs('.tab-btn', '.tab-content', 'tab');
    setupTabs('.sub-tab-btn', '.subtab-content', 'subtab');
    setupRightNav();

    document.querySelectorAll('.chip[data-insert]').forEach((chip) => {
      chip.addEventListener('click', () => {
        const val = chip.getAttribute('data-insert');
        const start = regexInput.selectionStart ?? regexInput.value.length;
        const end = regexInput.selectionEnd ?? regexInput.value.length;
        regexInput.value =
          regexInput.value.slice(0, start) + val + regexInput.value.slice(end);
        regexInput.focus();
      });
    });

    btnLoadPreset.addEventListener('click', () => loadPreset(presetSelect.value));
    btnBuildRegex.addEventListener('click', buildFromRegex);
    regexInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') buildFromRegex();
    });

    btnAddTrans.addEventListener('click', () => addManualTransRow('', '', ''));
    btnBuildManual.addEventListener('click', buildFromManual);

    txtFileInput.addEventListener('change', (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      txtFileName.textContent = file.name;
      const reader = new FileReader();
      reader.onload = () => {
        txtContentInput.value = String(reader.result || '');
        buildFromTxt();
        e.target.value = '';
      };
      reader.readAsText(file);
    });
    btnBuildTxt.addEventListener('click', buildFromTxt);
    btnDownloadTxt.addEventListener('click', downloadCurrentNfaTxt);

    btnResetLayout.addEventListener('click', () => {
      computeLayout();
      renderGraph();
    });

    btnZoomOut.addEventListener('click', () => {
      fitMode = false;
      graphZoom = Math.max(0.45, +(graphZoom - 0.15).toFixed(2));
      applySvgZoom();
    });
    btnZoomReset.addEventListener('click', () => {
      fitMode = false;
      graphZoom = 1;
      applySvgZoom();
    });
    btnZoomIn.addEventListener('click', () => {
      fitMode = false;
      graphZoom = Math.min(2.2, +(graphZoom + 0.15).toFixed(2));
      applySvgZoom();
    });
    btnZoomFit.addEventListener('click', () => {
      fitMode = true;
      applySvgZoom();
    });

    btnEmptyString.addEventListener('click', () => {
      testStringInput.value = '';
      runSimulation();
    });
    btnCheckString.addEventListener('click', runSimulation);
    testStringInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') runSimulation();
    });

    btnStepReset.addEventListener('click', () => setStep(0));
    btnStepPrev.addEventListener('click', () => setStep(currentStepIndex - 1));
    btnStepNext.addEventListener('click', () => setStep(currentStepIndex + 1));
    btnStepPlay.addEventListener('click', toggleAutoPlay);

    btnRunBatch.addEventListener('click', runBatchTest);

    // Nạp ví dụ đầu tiên khi mở trang
    loadPreset(PRESETS[0].id);
  }

  function setupRightNav() {
    const graphPanel = document.getElementById('right-panel-graph');
    const simPanel = document.getElementById('right-panel-sim');
    const buttons = document.querySelectorAll('.right-nav-btn');

    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        buttons.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const mode = btn.dataset.rightTab;
        if (mode === 'graph') {
          graphPanel.classList.remove('hidden');
          simPanel.classList.add('hidden');
        } else if (mode === 'sim') {
          graphPanel.classList.add('hidden');
          simPanel.classList.remove('hidden');
        } else {
          graphPanel.classList.remove('hidden');
          simPanel.classList.remove('hidden');
        }
      });
    });
  }

  function setupTabs(btnSelector, contentSelector, dataKey) {
    document.querySelectorAll(btnSelector).forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll(btnSelector).forEach((b) => b.classList.remove('active'));
        document.querySelectorAll(contentSelector).forEach((c) => c.classList.remove('active'));
        btn.classList.add('active');
        const targetId = `${dataKey === 'tab' ? 'tab' : 'subtab'}-${btn.dataset[dataKey]}`;
        document.getElementById(targetId).classList.add('active');
      });
    });
  }

  function showError(msg) {
    if (!msg) {
      builderError.classList.add('hidden');
      builderError.textContent = '';
    } else {
      builderError.classList.remove('hidden');
      builderError.textContent = msg;
    }
  }

  // =========================================================================
  // Xây dựng NFA-ε (Preset / Regex / Manual)
  // =========================================================================
  function loadPreset(presetId) {
    const preset = PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    showError(null);

    if (preset.mode === 'regex') {
      activateTab('regex');
      regexInput.value = preset.regex;
      currentNFA = regexToNFA(preset.regex);
      syncManualEditorFromNFA(currentNFA);
    } else {
      activateTab('manual');
      currentNFA = new NFA(preset.nfaConfig);
      syncManualEditorFromNFA(currentNFA);
    }

    if (preset.sampleTests && preset.sampleTests.length > 0) {
      testStringInput.value = preset.sampleTests[0].input;
      batchInput.value = preset.sampleTests.map((t) => t.input).join('\n');
    }

    onNFAChanged();
    runSimulation();
    runBatchTest();
  }

  function activateTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-content').forEach((c) => {
      c.classList.toggle('active', c.id === `tab-${tabName}`);
    });
  }

  function buildFromRegex() {
    try {
      showError(null);
      const expr = regexInput.value.trim();
      currentNFA = regexToNFA(expr);
      syncManualEditorFromNFA(currentNFA);
      onNFAChanged();
      runSimulation();
    } catch (err) {
      showError(err.message);
    }
  }

  function buildFromManual() {
    try {
      showError(null);
      const states = manualStatesInput.value
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const startState = manualStartInput.value.trim();
      const acceptStates = manualAcceptInput.value
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      if (states.length === 0) {
        throw new Error('Tập trạng thái Q không được để trống.');
      }
      if (!startState || !states.includes(startState)) {
        throw new Error('Trạng thái bắt đầu q₀ phải thuộc tập Q.');
      }
      for (const f of acceptStates) {
        if (!states.includes(f)) {
          throw new Error(`Trạng thái kết thúc "${f}" không nằm trong tập Q.`);
        }
      }

      const nfa = new NFA({
        states,
        alphabet: [],
        startState,
        acceptStates,
        transitions: {}
      });

      const rows = manualTransList.querySelectorAll('.trans-row');
      rows.forEach((row) => {
        const from = row.querySelector('.t-from').value.trim();
        const symRaw = row.querySelector('.t-sym').value.trim();
        const to = row.querySelector('.t-to').value.trim();
        if (!from && !symRaw && !to) return;
        if (!from || !to) {
          throw new Error('Mỗi dòng chuyển dịch cần nhập đủ trạng thái nguồn và đích.');
        }
        const sym = symRaw === '' || symRaw === 'eps' || symRaw === '@' ? EPSILON : symRaw;
        nfa.addTransition(from, sym, to);
      });

      currentNFA = nfa;
      onNFAChanged();
      runSimulation();
    } catch (err) {
      showError(err.message);
    }
  }

  function buildFromTxt() {
    try {
      showError(null);
      currentNFA = parseNfaTxt(txtContentInput.value);
      syncManualEditorFromNFA(currentNFA);
      onNFAChanged();
      runSimulation();
    } catch (err) {
      showError(err.message);
    }
  }

  function downloadCurrentNfaTxt() {
    if (!currentNFA) return;
    const content = exportNfaTxt(currentNFA);
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'nfa.txt';
    a.click();
    URL.revokeObjectURL(url);
  }

  function syncManualEditorFromNFA(nfa) {
    if (txtContentInput) {
      txtContentInput.value = exportNfaTxt(nfa);
    }
    const plain = nfa.toPlainObject();
    manualStatesInput.value = plain.states.join(', ');
    manualStartInput.value = plain.startState;
    manualAcceptInput.value = plain.acceptStates.join(', ');
    manualTransList.innerHTML = '';

    for (const [from, symObj] of Object.entries(plain.transitions)) {
      for (const [sym, targets] of Object.entries(symObj)) {
        for (const to of targets) {
          addManualTransRow(from, sym, to);
        }
      }
    }
    if (manualTransList.children.length === 0) {
      addManualTransRow(plain.startState, EPSILON, plain.startState);
    }
  }

  function addManualTransRow(from, sym, to) {
    const row = document.createElement('div');
    row.className = 'trans-row';
    row.innerHTML = `
      <input type="text" class="t-from" placeholder="Từ (q0)" value="${escapeAttr(from)}" />
      <input type="text" class="t-sym" placeholder="Ký tự / ε" value="${escapeAttr(sym)}" />
      <input type="text" class="t-to" placeholder="Đến (q1)" value="${escapeAttr(to)}" />
      <button type="button" class="btn btn-danger" title="Xoá">✕</button>
    `;
    row.querySelector('.btn-danger').addEventListener('click', () => row.remove());
    manualTransList.appendChild(row);
  }

  function onNFAChanged() {
    stopAutoPlay();
    renderSummaryAndTables();
    computeLayout();
    renderGraph();
  }

  // =========================================================================
  // Hiển thị thông số 5-bộ, bảng δ và bảng ε-closure
  // =========================================================================
  function renderSummaryAndTables() {
    const states = Array.from(currentNFA.states);
    const alphabet = Array.from(currentNFA.alphabet);
    const accept = Array.from(currentNFA.acceptStates);

    sumStates.textContent = `{${states.join(', ')}}`;
    sumAlphabet.textContent = alphabet.length ? `{${alphabet.join(', ')}}` : '∅';
    sumStart.textContent = currentNFA.startState;
    sumAccept.textContent = accept.length ? `{${accept.join(', ')}}` : '∅';

    // Bảng δ
    const cols = [...alphabet, EPSILON];
    let deltaHtml = '<table class="data-table"><thead><tr><th>Trạng thái</th>';
    for (const c of cols) {
      deltaHtml += `<th>${escapeHtml(c)}</th>`;
    }
    deltaHtml += '</tr></thead><tbody>';

    for (const q of states) {
      const prefix =
        (q === currentNFA.startState ? '→ ' : '') +
        (currentNFA.acceptStates.has(q) ? `*${q}` : q);
      deltaHtml += `<tr><td><strong>${escapeHtml(prefix)}</strong></td>`;
      for (const c of cols) {
        const targets = Array.from(currentNFA.getTransitions(q, c));
        deltaHtml += `<td>${targets.length ? `{${escapeHtml(targets.join(', '))}}` : '∅'}</td>`;
      }
      deltaHtml += '</tr>';
    }
    deltaHtml += '</tbody></table>';
    deltaTableContainer.innerHTML = deltaHtml;

    // Bảng ε-closure
    const closures = currentNFA.allEpsilonClosures();
    let closureHtml =
      '<table class="data-table"><thead><tr><th>q</th><th>ε-closure({q})</th></tr></thead><tbody>';
    for (const [q, set] of closures.entries()) {
      closureHtml += `<tr><td><strong>${escapeHtml(q)}</strong></td><td>{${escapeHtml(
        Array.from(set).join(', ')
      )}}</td></tr>`;
    }
    closureHtml += '</tbody></table>';
    closureTableContainer.innerHTML = closureHtml;
  }

  // =========================================================================
  // Mô phỏng kiểm tra chuỗi
  // =========================================================================
  function runSimulation() {
    if (!currentNFA) return;
    stopAutoPlay();
    const input = testStringInput.value;
    currentSimulation = currentNFA.simulate(input);
    setStep(currentSimulation.steps.length - 1);
    renderTraceTable();
  }

  function setStep(idx) {
    if (!currentSimulation) return;
    const maxIdx = currentSimulation.steps.length - 1;
    currentStepIndex = Math.max(0, Math.min(idx, maxIdx));

    const step = currentSimulation.steps[currentStepIndex];
    stepIndicator.textContent = `Bước ${currentStepIndex} / ${maxIdx}`;

    btnStepReset.disabled = currentStepIndex === 0;
    btnStepPrev.disabled = currentStepIndex === 0;
    btnStepNext.disabled = currentStepIndex === maxIdx;

    renderTape();
    renderResultStatus();
    highlightTraceRow();
    renderGraph();
  }

  function renderTape() {
    const chars = Array.from(currentSimulation.input);
    if (chars.length === 0) {
      tapeView.innerHTML = `<span class="tape-cell consumed">${EPSILON} (chuỗi rỗng)</span>`;
      return;
    }

    let html = '';
    for (let i = 0; i < chars.length; i++) {
      let cls = 'tape-cell';
      if (i < currentStepIndex - 1) cls += ' consumed';
      else if (i === currentStepIndex - 1) cls += ' current';
      html += `<span class="${cls}">${escapeHtml(chars[i])}</span>`;
    }
    tapeView.innerHTML = html;
  }

  function renderResultStatus() {
    const isFinalStep = currentStepIndex === currentSimulation.steps.length - 1;
    const step = currentSimulation.steps[currentStepIndex];

    if (currentSimulation.unknownSymbols.length > 0) {
      const uniq = Array.from(new Set(currentSimulation.unknownSymbols));
      resultBadge.className = 'result-badge reject';
      resultBadge.textContent = 'TỪ CHỐI (REJECT)';
      resultDetail.textContent = `Chuỗi chứa ký tự không thuộc Σ: ${uniq.join(', ')}`;
      return;
    }

    if (!isFinalStep) {
      resultBadge.className = 'result-badge neutral';
      resultBadge.textContent = 'ĐANG MÔ PHỎNG';
      resultDetail.textContent = step.description;
      return;
    }

    if (currentSimulation.accepted) {
      resultBadge.className = 'result-badge accept';
      resultBadge.textContent = 'CHẤP NHẬN (ACCEPT)';
      resultDetail.textContent =
        `Tập trạng thái cuối S = {${Array.from(currentSimulation.finalStates).join(', ')}} ` +
        `giao với F cho {${Array.from(currentSimulation.acceptingOverlap).join(', ')}} ≠ ∅.`;
    } else {
      resultBadge.className = 'result-badge reject';
      resultBadge.textContent = 'TỪ CHỐI (REJECT)';
      const finalStr = currentSimulation.finalStates.size
        ? `{${Array.from(currentSimulation.finalStates).join(', ')}}`
        : '∅';
      resultDetail.textContent = `Tập trạng thái cuối S = ${finalStr} không chứa trạng thái kết thúc nào thuộc F.`;
    }
  }

  function renderTraceTable() {
    traceTableBody.innerHTML = '';
    currentSimulation.steps.forEach((s, idx) => {
      const tr = document.createElement('tr');
      tr.className = 'clickable';
      tr.dataset.step = String(idx);
      tr.innerHTML = `
        <td>${s.stepIndex}</td>
        <td><code>${s.symbol === null ? 'Khởi tạo' : escapeHtml(s.symbol)}</code></td>
        <td>{${escapeHtml(formatSetLocal(s.beforeMove))}}</td>
        <td>{${escapeHtml(formatSetLocal(s.afterMove))}}</td>
        <td><strong>{${escapeHtml(formatSetLocal(s.activeStates))}}</strong></td>
        <td>${escapeHtml(s.description)}</td>
      `;
      tr.addEventListener('click', () => {
        stopAutoPlay();
        setStep(idx);
      });
      traceTableBody.appendChild(tr);
    });
    highlightTraceRow();
  }

  function highlightTraceRow() {
    traceTableBody.querySelectorAll('tr').forEach((tr) => {
      tr.classList.toggle('active-row', Number(tr.dataset.step) === currentStepIndex);
    });
  }

  function toggleAutoPlay() {
    if (playTimer) {
      stopAutoPlay();
      return;
    }
    if (!currentSimulation) return;
    if (currentStepIndex >= currentSimulation.steps.length - 1) {
      setStep(0);
    }
    btnStepPlay.textContent = '⏸ Tạm dừng';
    playTimer = setInterval(() => {
      if (currentStepIndex >= currentSimulation.steps.length - 1) {
        stopAutoPlay();
      } else {
        setStep(currentStepIndex + 1);
      }
    }, 900);
  }

  function stopAutoPlay() {
    if (playTimer) {
      clearInterval(playTimer);
      playTimer = null;
    }
    btnStepPlay.textContent = '⏯ Tự động';
  }

  // =========================================================================
  // Batch test
  // =========================================================================
  function runBatchTest() {
    if (!currentNFA) return;
    const lines = batchInput.value.split('\n');
    let html =
      '<table class="data-table"><thead><tr><th>#</th><th>Chuỗi w</th><th>Kết quả</th><th>Trạng thái cuối</th></tr></thead><tbody>';

    lines.forEach((line, idx) => {
      const w = line.replace(/\r/g, '');
      const sim = currentNFA.simulate(w);
      const displayW = w === '' ? `${EPSILON} (rỗng)` : w;
      const statusHtml = sim.accepted
        ? '<span style="color:#86efac;font-weight:700">ACCEPT</span>'
        : '<span style="color:#fca5a5;font-weight:700">REJECT</span>';
      const finalStr = sim.finalStates.size ? `{${Array.from(sim.finalStates).join(', ')}}` : '∅';
      html += `<tr><td>${idx + 1}</td><td><code>${escapeHtml(displayW)}</code></td><td>${statusHtml}</td><td>${escapeHtml(finalStr)}</td></tr>`;
    });

    html += '</tbody></table>';
    batchResults.innerHTML = html;
  }

  // =========================================================================
  // Bố trí & Vẽ đồ thị SVG (DAG longest-path + kéo thả mượt không rebuild DOM)
  // =========================================================================
  let graphRefs = null;
  let canvasSize = { width: 920, height: 500 };
  let graphZoom = 1;
  let fitMode = false;

  function applySvgZoom() {
    if (fitMode) {
      nfaSvg.style.width = '100%';
      nfaSvg.style.height = '100%';
      btnZoomReset.textContent = 'Vừa';
    } else {
      nfaSvg.style.width = `${Math.round(canvasSize.width * graphZoom)}px`;
      nfaSvg.style.height = `${Math.round(canvasSize.height * graphZoom)}px`;
      btnZoomReset.textContent = `${Math.round(graphZoom * 100)}%`;
    }
  }

  function computeLayout() {
    const states = Array.from(currentNFA.states);

    // 1. Phân loại cạnh ngược (back-edges) bằng DFS từ startState
    const stateIndex = new Map(states.map((s, i) => [s, i]));
    const color = new Map(); // 0: chưa thăm, 1: đang thăm, 2: xong
    const backEdges = new Set();

    const dfs = (u) => {
      color.set(u, 1);
      const symMap = currentNFA.transitions.get(u);
      if (symMap) {
        const targets = [];
        for (const set of symMap.values()) {
          for (const v of set) targets.push(v);
        }
        // Ưu tiên thứ tự ổn định
        targets.sort((a, b) => (stateIndex.get(a) ?? 0) - (stateIndex.get(b) ?? 0));
        for (const v of targets) {
          const c = color.get(v) || 0;
          if (c === 1) {
            backEdges.add(`${u}__${v}`);
          } else if (c === 0) {
            dfs(v);
          }
        }
      }
      color.set(u, 2);
    };

    if (currentNFA.startState) dfs(currentNFA.startState);
    for (const q of states) {
      if (!color.has(q)) dfs(q);
    }

    // 2. Xây DAG (bỏ back-edges) và tính tầng theo đường đi dài nhất
    const dagAdj = new Map(states.map((q) => [q, new Set()]));
    const inDeg = new Map(states.map((q) => [q, 0]));

    for (const [u, symMap] of currentNFA.transitions.entries()) {
      for (const targets of symMap.values()) {
        for (const v of targets) {
          if (u === v || backEdges.has(`${u}__${v}`)) continue;
          if (!dagAdj.get(u).has(v)) {
            dagAdj.get(u).add(v);
            inDeg.set(v, (inDeg.get(v) || 0) + 1);
          }
        }
      }
    }

    const layers = new Map(states.map((q) => [q, 0]));
    const topoQueue = [];
    for (const q of states) {
      if ((inDeg.get(q) || 0) === 0) topoQueue.push(q);
    }

    while (topoQueue.length > 0) {
      const u = topoQueue.shift();
      const du = layers.get(u) || 0;
      for (const v of dagAdj.get(u)) {
        if (du + 1 > (layers.get(v) || 0)) {
          layers.set(v, du + 1);
        }
        inDeg.set(v, inDeg.get(v) - 1);
        if (inDeg.get(v) === 0) {
          topoQueue.push(v);
        }
      }
    }

    const byLayer = new Map();
    for (const [q, d] of layers.entries()) {
      if (!byLayer.has(d)) byLayer.set(d, []);
      byLayer.get(d).push(q);
    }

    // Xây danh sách cha trong DAG để sắp xếp nhánh song song không bị cắt nhau
    const dagParents = new Map(states.map((q) => [q, []]));
    for (const [u, nextSet] of dagAdj.entries()) {
      for (const v of nextSet) {
        dagParents.get(v).push(u);
      }
    }

    let maxPerLayer = 1;
    for (const list of byLayer.values()) {
      maxPerLayer = Math.max(maxPerLayer, list.length);
    }

    const totalLayers = Math.max(1, byLayer.size);
    const colSpacing = 128;
    const rowSpacing = 120;
    const xPad = 95;
    const yPad = 145;

    const width = Math.max(920, xPad * 2 + Math.max(0, totalLayers - 1) * colSpacing);
    const height = Math.max(600, yPad * 2 + Math.max(0, maxPerLayer - 1) * rowSpacing);
    canvasSize = { width, height };

    const usableW = width - xPad * 2;
    nodePositions = new Map();
    const sortedDepths = Array.from(byLayer.keys()).sort((a, b) => a - b);

    sortedDepths.forEach((d, colIdx) => {
      const list = byLayer.get(d);
      if (colIdx > 0) {
        list.sort((a, b) => {
          const avgY = (node) => {
            const ps = dagParents.get(node).filter((p) => nodePositions.has(p));
            if (ps.length === 0) return height / 2;
            return ps.reduce((sum, p) => sum + nodePositions.get(p).y, 0) / ps.length;
          };
          return avgY(a) - avgY(b);
        });
      }
      const x =
        totalLayers === 1 ? width / 2 : xPad + (colIdx / (totalLayers - 1)) * usableW;
      const yStep = height / (list.length + 1);
      list.forEach((q, rowIdx) => {
        nodePositions.set(q, { x, y: yStep * (rowIdx + 1) });
      });
    });
  }

  function pointToSegmentDist(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return { dist: Math.hypot(px - x1, py - y1), t: 0 };
    const t = ((px - x1) * dx + (py - y1) * dy) / lenSq;
    const clamped = Math.max(0, Math.min(1, t));
    const projX = x1 + clamped * dx;
    const projY = y1 + clamped * dy;
    return { dist: Math.hypot(px - projX, py - projY), t };
  }

  function computeEdgeGeometry(edge, edgeGroups) {
    const R = 24;
    const p1 = nodePositions.get(edge.from);
    const p2 = nodePositions.get(edge.to);
    if (!p1 || !p2) return null;

    if (edge.from === edge.to) {
      const lx = p1.x;
      const ly = p1.y - R;
      return {
        pathD: `M ${lx - 10} ${ly + 2} C ${lx - 26} ${ly - 42}, ${lx + 26} ${ly - 42}, ${lx + 10} ${ly - 1}`,
        labelX: lx,
        labelY: ly - 35
      };
    }

    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy) || 1;
    const nx = -dy / dist;
    const ny = dx / dist;

    const hasReverse = edgeGroups.has(`${edge.to}__${edge.from}`);
    let hasIntermediate = false;
    const minX = Math.min(p1.x, p2.x);
    const maxX = Math.max(p1.x, p2.x);
    const midY = (p1.y + p2.y) / 2;
    const reachY = Math.min(140, 50 + Math.abs(dx) * 0.25);

    let spanMinY = Math.min(p1.y, p2.y);
    let spanMaxY = Math.max(p1.y, p2.y);

    for (const [q, pos] of nodePositions.entries()) {
      if (q === edge.from || q === edge.to) continue;
      if (pos.x >= minX - R && pos.x <= maxX + R) {
        if (dx < -10 && pos.y >= midY - reachY && pos.y <= midY + 25) {
          spanMinY = Math.min(spanMinY, pos.y);
        } else if (dx >= -10 && pos.y <= midY + reachY && pos.y >= midY - 25) {
          spanMaxY = Math.max(spanMaxY, pos.y);
        }
      }
      const seg = pointToSegmentDist(pos.x, pos.y, p1.x, p1.y, p2.x, p2.y);
      if (seg.t > 0.05 && seg.t < 0.95 && seg.dist < R + 12) {
        hasIntermediate = true;
      }
    }

    const clearance = Math.abs(dx) > 420 ? 95 : 58;
    let curveOffset = 0;
    if (dx < -10) {
      // Cạnh quay ngược (back-edge): vòng ngoài cao hơn vòng trong
      const neededApex = Math.max(36 + Math.abs(dx) * 0.06, midY - (spanMinY - clearance));
      curveOffset = Math.min(canvasSize.height * 0.95, 2 * neededApex);
    } else if (hasIntermediate) {
      // Cạnh đi tắt qua đỉnh trung gian: vòng ngoài thấp hơn vòng trong
      const neededApex = Math.max(40 + Math.abs(dx) * 0.06, spanMaxY + clearance - midY);
      curveOffset = Math.min(canvasSize.height * 0.95, 2 * neededApex);
    } else if (hasReverse) {
      curveOffset = 28;
    }

    const mx = (p1.x + p2.x) / 2 + nx * curveOffset;
    const my = (p1.y + p2.y) / 2 + ny * curveOffset;

    const d1 = Math.hypot(mx - p1.x, my - p1.y) || 1;
    const d2 = Math.hypot(p2.x - mx, p2.y - my) || 1;
    const sx = p1.x + ((mx - p1.x) / d1) * R;
    const sy = p1.y + ((my - p1.y) / d1) * R;
    const ex = p2.x - ((p2.x - mx) / d2) * (R + 3);
    const ey = p2.y - ((p2.y - my) / d2) * (R + 3);

    const labelSide = curveOffset !== 0 ? (ny >= 0 ? 12 : -12) : -10;
    const labelX = (sx + 2 * mx + ex) / 4 + nx * (curveOffset !== 0 ? 11 : 0);
    const labelY = (sy + 2 * my + ey) / 4 + (curveOffset !== 0 ? ny * 11 : labelSide);

    return {
      pathD: `M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`,
      labelX,
      labelY
    };
  }

  function renderGraph() {
    const { width, height } = canvasSize;
    const R = 24;

    const activeStates = currentSimulation
      ? currentSimulation.steps[currentStepIndex].activeStates
      : new Set();
    const usedEdges = currentSimulation
      ? currentSimulation.steps[currentStepIndex].usedEdges
      : [];

    const isEdgeUsed = (from, to, labels) =>
      usedEdges.some((e) => e.from === from && e.to === to && labels.includes(e.symbol));

    // Gom nhóm cạnh theo (from, to)
    const edgeGroups = new Map();
    for (const [from, symMap] of currentNFA.transitions.entries()) {
      for (const [sym, targets] of symMap.entries()) {
        for (const to of targets) {
          const key = `${from}__${to}`;
          if (!edgeGroups.has(key)) {
            edgeGroups.set(key, { from, to, symbols: [] });
          }
          edgeGroups.get(key).symbols.push(sym);
        }
      }
    }

    let svg = `
      <defs>
        <marker id="arrow-normal" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
        </marker>
        <marker id="arrow-eps" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
        </marker>
        <marker id="arrow-used" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" />
        </marker>
      </defs>
    `;

    // Mũi tên Start
    const startPos = nodePositions.get(currentNFA.startState);
    if (startPos) {
      svg += `
        <line id="start-arrow-line" x1="${startPos.x - 54}" y1="${startPos.y}" x2="${startPos.x - R - 3}" y2="${startPos.y}"
              stroke="#38bdf8" stroke-width="2" marker-end="url(#arrow-eps)" />
        <text id="start-arrow-text" x="${startPos.x - 58}" y="${startPos.y - 8}" fill="#38bdf8" font-size="11" font-weight="600">Start</text>
      `;
    }

    // Các cạnh
    const edgeList = Array.from(edgeGroups.values());
    edgeList.forEach((edge, idx) => {
      const geom = computeEdgeGeometry(edge, edgeGroups);
      if (!geom) return;

      const labelText = edge.symbols.join(', ');
      const hasOnlyEps = edge.symbols.every((s) => s === EPSILON);
      const used = isEdgeUsed(edge.from, edge.to, edge.symbols);

      const strokeColor = used ? '#f59e0b' : hasOnlyEps ? '#38bdf8' : '#64748b';
      const marker = used ? 'url(#arrow-used)' : hasOnlyEps ? 'url(#arrow-eps)' : 'url(#arrow-normal)';
      const dash = hasOnlyEps ? 'stroke-dasharray="5,4"' : '';
      const strokeW = used ? 2.6 : 1.7;

      svg += `
        <path data-edge-idx="${idx}" d="${geom.pathD}" fill="none" stroke="${strokeColor}" stroke-width="${strokeW}" ${dash} marker-end="${marker}" />
        <text data-edge-label-idx="${idx}" x="${geom.labelX}" y="${geom.labelY}" text-anchor="middle" dominant-baseline="middle"
              fill="${used ? '#fde68a' : '#e2e8f0'}" font-size="12" font-weight="600"
              style="paint-order: stroke; stroke: #0b1222; stroke-width: 4px; stroke-linejoin: round;">${escapeHtml(labelText)}</text>
      `;
    });

    // Các đỉnh (trạng thái)
    for (const q of currentNFA.states) {
      const pos = nodePositions.get(q);
      if (!pos) continue;

      const isActive = activeStates.has(q);
      const isAccept = currentNFA.acceptStates.has(q);

      const fill = isActive ? 'rgba(245, 158, 11, 0.28)' : '#0f172a';
      const stroke = isActive ? '#f59e0b' : isAccept ? '#22c55e' : '#94a3b8';

      svg += `<g class="node-group" data-state="${escapeAttr(q)}" transform="translate(${pos.x}, ${pos.y})">`;
      svg += `<circle cx="0" cy="0" r="${R}" fill="${fill}" stroke="${stroke}" stroke-width="${isActive ? 3 : 2}" />`;
      if (isAccept) {
        svg += `<circle cx="0" cy="0" r="${R - 5}" fill="none" stroke="${stroke}" stroke-width="1.6" />`;
      }
      svg += `<text x="0" y="4" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="700">${escapeHtml(q)}</text>`;
      svg += `</g>`;
    }

    nfaSvg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    nfaSvg.innerHTML = svg;
    applySvgZoom();

    // Lưu tham chiếu DOM để kéo thả mượt không cần rebuild HTML
    graphRefs = {
      edgeGroups,
      edgeList,
      startLine: nfaSvg.getElementById('start-arrow-line'),
      startText: nfaSvg.getElementById('start-arrow-text'),
      edgePaths: Array.from(nfaSvg.querySelectorAll('path[data-edge-idx]')),
      edgeLabels: Array.from(nfaSvg.querySelectorAll('text[data-edge-label-idx]')),
      nodeMap: new Map(
        Array.from(nfaSvg.querySelectorAll('.node-group')).map((g) => [
          g.getAttribute('data-state'),
          g
        ])
      )
    };

    attachNodeDragHandlers();
  }

  function updateGraphPositionsOnly() {
    if (!graphRefs) return;
    const R = 24;

    const startPos = nodePositions.get(currentNFA.startState);
    if (startPos && graphRefs.startLine && graphRefs.startText) {
      graphRefs.startLine.setAttribute('x1', startPos.x - 54);
      graphRefs.startLine.setAttribute('y1', startPos.y);
      graphRefs.startLine.setAttribute('x2', startPos.x - R - 3);
      graphRefs.startLine.setAttribute('y2', startPos.y);
      graphRefs.startText.setAttribute('x', startPos.x - 58);
      graphRefs.startText.setAttribute('y', startPos.y - 8);
    }

    for (const [q, g] of graphRefs.nodeMap.entries()) {
      const pos = nodePositions.get(q);
      if (pos) {
        g.setAttribute('transform', `translate(${pos.x}, ${pos.y})`);
      }
    }

    graphRefs.edgeList.forEach((edge, idx) => {
      const geom = computeEdgeGeometry(edge, graphRefs.edgeGroups);
      if (!geom) return;
      const pathEl = graphRefs.edgePaths[idx];
      const labelEl = graphRefs.edgeLabels[idx];
      if (pathEl) pathEl.setAttribute('d', geom.pathD);
      if (labelEl) {
        labelEl.setAttribute('x', geom.labelX);
        labelEl.setAttribute('y', geom.labelY);
      }
    });
  }

  function attachNodeDragHandlers() {
    let draggingState = null;
    let dragOffset = { x: 0, y: 0 };
    let rafPending = false;

    const getSvgPoint = (evt) => {
      const ctm = nfaSvg.getScreenCTM();
      if (ctm) {
        const pt = nfaSvg.createSVGPoint();
        pt.x = evt.clientX;
        pt.y = evt.clientY;
        const transformed = pt.matrixTransform(ctm.inverse());
        return { x: transformed.x, y: transformed.y };
      }
      const rect = nfaSvg.getBoundingClientRect();
      return {
        x: ((evt.clientX - rect.left) / rect.width) * 860,
        y: ((evt.clientY - rect.top) / rect.height) * 360
      };
    };

    nfaSvg.querySelectorAll('.node-group').forEach((g) => {
      g.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        draggingState = g.getAttribute('data-state');
        const pt = getSvgPoint(e);
        const cur = nodePositions.get(draggingState) || pt;
        dragOffset = { x: cur.x - pt.x, y: cur.y - pt.y };
        nfaSvg.setPointerCapture(e.pointerId);
      });
    });

    nfaSvg.onpointermove = (e) => {
      if (!draggingState) return;
      const pt = getSvgPoint(e);
      nodePositions.set(draggingState, {
        x: Math.max(35, Math.min(canvasSize.width - 35, pt.x + dragOffset.x)),
        y: Math.max(35, Math.min(canvasSize.height - 35, pt.y + dragOffset.y))
      });
      if (!rafPending) {
        rafPending = true;
        requestAnimationFrame(() => {
          rafPending = false;
          updateGraphPositionsOnly();
        });
      }
    };

    const endDrag = (e) => {
      if (draggingState && nfaSvg.hasPointerCapture(e.pointerId)) {
        nfaSvg.releasePointerCapture(e.pointerId);
      }
      draggingState = null;
    };

    nfaSvg.onpointerup = endDrag;
    nfaSvg.onpointercancel = endDrag;
  }

  // =========================================================================
  // Helpers
  // =========================================================================
  function formatSetLocal(set) {
    if (!set || set.size === 0) return '∅';
    return Array.from(set).join(', ');
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, '&#39;');
  }

  init();
})();
