const state = {
  view: "nav",
  navStage: "junior",
  activeGradeId: "j1a",
  activeSeniorGradeId: "s1a",
  wordViewMode: "cards",
  wordFilter: "all",
  curriculumFindQuery: "",
  cardsSub: "review",
  curriculum: null,
  activeUnitId: "u1",
  activeSeniorUnitId: "s1",
  unitSubTab: "words",
  doneUnits: new Set(),
  quizResults: {},
  enData: null,
  enActiveSourceIdx: 0,
  recentEn: [],
  zhData: null,
  zhActiveSourceIdx: 0,
  cards: [],
  dueCards: [],
  dueCount: 0,
  masteredCount: 0,
  totalCount: 0,
  tags: [],
  reviewTag: "",
  reviewFlipped: false,
  bulkMode: false,
  selectedIds: new Set(),
  parsedBatch: [],
  dictRefOld: "",
  dictRefExample: "",
  suggestTimer: null,
  suggestIdx: -1,
  currentAudio: null,
  health: null,
  seedingRetryTimer: null,
};

const $ = (id) => document.getElementById(id);

const SAFE_DICT_TAGS = new Set(["P", "DIV", "BR", "B", "STRONG", "I", "EM", "U", "SUP", "SUB", "SPAN", "A"]);

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function sanitizeDictHtml(rawHtml) {
  if (!rawHtml) return "";
  try {
    const doc = new DOMParser().parseFromString(`<div>${rawHtml}</div>`, "text/html");
    const root = doc.body.firstElementChild;
    if (!root) return escapeHtml(rawHtml);

    const walk = (node) => {
      for (const child of Array.from(node.childNodes)) {
        if (child.nodeType === Node.TEXT_NODE) continue;
        if (child.nodeType !== Node.ELEMENT_NODE) {
          child.remove();
          continue;
        }
        const tag = child.tagName.toUpperCase();
        if (!SAFE_DICT_TAGS.has(tag)) {
          const frag = doc.createDocumentFragment();
          while (child.firstChild) frag.appendChild(child.firstChild);
          child.replaceWith(frag);
          walk(node);
          return;
        }
        for (const attr of Array.from(child.attributes)) {
          if (attr.name !== "class") {
            child.removeAttribute(attr.name);
          }
        }
        walk(child);
      }
    };
    walk(root);
    return root.innerHTML;
  } catch {
    return escapeHtml(rawHtml);
  }
}

function stripHtmlTags(htmlStr) {
  return String(htmlStr || "")
    .replace(/<br\s*\/?>/gi, "；")
    .replace(/<\/(p|div|li)>/gi, "；")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .replace(/^；+|；+$/g, "")
    .replace(/；\s*；+/g, "；")
    .trim();
}

let toastTimer = null;
function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  if (res.status === 401) {
    const data = await res.json().catch(() => ({}));
    if (data.authRequired) {
      $("authOverlay").classList.remove("hidden");
      throw new Error("AUTH_REQUIRED");
    }
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `请求失败 (${res.status})`);
  }
  return data;
}

/* ==================== Theme, Font Size & Local Progress ==================== */
const FONT_MODES = [
  { size: "16px", label: "A", title: "当前：标准字号（点击切为舒适字号）" },
  { size: "18px", label: "A+", title: "当前：舒适字号（点击切为大字护眼）" },
  { size: "20px", label: "A++", title: "当前：大字护眼（点击恢复标准）" },
];

function applyFontMode(idx) {
  const mode = FONT_MODES[idx % FONT_MODES.length];
  document.documentElement.style.setProperty("--dict-font-size", mode.size);
  const btn = $("fontSizeBtn");
  if (btn) {
    btn.textContent = mode.label;
    btn.title = mode.title;
  }
  localStorage.setItem("mydict_junior_font", String(idx % FONT_MODES.length));
}

function initPreferences() {
  const savedTheme = localStorage.getItem("mydict_junior_theme");
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  document.documentElement.setAttribute("data-theme", savedTheme || (prefersDark ? "dark" : "light"));

  const fontIdx = Number(localStorage.getItem("mydict_junior_font") || "0");
  applyFontMode(Number.isFinite(fontIdx) ? fontIdx : 0);

  try {
    const doneRaw = JSON.parse(localStorage.getItem("mydict_junior_done_units") || "[]");
    if (Array.isArray(doneRaw)) state.doneUnits = new Set(doneRaw);
    const recRaw = JSON.parse(localStorage.getItem("mydict_junior_recent_en") || "[]");
    if (Array.isArray(recRaw)) state.recentEn = recRaw.slice(0, 8);
  } catch {
    // ignore storage errors
  }
}

function toggleTheme() {
  const curr = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
  const next = curr === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("mydict_junior_theme", next);
}

function saveDoneUnits() {
  try {
    localStorage.setItem("mydict_junior_done_units", JSON.stringify(Array.from(state.doneUnits)));
  } catch {
    // ignore
  }
}

function pushRecentEn(term) {
  const clean = String(term || "").trim();
  if (!clean) return;
  state.recentEn = [clean, ...state.recentEn.filter((x) => x.toLowerCase() !== clean.toLowerCase())].slice(0, 8);
  try {
    localStorage.setItem("mydict_junior_recent_en", JSON.stringify(state.recentEn));
  } catch {
    // ignore
  }
  renderRecentEn();
}

function renderRecentEn() {
  const wrap = $("enRecentWrap");
  const box = $("enRecentChips");
  if (!state.recentEn.length) {
    wrap.classList.add("hidden");
    return;
  }
  wrap.classList.remove("hidden");
  box.innerHTML = state.recentEn
    .map((w) => `<button type="button" class="chip" data-recent-en="${escapeHtml(w)}">${escapeHtml(w)}</button>`)
    .join("");
}

/* ==================== Three-Tier Zero-Cost TTS ==================== */
function speakViaWebSpeech(text, lang, speed = "normal") {
  if (!("speechSynthesis" in window)) {
    showToast("当前浏览器不支持语音合成");
    return;
  }
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = lang;
  utter.rate = speed === "slow" ? 0.72 : 0.95;
  window.speechSynthesis.speak(utter);
}

function speakText(text, accent = "us", speed = "normal") {
  const clean = String(text || "").trim();
  if (!clean) return;

  state.ttsSeq = (state.ttsSeq || 0) + 1;
  const seq = state.ttsSeq;

  if (state.currentAudio) {
    state.currentAudio.pause();
    state.currentAudio = null;
  }

  const fallbackLang = accent === "zh" ? "zh-CN" : accent === "uk" ? "en-GB" : "en-US";
  const playUrl = (url, onFail) => {
    const audio = new Audio(url);
    state.currentAudio = audio;
    let handled = false;
    const fail = () => {
      if (handled || state.ttsSeq !== seq) return;
      handled = true;
      onFail();
    };
    audio.addEventListener("error", fail, { once: true });
    audio.play().catch(fail);
  };

  const localTtsUrl = `/api/tts?text=${encodeURIComponent(clean)}&accent=${encodeURIComponent(accent)}&speed=${encodeURIComponent(speed)}`;
  playUrl(localTtsUrl, () => {
    if (accent === "zh" || speed === "slow") {
      speakViaWebSpeech(clean, fallbackLang, speed);
      return;
    }
    const voiceType = accent === "uk" ? 1 : 2;
    const youdaoUrl = `https://dict.youdao.com/dictvoice?audio=${encodeURIComponent(clean)}&type=${voiceType}`;
    playUrl(youdaoUrl, () => speakViaWebSpeech(clean, fallbackLang, speed));
  });
}

/* ==================== Navigation & Deep Link ==================== */
function syncUrl(view, query = "") {
  try {
    const url = new URL(window.location.href);
    url.search = "";
    url.hash = "";
    if (view !== "nav") url.searchParams.set("view", view);
    if (query) url.searchParams.set("q", query);
    window.history.replaceState(null, "", url.pathname + url.search);
  } catch {
    // ignore
  }
}

function switchView(view, updateUrlState = true) {
  state.view = view;
  for (const v of ["nav", "en", "zh", "cards"]) {
    $(`view-${v}`).classList.toggle("hidden", v !== view);
    $(`view-${v}`).classList.toggle("active", v === view);
  }
  $("tabBtnNav").classList.toggle("active", view === "nav");
  $("tabBtnEn").classList.toggle("active", view === "en");
  $("tabBtnZh").classList.toggle("active", view === "zh");
  $("tabBtnCards").classList.toggle("active", view === "cards");

  if (updateUrlState) {
    const q = view === "en" ? $("enSearchInput").value.trim() : view === "zh" ? $("zhSearchInput").value.trim() : "";
    syncUrl(view, q);
  }

  if (view === "nav" && !state.curriculum) {
    loadCurriculum();
  } else if (view === "cards") {
    refreshCards();
  } else if (view === "zh" && !state.zhData) {
    checkHealth();
  }
}

/* ==================== Staged English Review Navigator ==================== */
function getStageUnits(stage = state.navStage) {
  const data = state.curriculum;
  if (!data) return [];
  return stage === "senior" ? data.senior?.units || [] : data.units || [];
}

function getStageGrades(stage = state.navStage) {
  const data = state.curriculum;
  if (!data) return [];
  return stage === "senior" ? data.senior?.grades || [] : data.grades || [];
}

function getStageGradeId(stage = state.navStage) {
  return stage === "senior" ? state.activeSeniorGradeId : state.activeGradeId;
}

function setStageGradeId(stage, gradeId) {
  if (stage === "senior") state.activeSeniorGradeId = gradeId;
  else state.activeGradeId = gradeId;
}

function getStageUnitId(stage = state.navStage) {
  return stage === "senior" ? state.activeSeniorUnitId : state.activeUnitId;
}

function setStageUnitId(stage, unitId) {
  if (stage === "senior") state.activeSeniorUnitId = unitId;
  else state.activeUnitId = unitId;
}

function getCurrentStageUnit(stage = state.navStage) {
  const units = getStageUnits(stage);
  const id = getStageUnitId(stage);
  return units.find((u) => u.id === id) || units[0] || null;
}

function findUnitAcrossStages(unitId, preferredStage = "") {
  const order = preferredStage === "senior" ? ["senior", "junior"] : ["junior", "senior"];
  for (const st of order) {
    const unit = getStageUnits(st).find((u) => u.id === unitId);
    if (unit) return { stage: st, unit };
  }
  return null;
}

async function loadCurriculum() {
  try {
    const data = await apiFetch("/api/curriculum");
    state.curriculum = data;
    if (data.eraTitle) $("navEraTitle").textContent = data.eraTitle;
    if (data.eraDesc) $("navEraDesc").textContent = data.eraDesc;
    const activeUnit = data.units?.find((u) => u.id === state.activeUnitId) || data.units?.[0];
    if (activeUnit) {
      state.activeUnitId = activeUnit.id;
      if (state.activeGradeId !== "all" && activeUnit.gradeId) {
        state.activeGradeId = activeUnit.gradeId;
      }
    }
    const seniorUnits = data.senior?.units || [];
    const activeSenior = seniorUnits.find((u) => u.id === state.activeSeniorUnitId) || seniorUnits[0];
    if (activeSenior) {
      state.activeSeniorUnitId = activeSenior.id;
      if (state.activeSeniorGradeId !== "all" && activeSenior.gradeId) {
        state.activeSeniorGradeId = activeSenior.gradeId;
      }
    }
    renderCurriculum();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") {
      $("unitStage").innerHTML = `<div class="notice-banner">${escapeHtml(err.message)}</div>`;
    }
  }
}

function renderPhoneticsStage(data) {
  const ph = data.phonetics || { rules: [], groups: [] };
  const rulesHtml = (ph.rules || [])
    .map(
      (r) => `
      <article class="grammar-card">
        <h3>${escapeHtml(r.title)}</h3>
        <p class="grammar-rule">${escapeHtml(r.rule)}</p>
        <div class="grammar-patterns"><div>示例：${escapeHtml(r.examples)}</div></div>
      </article>
    `
    )
    .join("");

  const groupsHtml = (ph.groups || [])
    .map(
      (g) => `
      <div class="phonetics-group">
        <div class="phonetics-group-head">
          <h3>${escapeHtml(g.name)}</h3>
          <span class="muted">${escapeHtml(g.desc || "")}</span>
        </div>
        <div class="phonetics-grid">
          ${(g.items || [])
            .map(
              (item) => `
              <article class="ipa-card">
                <div class="ipa-top">
                  <span class="ipa-symbol">${escapeHtml(item.ipa)}</span>
                  <span class="ipa-patterns">${escapeHtml(item.patterns)}</span>
                </div>
                <p class="ipa-hint">${escapeHtml(item.hint)}</p>
                <div class="ipa-words">
                  ${(item.words || [])
                    .map(
                      (word) => `
                      <span class="ipa-word-pill">
                        <button type="button" class="ipa-word-link" data-lookup-word="${escapeHtml(word)}" title="查看词典">${escapeHtml(word)}</button>
                        <button type="button" class="audio-mini" data-speak-word="${escapeHtml(word)}" data-accent="us" title="美音朗读">🔊</button>
                        <button type="button" class="audio-mini" data-speak-word="${escapeHtml(word)}" data-accent="us" data-speed="slow" title="慢速朗读">🐢</button>
                      </span>
                    `
                    )
                    .join("")}
                </div>
              </article>
            `
            )
            .join("")}
        </div>
      </div>
    `
    )
    .join("");

  return `
    <div class="unit-card">
      <div class="unit-card-head">
        <div>
          <span class="unit-era-badge">音标入门 · 48 个国际音标全覆盖</span>
          <h2 class="unit-head-title">${escapeHtml(ph.title || "48 个国际音标与自然拼读基础")}</h2>
          <p class="muted" style="margin:0;font-size:13px;">${escapeHtml(ph.subtitle || "")}</p>
        </div>
        <div class="unit-actions">
          <button type="button" class="primary-btn" data-back-junior="1">开始第 1 关：初一上 →</button>
        </div>
      </div>

      ${groupsHtml}

      <h3 class="phonetics-rules-heading">自然拼读 4 条高频规律</h3>
      <div class="grammar-list">${rulesHtml}</div>
    </div>
  `;
}

function renderCurriculumFindResults(data) {
  const box = $("curriculumFindResults");
  if (!box) return;
  const q = state.curriculumFindQuery.trim().toLowerCase();
  const pool = [
    ...(data?.senior?.units || []).map((u) => ({ stage: "senior", badge: "高中", unit: u })),
    ...(data?.units || []).map((u) => ({ stage: "junior", badge: "初中", unit: u })),
  ];
  const ordered = state.navStage === "senior" ? pool : [
    ...(data?.units || []).map((u) => ({ stage: "junior", badge: "初中", unit: u })),
    ...(data?.senior?.units || []).map((u) => ({ stage: "senior", badge: "高中", unit: u })),
  ];
  if (!q || !ordered.length) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }

  const hits = [];
  for (const item of ordered) {
    const u = item.unit;
    const matchedWord = (u.words || []).find(
      (w) =>
        w.word.toLowerCase().includes(q) ||
        w.old_meaning.toLowerCase().includes(q) ||
        w.new_meaning.toLowerCase().includes(q)
    );
    const matchedGrammar = (u.grammar || []).find(
      (g) => g.title.toLowerCase().includes(q) || g.plainRule.toLowerCase().includes(q)
    );
    if (
      u.title.toLowerCase().includes(q) ||
      u.subtitle.toLowerCase().includes(q) ||
      matchedWord ||
      matchedGrammar
    ) {
      hits.push({
        stage: item.stage,
        badge: item.badge,
        unit: u,
        reason: matchedWord
          ? `词：${matchedWord.word}`
          : matchedGrammar
          ? `语法：${matchedGrammar.title.replace(/^\d+\.\s*/, "")}`
          : u.title,
      });
    }
    if (hits.length >= 14) break;
  }

  box.classList.remove("hidden");
  if (!hits.length) {
    box.innerHTML = `<span class="muted">课本大纲内未匹配到 “${escapeHtml(state.curriculumFindQuery.trim())}”，可前往「英语查词」查 45 万词库。</span>`;
    return;
  }
  box.innerHTML = hits
    .map(
      (h) => `
      <button type="button" class="chip find-chip" data-find-unit="${escapeHtml(h.unit.id)}" data-find-stage="${escapeHtml(h.stage)}">
        <b>${escapeHtml(h.badge)} · ${escapeHtml(h.unit.gradeLabel)} · ${escapeHtml(h.unit.step)}</b>
        <span>${escapeHtml(h.reason)}</span>
      </button>
    `
    )
    .join("");
}

function renderCurriculum() {
  const data = state.curriculum;
  if (!data || !data.units?.length) return;

  const juniorUnits = data.units || [];
  const seniorUnits = data.senior?.units || [];
  const allUnits = [...juniorUnits, ...seniorUnits];
  const allDone = allUnits.filter((u) => state.doneUnits.has(u.id)).length;
  const phCount = (data.phonetics?.groups || []).reduce((acc, g) => acc + (g.items?.length || 0), 0) || 48;

  const stageJuniorBtn = $("stageBtnJunior");
  if (stageJuniorBtn) {
    stageJuniorBtn.textContent = `📘 初中全套 (${juniorUnits.length}关 · ${data.totalWords || 0}词)`;
  }
  const stageSeniorBtn = $("stageBtnSenior");
  if (stageSeniorBtn) {
    const sWords = data.senior?.totalWords || 0;
    stageSeniorBtn.textContent = `📗 高中全套 (${seniorUnits.length}关 · ${sWords}词)`;
  }

  document.querySelectorAll("[data-nav-stage]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.navStage === state.navStage);
  });

  const isUnitStage = state.navStage === "junior" || state.navStage === "senior";
  $("juniorNavControls")?.classList.toggle("hidden", !isUnitStage);

  const subEl = $("navProgressSub");
  if (state.navStage === "phonetics") {
    $("navEraTitle").textContent = "国际音标与自然拼读基础";
    $("navEraDesc").textContent = "从 20 个元音 + 28 个辅音到高频自然拼读规律，支持美音 / 英音 / 慢速对照跟读。";
    $("navProgressNum").textContent = `总 ${allDone} / ${allUnits.length} 关已复习`;
    $("navProgressFill").style.width = `${allUnits.length ? Math.round((allDone / allUnits.length) * 100) : 0}%`;
    if (subEl) subEl.textContent = `${phCount} 音标 · ${data.totalAllWords || data.totalWords || 0} 全阶段核心词`;
    $("unitStage").innerHTML = renderPhoneticsStage(data);
    return;
  }

  const stageUnits = state.navStage === "senior" ? seniorUnits : juniorUnits;
  const stageTotal = stageUnits.length || 1;
  const stageDone = stageUnits.filter((u) => state.doneUnits.has(u.id)).length;
  const stagePrefix = state.navStage === "senior" ? "高中" : "初中";

  $("navEraTitle").textContent = state.navStage === "senior"
    ? data.senior?.title || "高中英语全套分级复习"
    : data.eraTitle || "英语课本分级复习导航 · 初中至高中全套";
  $("navEraDesc").textContent = state.navStage === "senior"
    ? data.senior?.desc || ""
    : data.eraDesc || "";
  $("navProgressNum").textContent = `${stagePrefix} ${stageDone} / ${stageUnits.length} 关（总 ${allDone}/${allUnits.length}）`;
  $("navProgressFill").style.width = `${Math.round((stageDone / stageTotal) * 100)}%`;
  if (subEl) {
    subEl.textContent =
      state.navStage === "senior"
        ? `高中 ${data.senior?.totalWords || 0} 核心词 · ${data.senior?.totalGrammar || 0} 语法 · ${data.senior?.totalQuiz || 0} 测验`
        : `初中 ${data.totalWords || 0} 词 + 高中 ${data.senior?.totalWords || 0} 词（共 ${data.totalAllWords || data.totalWords || 0} 词）`;
  }

  // Semester tabs (Junior or Senior)
  const grades = getStageGrades();
  const activeGradeId = getStageGradeId();
  const gradeBarEl = $("gradeBar");
  if (gradeBarEl) {
    const gradePills = grades.map((g) => {
      const gUnits = stageUnits.filter((u) => u.gradeId === g.id);
      const gDone = gUnits.filter((u) => state.doneUnits.has(u.id)).length;
      const isAct = activeGradeId === g.id;
      return `
        <button type="button" class="grade-pill ${isAct ? "active" : ""}" data-grade-id="${escapeHtml(g.id)}" title="${escapeHtml(g.desc || "")}">
          ${escapeHtml(g.label)} <small>${gDone}/${gUnits.length}</small>
        </button>
      `;
    });
    gradePills.push(`
      <button type="button" class="grade-pill ${activeGradeId === "all" ? "active" : ""}" data-grade-id="all">
        全部 <small>${stageUnits.length}</small>
      </button>
    `);
    gradeBarEl.innerHTML = gradePills.join("");
  }

  renderCurriculumFindResults(data);

  const activeUnitId = getStageUnitId();
  const visibleUnits =
    activeGradeId === "all"
      ? stageUnits
      : stageUnits.filter((u) => u.gradeId === activeGradeId);

  $("unitRail").innerHTML = visibleUnits
    .map((u) => {
      const isActive = u.id === activeUnitId;
      const isDone = state.doneUnits.has(u.id);
      return `
        <button type="button" class="unit-pill ${isActive ? "active" : ""} ${isDone ? "done" : ""}" data-unit-id="${escapeHtml(u.id)}">
          <strong>${escapeHtml(u.step)} ${isDone ? "✓" : ""}</strong>
          <span>${escapeHtml(u.title.split("：")[0])}</span>
        </button>
      `;
    })
    .join("");

  const foundIdx = stageUnits.findIndex((u) => u.id === activeUnitId);
  const unitIdx = foundIdx >= 0 ? foundIdx : 0;
  const unit = stageUnits[unitIdx];
  if (!unit) return;
  if (unit.id !== activeUnitId) setStageUnitId(state.navStage, unit.id);
  const prevUnit = unitIdx > 0 ? stageUnits[unitIdx - 1] : null;
  const nextUnit = unitIdx < stageUnits.length - 1 ? stageUnits[unitIdx + 1] : null;
  const isDone = state.doneUnits.has(unit.id);
  const savedSet = new Set(state.cards.map((c) => c.word.trim().toLowerCase()));

  let subHtml = "";
  if (state.unitSubTab === "words") {
    const allWords = unit.words || [];
    const filteredWords = allWords.filter((w) => {
      if (state.wordFilter === "bridge") return (w.tags || "").includes("旧词新意");
      if (state.wordFilter === "unsaved") return !savedSet.has(w.word.toLowerCase());
      return true;
    });
    const bridgeCount = allWords.filter((w) => (w.tags || "").includes("旧词新意")).length;
    const unsavedCount = allWords.filter((w) => !savedSet.has(w.word.toLowerCase())).length;

    const wordsToolbar = `
      <div class="words-toolbar">
        <div class="words-filter-pills">
          <button type="button" class="tiny-pill ${state.wordFilter === "all" ? "active" : ""}" data-word-filter="all">全部 (${allWords.length})</button>
          ${bridgeCount > 0 ? `<button type="button" class="tiny-pill ${state.wordFilter === "bridge" ? "active" : ""}" data-word-filter="bridge">旧词新意 (${bridgeCount})</button>` : ""}
          <button type="button" class="tiny-pill ${state.wordFilter === "unsaved" ? "active" : ""}" data-word-filter="unsaved">待收卡 (${unsavedCount})</button>
        </div>
        <div class="seg-control compact">
          <button type="button" class="seg-btn ${state.wordViewMode === "cards" ? "active" : ""}" data-word-view="cards">卡片模式</button>
          <button type="button" class="seg-btn ${state.wordViewMode === "table" ? "active" : ""}" data-word-view="table">紧凑词表</button>
        </div>
      </div>
    `;

    if (filteredWords.length === 0) {
      subHtml = `${wordsToolbar}<div class="dict-panel muted">当前筛选下暂无词汇，可点击「全部」查看本关完整词表。</div>`;
    } else if (state.wordViewMode === "table") {
      subHtml = `
        ${wordsToolbar}
        <div class="compact-word-table-wrap">
          <table class="compact-word-table">
            <thead>
              <tr>
                <th>单词 / 音标</th>
                <th>基础义 → 拓展义</th>
                <th>发音</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${filteredWords
                .map((w) => {
                  const exists = savedSet.has(w.word.toLowerCase());
                  return `
                    <tr>
                      <td>
                        <button type="button" class="table-word-btn" data-lookup-word="${escapeHtml(w.word)}">${escapeHtml(w.word)}</button>
                        <small class="muted">${escapeHtml(w.pos)}</small>
                        ${w.phonetic ? `<div class="ipa-inline">/${escapeHtml(w.phonetic)}/</div>` : ""}
                      </td>
                      <td>
                        <div>${escapeHtml(w.old_meaning)} → <b>${escapeHtml(w.new_meaning)}</b></div>
                        <div class="muted" style="font-size:12px;">${escapeHtml(w.mnemonic)}</div>
                      </td>
                      <td>
                        <div class="junior-audio-group">
                          <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="us">美</button>
                          <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="uk">英</button>
                          <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="us" data-speed="slow">🐢</button>
                        </div>
                      </td>
                      <td>
                        <button type="button" class="tiny-btn" data-unit-make-card="${escapeHtml(w.word)}">${exists ? "✓ 已在卡" : "+ 制卡"}</button>
                      </td>
                    </tr>
                  `;
                })
                .join("")}
            </tbody>
          </table>
        </div>
      `;
    } else {
      subHtml = `
        ${wordsToolbar}
        <div class="junior-words-grid">
          ${filteredWords
            .map((w) => {
              const exists = savedSet.has(w.word.toLowerCase());
              return `
                <article class="junior-word-card">
                  <div class="junior-word-top">
                    <div class="junior-word-main">
                      <strong>${escapeHtml(w.word)}</strong>
                      <small>${escapeHtml(w.pos)}</small>
                      ${w.phonetic ? `<span class="ipa-inline">/${escapeHtml(w.phonetic)}/</span>` : ""}
                    </div>
                    <div class="junior-audio-group">
                      <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="us">🔊 美</button>
                      <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="uk">🔊 英</button>
                      <button type="button" class="audio-btn" data-speak-word="${escapeHtml(w.word)}" data-accent="us" data-speed="slow">🐢 慢</button>
                    </div>
                  </div>
                  <div class="junior-word-bridge">
                    ${escapeHtml(w.old_meaning)} → <b>${escapeHtml(w.new_meaning)}</b>
                  </div>
                  <div class="junior-word-mnemonic">${escapeHtml(w.mnemonic)}</div>
                  <div class="junior-word-foot">
                    <button type="button" class="tiny-btn" data-lookup-word="${escapeHtml(w.word)}">查详尽词典</button>
                    <button type="button" class="tiny-btn" data-unit-make-card="${escapeHtml(w.word)}">
                      ${exists ? "✓ 已在卡库" : "+ 制为微卡片"}
                    </button>
                  </div>
                </article>
              `;
            })
            .join("")}
        </div>
      `;
    }
  } else if (state.unitSubTab === "grammar") {
    subHtml = `
      <div class="grammar-list">
        ${unit.grammar
          .map(
            (g) => `
            <article class="grammar-card">
              <h3>${escapeHtml(g.title)}</h3>
              <p class="grammar-rule">${escapeHtml(g.plainRule)}</p>
              <div class="grammar-patterns">
                ${(g.patterns || []).map((pt) => `<div>• ${escapeHtml(pt)}</div>`).join("")}
              </div>
              <div class="grammar-pitfall">⚠ 常见提醒：${escapeHtml(g.pitfall)}</div>
            </article>
          `
          )
          .join("")}
      </div>
    `;
  } else if (state.unitSubTab === "sentences") {
    subHtml = `
      <div class="sentence-list">
        ${unit.sentences
          .map(
            (s) => `
            <article class="sentence-card">
              <div class="sentence-top">
                <div>
                  <p class="sentence-en">${escapeHtml(s.en)}</p>
                  <p class="sentence-zh">${escapeHtml(s.zh)}</p>
                </div>
                <div class="junior-audio-group">
                  <button type="button" class="audio-btn" data-speak-word="${escapeHtml(s.en)}" data-accent="us">🔊 朗读</button>
                  <button type="button" class="audio-btn" data-speak-word="${escapeHtml(s.en)}" data-accent="us" data-speed="slow">🐢 慢读</button>
                </div>
              </div>
              <div class="sentence-note">${escapeHtml(s.note)}</div>
            </article>
          `
          )
          .join("")}
      </div>
    `;
  } else {
    subHtml = `
      <div class="quiz-list">
        ${unit.quiz
          .map((q, qIdx) => {
            const key = `${unit.id}_${qIdx}`;
            const picked = state.quizResults[key];
            return `
              <article class="quiz-card">
                <p class="quiz-prompt">${qIdx + 1}. ${escapeHtml(q.prompt)}</p>
                <div class="quiz-opts">
                  ${q.options
                    .map((opt, optIdx) => {
                      let cls = "";
                      if (picked !== undefined) {
                        if (optIdx === q.answer) cls = "correct";
                        else if (optIdx === picked) cls = "wrong";
                      }
                      return `<button type="button" class="quiz-opt ${cls}" data-quiz-idx="${qIdx}" data-opt-idx="${optIdx}">${escapeHtml(opt)}</button>`;
                    })
                    .join("")}
                </div>
                ${
                  picked !== undefined
                    ? `<div class="quiz-explain">${picked === q.answer ? "✓ 回答正确！" : "提示："} ${escapeHtml(q.explain)}</div>`
                    : ""
                }
              </article>
            `;
          })
          .join("")}
      </div>
    `;
  }

  $("unitStage").innerHTML = `
    <div class="unit-card">
      <div class="unit-card-head">
        <div>
          <span class="unit-era-badge">${escapeHtml(unit.eraTag)}</span>
          <h2 class="unit-head-title">${escapeHtml(unit.step)} · ${escapeHtml(unit.title)}</h2>
          <p class="muted" style="margin:0;font-size:13px;">${escapeHtml(unit.subtitle)}</p>
        </div>
        <div class="unit-actions">
          <button type="button" class="ghost-btn" id="unitBatchSaveBtn">+ 本关 ${unit.words.length} 词收进微卡片</button>
          <button type="button" class="${isDone ? "primary-btn" : "ghost-btn"}" id="toggleUnitDoneBtn">
            ${isDone ? "✓ 本关已复习" : "标记本关已复习"}
          </button>
        </div>
      </div>

      <div class="unit-hook">${escapeHtml(unit.memoryHook)}</div>

      <div class="unit-subtabs">
        <button type="button" class="unit-subtab ${state.unitSubTab === "words" ? "active" : ""}" data-unit-sub="words">核心单词 (${unit.words.length})</button>
        <button type="button" class="unit-subtab ${state.unitSubTab === "grammar" ? "active" : ""}" data-unit-sub="grammar">语法精讲 (${unit.grammar.length})</button>
        <button type="button" class="unit-subtab ${state.unitSubTab === "sentences" ? "active" : ""}" data-unit-sub="sentences">经典例句 (${unit.sentences.length})</button>
        <button type="button" class="unit-subtab ${state.unitSubTab === "quiz" ? "active" : ""}" data-unit-sub="quiz">随堂小测 (${unit.quiz.length})</button>
      </div>

      ${subHtml}

      <div class="unit-pager-foot">
        <div>
          ${prevUnit ? `<button type="button" class="ghost-btn" data-goto-unit="${escapeHtml(prevUnit.id)}">← ${escapeHtml(prevUnit.step)}：${escapeHtml(prevUnit.title.split("：")[0])}</button>` : ""}
        </div>
        <div>
          ${nextUnit ? `<button type="button" class="primary-btn" data-goto-unit="${escapeHtml(nextUnit.id)}">下一关 (${escapeHtml(nextUnit.step)}) →</button>` : ""}
        </div>
      </div>
    </div>
  `;
}

async function saveWholeUnitCards(unit) {
  if (!unit?.words?.length) return;
  try {
    const res = await apiFetch("/api/cards/batch", {
      method: "POST",
      body: JSON.stringify({ cards: unit.words, duplicateMode: "skip" }),
    });
    showToast(`本关导入完成：新增 ${res.inserted} 张（已存在跳过 ${res.skipped} 张）`);
    await refreshCards();
    renderCurriculum();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  }
}

/* ==================== English Lookup ==================== */
async function searchEn(query) {
  const q = String(query || "").trim();
  $("enSuggestList").classList.add("hidden");
  $("enSearchInput").value = q;
  $("enClearBtn").classList.toggle("hidden", !q);
  clearTimeout(state.seedingRetryTimer);
  if (state.view === "en") syncUrl("en", q);

  if (!q) {
    $("enEmptyState").classList.remove("hidden");
    $("enResultArea").classList.add("hidden");
    state.enData = null;
    return;
  }

  $("enEmptyState").classList.add("hidden");
  $("enResultArea").classList.remove("hidden");
  $("enResultArea").innerHTML = `<div class="dict-panel muted">正在检索 “${escapeHtml(q)}” ...</div>`;

  try {
    const data = await apiFetch(`/api/en/search?q=${encodeURIComponent(q)}&limit=20`);
    if (data.seeding) {
      $("enResultArea").innerHTML = `
        <div class="notice-banner">
          词库正在后台导入数据库（约十几秒即可完成），2.5 秒后自动为您重试查询...
        </div>
      `;
      state.seedingRetryTimer = setTimeout(() => {
        if ($("enSearchInput").value.trim() === q && state.view === "en") searchEn(q);
      }, 2500);
      return;
    }
    state.enData = data;
    state.enActiveSourceIdx = 0;
    pushRecentEn(q);
    renderEnResult();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") {
      $("enResultArea").innerHTML = `<div class="notice-banner">${escapeHtml(err.message)}</div>`;
    }
  }
}

function renderEnResult() {
  const data = state.enData;
  const container = $("enResultArea");
  if (!data) return;

  const groups = data.exactGroups || [];
  const prefixMatches = data.prefixMatches || [];
  const reverseMatches = data.reverseMatches || [];
  const jh = data.juniorHint;

  if (groups.length === 0 && prefixMatches.length === 0 && reverseMatches.length === 0 && !jh) {
    container.innerHTML = `
      <div class="dict-panel">
        <p style="margin:0 0 6px;"><strong>未找到 “${escapeHtml(data.query)}”</strong></p>
        <p class="muted">可尝试输入英文词根、前缀或中文关键词反查。</p>
      </div>
    `;
    return;
  }

  const firstEntry = groups[0]?.entries?.[0];
  const displayWord = firstEntry?.display_word || data.query;
  const phonetic = groups.flatMap((g) => g.entries).find((e) => e.phonetic)?.phonetic || "";
  const existing = data.existingCard;

  let html = "";

  if (jh) {
    const stageBadge = jh.stage === "senior" ? "📗 高中课本关联" : "📘 初中课本关联";
    html += `
      <div class="junior-hint-banner">
        <div>
          <strong>${stageBadge}（${escapeHtml(jh.gradeLabel ? `${jh.gradeLabel} · ${jh.step}` : jh.step)}）</strong>：
          ${escapeHtml(jh.old_meaning)} → <b>${escapeHtml(jh.new_meaning)}</b>
          ${jh.example ? `<div class="muted" style="margin-top:2px;">例句：${escapeHtml(jh.example)}</div>` : ""}
        </div>
        <button type="button" class="tiny-btn" data-jump-unit="${escapeHtml(jh.unitId)}" data-jump-stage="${escapeHtml(jh.stage || "junior")}">回到${escapeHtml(jh.step)}复习</button>
      </div>
    `;
  }

  if (groups.length > 0) {
    html += `
      <div class="word-banner">
        <div class="word-title-wrap">
          <h1 class="word-heading">${escapeHtml(displayWord)}</h1>
          <div class="phonetic-row">
            ${phonetic ? `<span class="ipa">/${escapeHtml(phonetic)}/</span>` : ""}
            <button type="button" class="audio-btn" data-speak-word="${escapeHtml(displayWord)}" data-accent="us">🔊 美音</button>
            <button type="button" class="audio-btn" data-speak-word="${escapeHtml(displayWord)}" data-accent="uk">🔊 英音</button>
            <button type="button" class="audio-btn" data-speak-word="${escapeHtml(displayWord)}" data-accent="us" data-speed="slow">🐢 慢速</button>
          </div>
        </div>
        <button type="button" id="openMakeCardBtn" class="make-card-btn ${existing ? "saved" : ""}">
          ${existing ? "✎ 已制卡 · 编辑" : "+ 制作为微卡片"}
        </button>
      </div>
    `;

    html += `<div class="dict-tabs" role="tablist">`;
    groups.forEach((g, idx) => {
      const active = idx === state.enActiveSourceIdx ? "active" : "";
      html += `<button type="button" class="dict-tab ${active}" data-en-tab="${idx}">${escapeHtml(g.dict_source)} (${g.entries.length})</button>`;
    });
    html += `</div>`;

    const activeGroup = groups[state.enActiveSourceIdx] || groups[0];
    html += `<div class="dict-panel dict-html" id="enDictPanel">`;
    for (const entry of activeGroup.entries) {
      html += `<div class="entry-item">`;
      if (entry.phonetic && entry.phonetic !== phonetic) {
        html += `<div class="muted" style="margin-bottom:4px;">/${escapeHtml(entry.phonetic)}/</div>`;
      }
      html += sanitizeDictHtml(entry.definition);
      html += `</div>`;
      if (activeGroup.entries.length > 1) {
        html += `<hr style="border:0;border-top:1px dashed var(--border);margin:12px 0;">`;
      }
    }
    html += `</div>`;
  } else {
    html += `
      <div class="notice-banner">
        未精确匹配到 “${escapeHtml(data.query)}”，以下为相近词条或中文反查结果：
      </div>
    `;
  }

  if (reverseMatches.length > 0) {
    html += `
      <div class="related-box">
        <h3>中文反查英文匹配</h3>
        <div class="related-list">
          ${reverseMatches
            .map(
              (r) => `
              <button type="button" class="related-item" data-jump-en="${escapeHtml(r.word)}">
                <strong>${escapeHtml(r.display_word)}</strong>
                <span>${escapeHtml(r.dict_source)} · ${escapeHtml(stripHtmlTags(r.definition).slice(0, 60))}</span>
              </button>
            `
            )
            .join("")}
        </div>
      </div>
    `;
  }

  if (prefixMatches.length > 0) {
    html += `
      <div class="related-box">
        <h3>词头联想</h3>
        <div class="related-list">
          ${prefixMatches
            .slice(0, 12)
            .map(
              (p) => `
              <button type="button" class="related-item" data-jump-en="${escapeHtml(p.word)}">
                <strong>${escapeHtml(p.display_word)}</strong>
                <span>${p.phonetic ? `/${escapeHtml(p.phonetic)}/` : "点击查词"}</span>
              </button>
            `
            )
            .join("")}
        </div>
      </div>
    `;
  }

  container.innerHTML = html;
}

async function fetchSuggestions(q) {
  const clean = q.trim();
  if (!clean) {
    $("enSuggestList").classList.add("hidden");
    return;
  }
  try {
    const data = await apiFetch(`/api/en/suggest?q=${encodeURIComponent(clean)}&limit=8`);
    const list = data.suggestions || [];
    const box = $("enSuggestList");
    if (!list.length) {
      box.classList.add("hidden");
      return;
    }
    state.suggestIdx = -1;
    box.innerHTML = list
      .map(
        (item, idx) =>
          `<button type="button" class="suggest-item" data-suggest-word="${escapeHtml(item.word)}" data-idx="${idx}">
            <span>${escapeHtml(item.display_word)}</span>
            <small class="muted">↵</small>
          </button>`
      )
      .join("");
    box.classList.remove("hidden");
  } catch {
    $("enSuggestList").classList.add("hidden");
  }
}

/* ==================== Chinese Dictionary ==================== */
async function searchZh(query) {
  const q = String(query || "").trim();
  $("zhSearchInput").value = q;
  $("zhClearBtn").classList.toggle("hidden", !q);
  clearTimeout(state.seedingRetryTimer);
  if (state.view === "zh") syncUrl("zh", q);

  if (!q) {
    $("zhEmptyState").classList.remove("hidden");
    $("zhResultArea").classList.add("hidden");
    state.zhData = null;
    return;
  }

  $("zhEmptyState").classList.add("hidden");
  $("zhResultArea").classList.remove("hidden");
  $("zhResultArea").innerHTML = `<div class="dict-panel muted">正在查询汉语词库 “${escapeHtml(q)}” ...</div>`;

  try {
    const data = await apiFetch(`/api/zh/search?q=${encodeURIComponent(q)}&limit=20`);
    if (data.seeding) {
      $("zhResultArea").innerHTML = `
        <div class="notice-banner">
          汉语词库正在后台导入数据库，2.5 秒后自动为您重试查询...
        </div>
      `;
      state.seedingRetryTimer = setTimeout(() => {
        if ($("zhSearchInput").value.trim() === q && state.view === "zh") searchZh(q);
      }, 2500);
      return;
    }
    state.zhData = data;
    state.zhActiveSourceIdx = 0;
    renderZhResult();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") {
      $("zhResultArea").innerHTML = `<div class="notice-banner">${escapeHtml(err.message)}</div>`;
    }
  }
}

function renderZhResult() {
  const data = state.zhData;
  const container = $("zhResultArea");
  if (!data) return;

  const groups = data.groups || [];
  const prefix = data.prefixMatches || [];

  if (!groups.length && !prefix.length) {
    container.innerHTML = `<div class="dict-panel">未找到汉语词条 “${escapeHtml(data.query)}”。</div>`;
    return;
  }

  const firstPinyin = groups.flatMap((g) => g.entries).find((e) => e.pinyin)?.pinyin || "";
  let html = "";

  if (groups.length) {
    html += `
      <div class="word-banner">
        <div class="word-title-wrap">
          <h1 class="word-heading">${escapeHtml(data.query)}</h1>
          <div class="phonetic-row">
            ${firstPinyin ? `<span class="ipa">${escapeHtml(firstPinyin)}</span>` : ""}
            <button type="button" class="audio-btn" data-speak-word="${escapeHtml(data.query)}" data-accent="zh">🔊 朗读</button>
          </div>
        </div>
      </div>
    `;

    html += `<div class="dict-tabs">`;
    groups.forEach((g, idx) => {
      const active = idx === state.zhActiveSourceIdx ? "active" : "";
      html += `<button type="button" class="dict-tab ${active}" data-zh-tab="${idx}">${escapeHtml(g.dict_source)} (${g.entries.length})</button>`;
    });
    html += `</div>`;

    const activeGroup = groups[state.zhActiveSourceIdx] || groups[0];
    html += `<div class="dict-panel dict-html">`;
    for (const e of activeGroup.entries) {
      if (e.pinyin) {
        html += `<div class="muted" style="margin-bottom:6px;">拼音：${escapeHtml(e.pinyin)}</div>`;
      }
      html += sanitizeDictHtml(e.definition);
    }
    html += `</div>`;
  } else {
    html += `<div class="notice-banner">未精确匹配 “${escapeHtml(data.query)}”，为您推荐相关词语：</div>`;
  }

  if (prefix.length) {
    html += `
      <div class="related-box">
        <h3>相关词语</h3>
        <div class="related-list">
          ${prefix
            .map(
              (p) => `
              <button type="button" class="related-item" data-jump-zh="${escapeHtml(p.word)}">
                <strong>${escapeHtml(p.word)}</strong>
                <span>${escapeHtml(p.pinyin || "点击查看释义")}</span>
              </button>
            `
            )
            .join("")}
        </div>
      </div>
    `;
  }

  container.innerHTML = html;
}

/* ==================== MicroCards CRUD, Bulk & SM-2 Review ==================== */
async function refreshCards() {
  try {
    const status = $("cardStatusSelect").value || "all";
    const tag = $("cardTagSelect").value || "";
    const q = $("cardSearchInput").value.trim();

    const [dueData, listData] = await Promise.all([
      apiFetch(`/api/cards?due=1${state.reviewTag ? `&tag=${encodeURIComponent(state.reviewTag)}` : ""}`),
      apiFetch(`/api/cards?status=${encodeURIComponent(status)}&tag=${encodeURIComponent(tag)}&q=${encodeURIComponent(q)}`),
    ]);

    state.dueCards = dueData.cards || [];
    state.dueCount = Number(dueData.dueCount || 0);
    state.masteredCount = Number(listData.masteredCount || 0);
    state.totalCount = Number(listData.totalCount || 0);
    state.cards = listData.cards || [];
    state.tags = listData.tags || [];

    const visibleIds = new Set(state.cards.map((c) => c.id));
    for (const id of Array.from(state.selectedIds)) {
      if (!visibleIds.has(id)) state.selectedIds.delete(id);
    }

    updateDueBadges();
    renderReviewTags();
    renderTagSelect();
    renderSummaryBar();
    renderReviewStage();
    renderCardsGrid();
    if (state.view === "nav" && state.curriculum) renderCurriculum();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  }
}

function updateDueBadges() {
  const badge = $("dueBadge");
  const sub = $("subDueCount");
  if (state.dueCount > 0) {
    badge.textContent = String(state.dueCount);
    badge.classList.remove("hidden");
    sub.textContent = `(${state.dueCount})`;
  } else {
    badge.classList.add("hidden");
    sub.textContent = "(0)";
  }
}

function renderSummaryBar() {
  $("cardsSummaryStats").innerHTML = `共 <strong>${state.totalCount}</strong> 张 · 今日待复习 <strong>${state.dueCount}</strong> 张 · 已掌握 <strong>${state.masteredCount}</strong> 张`;
  $("toggleBulkModeBtn").textContent = state.bulkMode ? "✕ 退出批量" : "☑ 批量整理";
  $("bulkActionBar").classList.toggle("hidden", !state.bulkMode);
  $("bulkSelectedCount").textContent = `已选 ${state.selectedIds.size} 张`;
}

function renderReviewTags() {
  const bar = $("reviewTagBar");
  const tags = ["", ...state.tags];
  bar.innerHTML = tags
    .map((t) => {
      const active = state.reviewTag === t ? "active" : "";
      const label = t ? `# ${t}` : "全部标签";
      return `<button type="button" class="dict-tab ${active}" data-review-tag="${escapeHtml(t)}">${escapeHtml(label)}</button>`;
    })
    .join("");
}

function renderTagSelect() {
  const sel = $("cardTagSelect");
  const curr = sel.value;
  sel.innerHTML = `<option value="">全部标签</option>` +
    state.tags.map((t) => `<option value="${escapeHtml(t)}">${escapeHtml(t)}</option>`).join("");
  if (state.tags.includes(curr)) sel.value = curr;
}

function renderReviewStage() {
  const stage = $("reviewStage");
  if (state.dueCards.length === 0) {
    stage.innerHTML = `
      <div class="empty-hero" style="padding-top:32px;">
        <p class="hero-title">今日待复习已全部清空</p>
        <p class="hero-sub">${state.reviewTag ? `标签「${escapeHtml(state.reviewTag)}」下暂无到期卡片。` : "去「课本复习」挑几个关卡单词，或随时查词添加新微卡片。"}</p>
        <div class="sample-chips">
          <button type="button" class="primary-btn" id="emptyGoNavBtn">去课本复习导航</button>
          <button type="button" class="ghost-btn" id="emptyGoListBtn">浏览全部卡片</button>
        </div>
      </div>
    `;
    return;
  }

  const card = state.dueCards[0];
  const tags = (card.tags || "")
    .split(/[,，]/)
    .map((s) => s.trim())
    .filter(Boolean);

  stage.innerHTML = `
    <div class="review-stage">
      <div class="review-progress">
        待复习：<strong>${state.dueCards.length}</strong> 张 · 第 ${(Number(card.review_count) || 0) + 1} 次复习
      </div>
      <div class="flip-scene">
        <div class="flip-card ${state.reviewFlipped ? "flipped" : ""}" id="flipCardEl">
          <div class="card-face card-front">
            <h2 class="card-word-xl">${escapeHtml(card.word)}</h2>
            <div class="phonetic-row" style="justify-content:center;">
              ${card.phonetic ? `<span class="ipa">/${escapeHtml(card.phonetic)}/</span>` : ""}
              <button type="button" class="audio-btn" data-speak-word="${escapeHtml(card.word)}" data-accent="us">🔊 美音</button>
              <button type="button" class="audio-btn" data-speak-word="${escapeHtml(card.word)}" data-accent="uk">🔊 英音</button>
              <button type="button" class="audio-btn" data-speak-word="${escapeHtml(card.word)}" data-accent="us" data-speed="slow">🐢 慢速</button>
            </div>
            ${tags.length ? `<div class="card-tags">${tags.map((t) => `<span class="tag-pill">${escapeHtml(t)}</span>`).join("")}</div>` : ""}
            <div class="flip-hint">点击卡片翻转查看“旧意 → 新意”桥接（快捷键 空格）</div>
          </div>

          <div class="card-face card-back">
            <div class="back-header">
              <strong>${escapeHtml(card.word)} ${card.phonetic ? `<small class="muted">/${escapeHtml(card.phonetic)}/</small>` : ""}</strong>
              <button type="button" class="tiny-btn" data-edit-card="${card.id}">编辑</button>
            </div>
            <div class="bridge-box">
              <div class="bridge-col">
                <small>课本基础义（旧意）</small>
                <p>${escapeHtml(card.old_meaning || "—")}</p>
              </div>
              <div class="bridge-arrow">→</div>
              <div class="bridge-col new">
                <small>现代实用义（新意）</small>
                <p>${escapeHtml(card.new_meaning || "—")}</p>
              </div>
            </div>
            ${card.mnemonic ? `<div class="mnemonic-box"><strong>生活类比 / 记忆提示</strong>${escapeHtml(card.mnemonic)}</div>` : ""}
            ${card.example ? `<div class="example-box">${escapeHtml(card.example)}</div>` : ""}
          </div>
        </div>
      </div>

      <div class="review-actions">
        <button type="button" class="rate-btn again" data-rate="again" data-id="${card.id}">
          忘了（重来）<small>10分钟后 · 快捷键 1</small>
        </button>
        <button type="button" class="rate-btn hard" data-rate="hard" data-id="${card.id}">
          模糊<small>短期巩固 · 快捷键 2</small>
        </button>
        <button type="button" class="rate-btn good" data-rate="good" data-id="${card.id}">
          记住了<small>按曲线拉长 · 快捷键 3</small>
        </button>
      </div>
    </div>
  `;
}

function renderCardsGrid() {
  const grid = $("cardsGrid");
  if (!state.cards.length) {
    grid.innerHTML = `<div class="dict-panel muted">暂无符合条件的微卡片。</div>`;
    return;
  }
  const nowSec = Math.floor(Date.now() / 1000);
  grid.innerHTML = state.cards
    .map((c) => {
      const isDue = Number(c.next_review_at) <= nowSec;
      const statusTxt = isDue ? "待复习" : `间隔 ${c.interval_days} 天`;
      const isChecked = state.selectedIds.has(c.id);
      return `
        <article class="card-tile ${isChecked ? "selected" : ""}" data-tile-id="${c.id}">
          <div class="tile-top">
            <div class="tile-title-row">
              ${
                state.bulkMode
                  ? `<input type="checkbox" class="tile-check" data-check-card="${c.id}" ${isChecked ? "checked" : ""} aria-label="选择 ${escapeHtml(c.word)}">`
                  : ""
              }
              <div>
                <h3 class="tile-word">${escapeHtml(c.word)}</h3>
                ${c.phonetic ? `<span class="ipa">/${escapeHtml(c.phonetic)}/</span>` : ""}
              </div>
            </div>
            <button type="button" class="audio-btn" data-speak-word="${escapeHtml(c.word)}" data-accent="us">🔊</button>
          </div>
          <div class="tile-bridge">${escapeHtml(c.old_meaning || "—")} → <b>${escapeHtml(c.new_meaning || "—")}</b></div>
          ${c.mnemonic ? `<div class="tile-mnemonic">${escapeHtml(c.mnemonic)}</div>` : ""}
          <div class="tile-foot">
            <span>${escapeHtml(c.tags ? `${c.tags} · ` : "")}${statusTxt}</span>
            <div class="tile-btns">
              <button type="button" class="tiny-btn" data-edit-card="${c.id}">编辑</button>
              <button type="button" class="tiny-btn del" data-delete-card="${c.id}">删除</button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

async function submitReview(cardId, rating) {
  try {
    const res = await apiFetch(`/api/cards/${cardId}/review`, {
      method: "POST",
      body: JSON.stringify({ rating }),
    });
    state.reviewFlipped = false;
    showToast(`已记录：${res.intervalLabel || "已更新"}`);
    await refreshCards();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  }
}

/* ==================== Card Modal & Dict Quick-Fill ==================== */
function extractDictRefFromEnData() {
  const groups = state.enData?.exactGroups || [];
  if (!groups.length) return { summary: "", shortOld: "", example: "" };

  const active = groups[state.enActiveSourceIdx] || groups[0];
  const entry = active?.entries?.[0] || groups[0]?.entries?.[0];
  if (!entry) return { summary: "", shortOld: "", example: "" };

  const plain = stripHtmlTags(entry.definition);
  const shortOld = plain.slice(0, 72).replace(/[；;，,]+$/, "");

  let example = "";
  for (const g of groups) {
    for (const e of g.entries) {
      const m = stripHtmlTags(e.definition).match(/([A-Z][A-Za-z0-9 ,'"’\-]{8,100}[.!?])/);
      if (m) {
        example = m[1].trim();
        break;
      }
    }
    if (example) break;
  }

  return {
    summary: `${active.dict_source}：${plain.slice(0, 140)}${plain.length > 140 ? "..." : ""}`,
    shortOld,
    example,
  };
}

function openCardModal(prefill = {}) {
  const isEdit = Boolean(prefill.id);
  const jh = !isEdit && prefill.word && state.enData?.juniorHint ? state.enData.juniorHint : null;

  $("cardEditId").value = prefill.id || "";
  $("cardModalTitle").textContent = isEdit ? "编辑微卡片" : "制作为微卡片 · 旧词新义桥接";
  $("cardWordInput").value = prefill.word || "";
  $("cardPhoneticInput").value = prefill.phonetic || "";
  $("cardOldInput").value = prefill.old_meaning || jh?.old_meaning || "";
  $("cardNewInput").value = prefill.new_meaning || jh?.new_meaning || "";
  $("cardMnemonicInput").value = prefill.mnemonic || jh?.mnemonic || "";
  $("cardExampleInput").value = prefill.example || jh?.example || "";
  $("cardTagsInput").value = prefill.tags || jh?.tags || "";

  const refBox = $("cardDictRefBox");
  if (!isEdit && prefill.word && state.enData?.exactGroups?.length) {
    const ref = extractDictRefFromEnData();
    state.dictRefOld = ref.shortOld;
    state.dictRefExample = ref.example;
    if (ref.summary) {
      $("cardDictRefText").textContent = ref.summary;
      $("fillExFromRefBtn").classList.toggle("hidden", !ref.example);
      refBox.classList.remove("hidden");
    } else {
      refBox.classList.add("hidden");
    }
  } else {
    state.dictRefOld = "";
    state.dictRefExample = "";
    refBox.classList.add("hidden");
  }

  $("cardModal").classList.remove("hidden");
  setTimeout(() => ($("cardOldInput").value ? $("cardNewInput") : $("cardOldInput")).focus(), 40);
}

function closeCardModal() {
  $("cardModal").classList.add("hidden");
}

async function saveCardForm(e) {
  e.preventDefault();
  const id = $("cardEditId").value.trim();
  const payload = {
    word: $("cardWordInput").value.trim(),
    phonetic: $("cardPhoneticInput").value.trim(),
    old_meaning: $("cardOldInput").value.trim(),
    new_meaning: $("cardNewInput").value.trim(),
    mnemonic: $("cardMnemonicInput").value.trim(),
    example: $("cardExampleInput").value.trim(),
    tags: $("cardTagsInput").value.trim(),
  };

  try {
    const data = id
      ? await apiFetch(`/api/cards/${id}`, { method: "PUT", body: JSON.stringify(payload) })
      : await apiFetch("/api/cards", { method: "POST", body: JSON.stringify(payload) });

    closeCardModal();
    showToast(id ? "微卡片已更新" : "已添加至微卡片复习队列");
    if (state.enData && state.enData.query.toLowerCase() === payload.word.toLowerCase()) {
      state.enData.existingCard = data.card;
      renderEnResult();
    }
    await refreshCards();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  }
}

/* ==================== Smart Batch Paste Parser ==================== */
function cleanLabelPrefix(str, prefixes) {
  let out = String(str || "").trim();
  for (const p of prefixes) {
    if (out.startsWith(p)) out = out.slice(p.length).trim();
  }
  return out.replace(/^[:：]\s*/, "").trim();
}

function mergeTagsStr(baseTags, defaultTags) {
  const list = [];
  for (const src of [baseTags, defaultTags]) {
    if (!src) continue;
    for (const part of String(src).split(/[,，]/)) {
      const clean = part.trim();
      if (clean && !list.includes(clean)) list.push(clean);
    }
  }
  return list.join(", ");
}

function parseArrowLine(line) {
  const arrowParts = line.split(/\s*(?:→|->)\s*/);
  if (arrowParts.length < 2) return null;

  const left = arrowParts[0].trim();
  const right = arrowParts.slice(1).join(" → ").trim();

  let word = "";
  let oldM = "";
  const slashIdx = left.indexOf(" / ");
  if (slashIdx > 0) {
    word = left.slice(0, slashIdx).trim();
    oldM = cleanLabelPrefix(left.slice(slashIdx + 3), ["常见旧意", "旧意", "基础意思", "原意"]);
  } else {
    const colonMatch = left.match(/^([A-Za-z0-9\s\-()\/]+?)[：:]\s*(.+)$/);
    if (colonMatch) {
      word = colonMatch[1].trim();
      oldM = cleanLabelPrefix(colonMatch[2], ["常见旧意", "旧意", "基础意思", "原意"]);
    } else {
      word = left;
    }
  }

  let newM = cleanLabelPrefix(right, ["这里的意思", "新意", "IT场景", "当前意思"]);
  let mnemonic = "";
  const mnSplit = newM.split(/\s*(?:【记】|类比[：:]|记忆提示[：:])\s*/);
  if (mnSplit.length > 1) {
    newM = mnSplit[0].trim();
    mnemonic = mnSplit.slice(1).join(" ").trim();
  }

  return { word, old_meaning: oldM, new_meaning: newM, mnemonic, tags: "" };
}

function parseBatchLines(rawText, defaultTags = "") {
  const lines = String(rawText || "").split(/\r?\n/);
  const cards = [];

  for (const rawLine of lines) {
    let line = rawLine.trim();
    if (!line) continue;
    if (/^\|?[\s:\-|]+\|?$/.test(line) && line.includes("---")) continue;
    line = line.replace(/^[-*•]\s+/, "").trim();
    if (!line) continue;

    let item = null;
    if (line.includes("\t") || line.includes("|")) {
      let cols;
      if (line.includes("\t")) {
        cols = line.split("\t").map((s) => s.trim());
      } else {
        let stripped = line;
        if (stripped.startsWith("|")) stripped = stripped.slice(1);
        if (stripped.endsWith("|")) stripped = stripped.slice(0, -1);
        cols = stripped.split("|").map((s) => s.trim());
      }
      const firstLower = (cols[0] || "").toLowerCase();
      if (["单词", "单词 / 短语", "单词 / 术语", "word", "term", "词汇"].includes(firstLower)) continue;

      if (cols[0] && (cols[0].includes("→") || cols[0].includes("->"))) {
        const sub = parseArrowLine(cols[0]);
        if (sub) {
          item = { ...sub, mnemonic: sub.mnemonic || cols[1] || "", tags: cols[2] || "" };
        }
      } else if (cols.length >= 2 && cols[0]) {
        if (cols.length === 2) {
          item = { word: cols[0], old_meaning: "", new_meaning: cols[1], mnemonic: "", tags: "" };
        } else {
          const looksLikeIpa = /^\/?[^a-zA-Z\u4e00-\u9fff]*[ˈˌəɪʊæɑɔɛθðʃʒŋɹa-z'ː]+.*\/?$/.test(cols[1]) && cols.length >= 5;
          if (looksLikeIpa) {
            item = {
              word: cols[0],
              phonetic: cols[1].replace(/^\/|\/$/g, ""),
              old_meaning: cols[2] || "",
              new_meaning: cols[3] || "",
              mnemonic: cols[4] || "",
              tags: cols[5] || "",
            };
          } else {
            item = {
              word: cols[0],
              old_meaning: cols[1] || "",
              new_meaning: cols[2] || "",
              mnemonic: cols[3] || "",
              tags: cols[4] || "",
            };
          }
        }
      }
    } else if (line.includes("→") || line.includes("->")) {
      item = parseArrowLine(line);
    }

    if (item && item.word && (item.old_meaning || item.new_meaning)) {
      item.tags = mergeTagsStr(item.tags || "", defaultTags);
      cards.push(item);
    }
  }
  return cards;
}

function updateBatchPreview() {
  const raw = $("batchPasteInput").value;
  const defTags = $("batchDefaultTagsInput").value.trim();
  const cards = parseBatchLines(raw, defTags);
  state.parsedBatch = cards;

  const wrap = $("batchPreviewWrap");
  const btn = $("submitBatchBtn");
  btn.textContent = `导入 ${cards.length} 张微卡片`;
  btn.disabled = cards.length === 0;

  if (!cards.length) {
    wrap.classList.add("hidden");
    return;
  }

  wrap.classList.remove("hidden");
  $("batchPreviewCount").textContent = `已识别 ${cards.length} 张有效微卡片（保存时自动补全音标）：`;
  $("batchPreviewList").innerHTML = cards
    .slice(0, 12)
    .map(
      (c) => `
      <div class="batch-preview-item">
        <strong>${escapeHtml(c.word)}</strong>：
        ${escapeHtml(c.old_meaning || "—")} → <b>${escapeHtml(c.new_meaning || "—")}</b>
        ${c.mnemonic ? `<span class="muted"> · 类比：${escapeHtml(c.mnemonic)}</span>` : ""}
        ${c.tags ? `<span class="muted"> [${escapeHtml(c.tags)}]</span>` : ""}
      </div>
    `
    )
    .join("") +
    (cards.length > 12 ? `<div class="batch-preview-item muted">... 还有 ${cards.length - 12} 张</div>` : "");
}

function openBatchModal() {
  $("batchPasteInput").value = "";
  $("batchDefaultTagsInput").value = "";
  updateBatchPreview();
  $("batchModal").classList.remove("hidden");
  setTimeout(() => $("batchPasteInput").focus(), 40);
}

function closeBatchModal() {
  $("batchModal").classList.add("hidden");
}

async function submitBatchImport() {
  if (!state.parsedBatch.length) return;
  const btn = $("submitBatchBtn");
  btn.disabled = true;
  btn.textContent = "正在导入...";
  try {
    const duplicateMode = $("batchDuplicateSelect").value;
    const res = await apiFetch("/api/cards/batch", {
      method: "POST",
      body: JSON.stringify({ cards: state.parsedBatch, duplicateMode }),
    });
    closeBatchModal();
    showToast(`批量完成：新增 ${res.inserted} 张，更新 ${res.updated} 张，跳过 ${res.skipped} 张`);
    await refreshCards();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  } finally {
    updateBatchPreview();
  }
}

/* ==================== Bulk Library Actions ==================== */
async function runBulkAction(action, extraTag = "") {
  const ids = Array.from(state.selectedIds);
  if (!ids.length) {
    showToast("请先勾选至少一张微卡片");
    return;
  }
  try {
    const res = await apiFetch("/api/cards/bulk", {
      method: "POST",
      body: JSON.stringify({ ids, action, tag: extraTag }),
    });
    if (action === "delete") {
      state.selectedIds.clear();
      showToast(`已删除 ${res.affected} 张微卡片`);
    } else if (action === "reset_due") {
      showToast(`已将 ${res.affected} 张卡片设为今日待复习`);
    } else if (action === "add_tag") {
      showToast(`已为 ${res.affected} 张卡片补充标签`);
    }
    await refreshCards();
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") showToast(err.message);
  }
}

/* ==================== Health, Settings & Backup ==================== */
async function checkHealth() {
  try {
    const h = await apiFetch("/api/health");
    state.health = h;
    const zhBanner = $("zhStatusBanner");
    if (h.seeding) {
      zhBanner.textContent = "首次启动正在将词库快速导入数据库，请稍候数秒后重新查询...";
      zhBanner.classList.remove("hidden");
      setTimeout(checkHealth, 2500);
    } else if (!h.zhReady) {
      zhBanner.textContent = "提示：汉语词库暂未就绪，请检查 data/seed_zh*.jsonl.gz 或查看日志。";
      zhBanner.classList.remove("hidden");
    } else {
      zhBanner.classList.add("hidden");
    }

    const dbLabel = h.dbBackend === "postgres" ? "DeployVera PostgreSQL" : "本地 SQLite (开发模式)";
    $("authSettingsSection").classList.toggle("hidden", !h.authRequired);
    $("systemStatusBox").innerHTML = `
      <div><strong>数据库引擎：</strong>${escapeHtml(dbLabel)}${h.seeding ? "（后台初始化导入中...）" : ""}</div>
      <div><strong>英语/双语词库：</strong>${h.enReady ? `已就绪（${h.enCount.toLocaleString()} 条）` : "后台导入中"}</div>
      <div><strong>汉语词典：</strong>${h.zhReady ? `已就绪（${h.zhCount.toLocaleString()} 条）` : "后台导入中"}</div>
      <div><strong>发音引擎：</strong>${escapeHtml(h.ttsEngine || "edge-tts")}（支持慢速）+ Web Speech 兜底</div>
      <div><strong>访问密码保护：</strong>${h.authRequired ? "已开启 (APP_PASSWORD)" : "未开启（公开免密）"}</div>
    `;
  } catch {
    // ignore
  }
}

async function handleImportJson(file) {
  if (!file) return;
  try {
    const text = await file.text();
    const parsed = JSON.parse(text);
    const cards = Array.isArray(parsed) ? parsed : parsed.cards;
    if (!Array.isArray(cards)) {
      showToast("JSON 文件缺少 cards 数组");
      return;
    }
    const mode = $("importReplaceCheck").checked ? "replace" : "merge";
    const res = await apiFetch("/api/import", {
      method: "POST",
      body: JSON.stringify({ cards, mode }),
    });
    showToast(`导入成功：新增 ${res.inserted} 条，更新 ${res.updated} 条`);
    await refreshCards();
  } catch (err) {
    showToast(`导入失败：${err.message}`);
  } finally {
    $("importJsonInput").value = "";
  }
}

/* ==================== Event Wiring ==================== */
function bindEvents() {
  initPreferences();
  renderRecentEn();

  $("fontSizeBtn").addEventListener("click", () => {
    const curr = Number(localStorage.getItem("mydict_junior_font") || "0");
    applyFontMode((curr + 1) % FONT_MODES.length);
  });
  $("themeToggleBtn").addEventListener("click", toggleTheme);
  $("brandHomeBtn").addEventListener("click", () => switchView("nav"));

  $("tabBtnNav").addEventListener("click", () => switchView("nav"));
  $("tabBtnEn").addEventListener("click", () => switchView("en"));
  $("tabBtnZh").addEventListener("click", () => switchView("zh"));
  $("tabBtnCards").addEventListener("click", () => switchView("cards"));

  // Curriculum Navigator clicks
  $("navStageBar")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-nav-stage]");
    if (btn && btn.dataset.navStage !== state.navStage) {
      state.navStage = btn.dataset.navStage;
      state.unitSubTab = "words";
      state.wordFilter = "all";
      renderCurriculum();
    }
  });

  $("gradeBar")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-grade-id]");
    if (!btn) return;
    const stage = state.navStage === "senior" ? "senior" : "junior";
    const gradeId = btn.dataset.gradeId;
    setStageGradeId(stage, gradeId);
    if (gradeId !== "all") {
      const units = getStageUnits(stage);
      const firstInGrade = units.find((u) => u.gradeId === gradeId);
      if (firstInGrade) {
        const curr = units.find((u) => u.id === getStageUnitId(stage));
        if (!curr || curr.gradeId !== gradeId) {
          setStageUnitId(stage, firstInGrade.id);
          state.unitSubTab = "words";
          state.wordFilter = "all";
        }
      }
    }
    renderCurriculum();
  });

  $("curriculumFindInput")?.addEventListener("input", (e) => {
    state.curriculumFindQuery = e.target.value;
    renderCurriculumFindResults(state.curriculum);
  });

  $("curriculumFindResults")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-find-unit]");
    if (!btn) return;
    const resolved = findUnitAcrossStages(btn.dataset.findUnit, btn.dataset.findStage || "");
    if (!resolved) return;
    state.navStage = resolved.stage;
    setStageUnitId(resolved.stage, resolved.unit.id);
    if (getStageGradeId(resolved.stage) !== "all" && resolved.unit.gradeId) {
      setStageGradeId(resolved.stage, resolved.unit.gradeId);
    }
    state.unitSubTab = "words";
    state.wordFilter = "all";
    renderCurriculum();
  });

  $("unitRail").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-unit-id]");
    if (btn) {
      const stage = state.navStage === "senior" ? "senior" : "junior";
      setStageUnitId(stage, btn.dataset.unitId);
      state.unitSubTab = "words";
      state.wordFilter = "all";
      renderCurriculum();
    }
  });

  $("unitStage").addEventListener("click", (e) => {
    if (e.target.closest("[data-back-junior]")) {
      state.navStage = "junior";
      renderCurriculum();
      return;
    }
    if (e.target.closest("[data-back-phonetics]")) {
      state.navStage = "phonetics";
      renderCurriculum();
      return;
    }
    const wordViewBtn = e.target.closest("[data-word-view]");
    if (wordViewBtn) {
      state.wordViewMode = wordViewBtn.dataset.wordView;
      renderCurriculum();
      return;
    }
    const wordFilterBtn = e.target.closest("[data-word-filter]");
    if (wordFilterBtn) {
      state.wordFilter = wordFilterBtn.dataset.wordFilter;
      renderCurriculum();
      return;
    }
    const gotoBtn = e.target.closest("[data-goto-unit]");
    if (gotoBtn) {
      const stage = state.navStage === "senior" ? "senior" : "junior";
      const target = getStageUnits(stage).find((u) => u.id === gotoBtn.dataset.gotoUnit);
      if (target) {
        setStageUnitId(stage, target.id);
        if (getStageGradeId(stage) !== "all" && target.gradeId) {
          setStageGradeId(stage, target.gradeId);
        }
        state.unitSubTab = "words";
        state.wordFilter = "all";
        renderCurriculum();
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
      return;
    }
    const subBtn = e.target.closest("[data-unit-sub]");
    if (subBtn) {
      state.unitSubTab = subBtn.dataset.unitSub;
      renderCurriculum();
      return;
    }
    const speak = e.target.closest("[data-speak-word]");
    if (speak) {
      speakText(speak.dataset.speakWord, speak.dataset.accent, speak.dataset.speed || "normal");
      return;
    }
    const lookup = e.target.closest("[data-lookup-word]");
    if (lookup) {
      switchView("en");
      searchEn(lookup.dataset.lookupWord);
      return;
    }
    const mk = e.target.closest("[data-unit-make-card]");
    if (mk) {
      const unit = getCurrentStageUnit();
      const wObj = unit?.words?.find((x) => x.word.toLowerCase() === mk.dataset.unitMakeCard.toLowerCase());
      const existing = state.cards.find((c) => c.word.toLowerCase() === mk.dataset.unitMakeCard.toLowerCase());
      if (existing) openCardModal(existing);
      else if (wObj) openCardModal(wObj);
      return;
    }
    const qBtn = e.target.closest("[data-quiz-idx]");
    if (qBtn) {
      const unit = getCurrentStageUnit();
      if (!unit) return;
      const qIdx = Number(qBtn.dataset.quizIdx);
      const optIdx = Number(qBtn.dataset.optIdx);
      state.quizResults[`${unit.id}_${qIdx}`] = optIdx;
      renderCurriculum();
      return;
    }
    if (e.target.closest("#unitBatchSaveBtn")) {
      const unit = getCurrentStageUnit();
      if (unit) saveWholeUnitCards(unit);
      return;
    }
    if (e.target.closest("#toggleUnitDoneBtn")) {
      const unit = getCurrentStageUnit();
      if (!unit) return;
      if (state.doneUnits.has(unit.id)) state.doneUnits.delete(unit.id);
      else state.doneUnits.add(unit.id);
      saveDoneUnits();
      renderCurriculum();
    }
  });

  // English search
  $("enSearchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    searchEn($("enSearchInput").value);
  });
  $("enSearchInput").addEventListener("input", (e) => {
    const val = e.target.value;
    $("enClearBtn").classList.toggle("hidden", !val.trim());
    clearTimeout(state.suggestTimer);
    state.suggestTimer = setTimeout(() => fetchSuggestions(val), 180);
  });
  $("enSearchInput").addEventListener("keydown", (e) => {
    const items = $("enSuggestList").querySelectorAll(".suggest-item");
    if (!items.length || $("enSuggestList").classList.contains("hidden")) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      state.suggestIdx = (state.suggestIdx + 1) % items.length;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      state.suggestIdx = (state.suggestIdx - 1 + items.length) % items.length;
    } else if (e.key === "Escape") {
      $("enSuggestList").classList.add("hidden");
      return;
    } else if (e.key === "Enter" && state.suggestIdx >= 0) {
      e.preventDefault();
      searchEn(items[state.suggestIdx].dataset.suggestWord);
      return;
    } else {
      return;
    }
    items.forEach((el, idx) => el.classList.toggle("active", idx === state.suggestIdx));
  });
  $("enClearBtn").addEventListener("click", () => {
    searchEn("");
    $("enSearchInput").focus();
  });
  $("enSuggestList").addEventListener("click", (e) => {
    const item = e.target.closest("[data-suggest-word]");
    if (item) searchEn(item.dataset.suggestWord);
  });
  $("enSampleChips").addEventListener("click", (e) => {
    const chip = e.target.closest("[data-q]");
    if (chip) searchEn(chip.dataset.q);
  });
  $("enRecentChips").addEventListener("click", (e) => {
    const chip = e.target.closest("[data-recent-en]");
    if (chip) searchEn(chip.dataset.recentEn);
  });

  // Chinese search
  $("zhSearchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    searchZh($("zhSearchInput").value);
  });
  $("zhSearchInput").addEventListener("input", (e) => {
    $("zhClearBtn").classList.toggle("hidden", !e.target.value.trim());
  });
  $("zhClearBtn").addEventListener("click", () => {
    searchZh("");
    $("zhSearchInput").focus();
  });
  $("zhSampleChips").addEventListener("click", (e) => {
    const chip = e.target.closest("[data-q]");
    if (chip) searchZh(chip.dataset.q);
  });

  // Result clicks delegation (EN & ZH)
  $("enResultArea").addEventListener("click", (e) => {
    const jumpUnit = e.target.closest("[data-jump-unit]");
    if (jumpUnit) {
      const resolved = findUnitAcrossStages(jumpUnit.dataset.jumpUnit, jumpUnit.dataset.jumpStage || "");
      const targetStage = resolved?.stage || (jumpUnit.dataset.jumpStage === "senior" ? "senior" : "junior");
      state.navStage = targetStage;
      setStageUnitId(targetStage, jumpUnit.dataset.jumpUnit);
      if (resolved?.unit && getStageGradeId(targetStage) !== "all" && resolved.unit.gradeId) {
        setStageGradeId(targetStage, resolved.unit.gradeId);
      }
      state.unitSubTab = "words";
      state.wordFilter = "all";
      switchView("nav");
      renderCurriculum();
      return;
    }
    const tab = e.target.closest("[data-en-tab]");
    if (tab) {
      state.enActiveSourceIdx = Number(tab.dataset.enTab);
      renderEnResult();
      return;
    }
    const jump = e.target.closest("[data-jump-en]");
    if (jump) {
      searchEn(jump.dataset.jumpEn);
      return;
    }
    const speak = e.target.closest("[data-speak-word]");
    if (speak) {
      speakText(speak.dataset.speakWord, speak.dataset.accent, speak.dataset.speed || "normal");
      return;
    }
    const defLink = e.target.closest(".dict-html a");
    if (defLink) {
      e.preventDefault();
      searchEn(defLink.textContent.trim());
      return;
    }
    if (e.target.closest("#openMakeCardBtn")) {
      const existing = state.enData?.existingCard;
      if (existing) {
        openCardModal(existing);
      } else {
        const first = state.enData?.exactGroups?.[0]?.entries?.[0];
        const ph = state.enData?.exactGroups?.flatMap((g) => g.entries).find((x) => x.phonetic)?.phonetic || "";
        openCardModal({
          word: first?.display_word || state.enData?.query || "",
          phonetic: ph,
        });
      }
    }
  });

  $("zhResultArea").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-zh-tab]");
    if (tab) {
      state.zhActiveSourceIdx = Number(tab.dataset.zhTab);
      renderZhResult();
      return;
    }
    const jump = e.target.closest("[data-jump-zh]");
    if (jump) {
      searchZh(jump.dataset.jumpZh);
      return;
    }
    const speak = e.target.closest("[data-speak-word]");
    if (speak) {
      speakText(speak.dataset.speakWord, speak.dataset.accent);
      return;
    }
    const defLink = e.target.closest(".dict-html a");
    if (defLink) {
      e.preventDefault();
      searchZh(defLink.textContent.trim());
    }
  });

  // Cards View
  $("subReviewBtn").addEventListener("click", () => {
    state.cardsSub = "review";
    $("subReviewBtn").classList.add("active");
    $("subListBtn").classList.remove("active");
    $("cardsReviewPane").classList.remove("hidden");
    $("cardsListPane").classList.add("hidden");
  });
  $("subListBtn").addEventListener("click", () => {
    state.cardsSub = "list";
    $("subListBtn").classList.add("active");
    $("subReviewBtn").classList.remove("active");
    $("cardsListPane").classList.remove("hidden");
    $("cardsReviewPane").classList.add("hidden");
  });
  $("newCardBtn").addEventListener("click", () => openCardModal({}));
  $("batchImportBtn").addEventListener("click", openBatchModal);

  $("toggleBulkModeBtn").addEventListener("click", () => {
    state.bulkMode = !state.bulkMode;
    if (!state.bulkMode) state.selectedIds.clear();
    renderSummaryBar();
    renderCardsGrid();
  });
  $("bulkSelectAllBtn").addEventListener("click", () => {
    const allSelected = state.cards.length > 0 && state.cards.every((c) => state.selectedIds.has(c.id));
    if (allSelected) state.selectedIds.clear();
    else state.cards.forEach((c) => state.selectedIds.add(c.id));
    renderSummaryBar();
    renderCardsGrid();
  });
  $("bulkTagBtn").addEventListener("click", () => {
    if (!state.selectedIds.size) return showToast("请先勾选微卡片");
    const tag = prompt("请输入要批量添加的标签（多个可用逗号分隔）：");
    if (tag && tag.trim()) runBulkAction("add_tag", tag.trim());
  });
  $("bulkResetDueBtn").addEventListener("click", () => {
    if (!state.selectedIds.size) return showToast("请先勾选微卡片");
    runBulkAction("reset_due");
  });
  $("bulkDeleteBtn").addEventListener("click", () => {
    if (!state.selectedIds.size) return showToast("请先勾选微卡片");
    if (confirm(`确定永久删除选中的 ${state.selectedIds.size} 张微卡片吗？`)) {
      runBulkAction("delete");
    }
  });

  $("reviewTagBar").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-review-tag]");
    if (btn) {
      state.reviewTag = btn.dataset.reviewTag;
      state.reviewFlipped = false;
      refreshCards();
    }
  });

  $("reviewStage").addEventListener("click", (e) => {
    if (e.target.closest("#emptyGoNavBtn")) return switchView("nav");
    if (e.target.closest("#emptyGoListBtn")) return $("subListBtn").click();
    const speak = e.target.closest("[data-speak-word]");
    if (speak) {
      e.stopPropagation();
      speakText(speak.dataset.speakWord, speak.dataset.accent, speak.dataset.speed || "normal");
      return;
    }
    const editBtn = e.target.closest("[data-edit-card]");
    if (editBtn) {
      e.stopPropagation();
      const card = state.dueCards.find((c) => c.id === Number(editBtn.dataset.editCard));
      if (card) openCardModal(card);
      return;
    }
    const rateBtn = e.target.closest("[data-rate]");
    if (rateBtn) {
      submitReview(Number(rateBtn.dataset.id), rateBtn.dataset.rate);
      return;
    }
    const flip = e.target.closest("#flipCardEl");
    if (flip) {
      state.reviewFlipped = !state.reviewFlipped;
      flip.classList.toggle("flipped", state.reviewFlipped);
    }
  });

  $("cardSearchInput").addEventListener("input", () => refreshCards());
  $("cardStatusSelect").addEventListener("change", () => refreshCards());
  $("cardTagSelect").addEventListener("change", () => refreshCards());
  $("cardsGrid").addEventListener("click", async (e) => {
    const chk = e.target.closest("[data-check-card]");
    if (chk) {
      const id = Number(chk.dataset.checkCard);
      if (chk.checked) state.selectedIds.add(id);
      else state.selectedIds.delete(id);
      renderSummaryBar();
      chk.closest(".card-tile")?.classList.toggle("selected", chk.checked);
      return;
    }
    const speak = e.target.closest("[data-speak-word]");
    if (speak) return speakText(speak.dataset.speakWord, speak.dataset.accent);
    const editBtn = e.target.closest("[data-edit-card]");
    if (editBtn) {
      const card = state.cards.find((c) => c.id === Number(editBtn.dataset.editCard));
      if (card) openCardModal(card);
      return;
    }
    const delBtn = e.target.closest("[data-delete-card]");
    if (delBtn) {
      const id = Number(delBtn.dataset.deleteCard);
      if (!confirm("确定删除这张微卡片吗？")) return;
      try {
        await apiFetch(`/api/cards/${id}`, { method: "DELETE" });
        showToast("已删除微卡片");
        await refreshCards();
      } catch (err) {
        showToast(err.message);
      }
    }
  });

  $("closeCardModalBtn").addEventListener("click", closeCardModal);
  $("cancelCardBtn").addEventListener("click", closeCardModal);
  $("cardForm").addEventListener("submit", saveCardForm);
  $("fillOldFromRefBtn").addEventListener("click", () => {
    if (state.dictRefOld) {
      $("cardOldInput").value = state.dictRefOld;
      $("cardNewInput").focus();
    }
  });
  $("fillExFromRefBtn").addEventListener("click", () => {
    if (state.dictRefExample) $("cardExampleInput").value = state.dictRefExample;
  });
  $("quickTagsWrap").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-tag]");
    if (!btn) return;
    const tag = btn.dataset.tag;
    const curr = $("cardTagsInput").value.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
    $("cardTagsInput").value = curr.includes(tag)
      ? curr.filter((x) => x !== tag).join(", ")
      : [...curr, tag].join(", ");
  });

  $("closeBatchModalBtn").addEventListener("click", closeBatchModal);
  $("cancelBatchBtn").addEventListener("click", closeBatchModal);
  $("batchPasteInput").addEventListener("input", updateBatchPreview);
  $("batchDefaultTagsInput").addEventListener("input", updateBatchPreview);
  $("submitBatchBtn").addEventListener("click", submitBatchImport);

  $("settingsBtn").addEventListener("click", () => {
    checkHealth();
    $("settingsModal").classList.remove("hidden");
  });
  $("closeSettingsBtn").addEventListener("click", () => $("settingsModal").classList.add("hidden"));
  $("exportJsonBtn").addEventListener("click", () => {
    window.location.href = "/api/export";
  });
  $("exportMdBtn").addEventListener("click", () => {
    window.location.href = "/api/export?format=md";
  });
  $("importJsonInput").addEventListener("change", (e) => handleImportJson(e.target.files?.[0]));
  $("logoutBtn").addEventListener("click", async () => {
    await apiFetch("/api/auth", { method: "POST", body: JSON.stringify({ action: "logout" }) });
    $("settingsModal").classList.add("hidden");
    $("authOverlay").classList.remove("hidden");
  });

  $("authForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("authErrorMsg").classList.add("hidden");
    try {
      await apiFetch("/api/auth", {
        method: "POST",
        body: JSON.stringify({ password: $("authPasswordInput").value }),
      });
      $("authPasswordInput").value = "";
      $("authOverlay").classList.add("hidden");
      await bootstrap();
    } catch (err) {
      $("authErrorMsg").textContent = err.message;
      $("authErrorMsg").classList.remove("hidden");
    }
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-card")) {
      $("enSuggestList").classList.add("hidden");
    }
  });

  document.addEventListener("keydown", (e) => {
    if (state.view !== "cards" || state.cardsSub !== "review") return;
    if (
      !$("cardModal").classList.contains("hidden") ||
      !$("batchModal").classList.contains("hidden") ||
      !$("settingsModal").classList.contains("hidden")
    ) {
      return;
    }
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
    if (!state.dueCards.length) return;

    const card = state.dueCards[0];
    if (e.code === "Space") {
      e.preventDefault();
      state.reviewFlipped = !state.reviewFlipped;
      $("flipCardEl")?.classList.toggle("flipped", state.reviewFlipped);
    } else if (e.key === "1") submitReview(card.id, "again");
    else if (e.key === "2") submitReview(card.id, "hard");
    else if (e.key === "3") submitReview(card.id, "good");
  });
}

async function bootstrap() {
  try {
    const authStatus = await apiFetch("/api/auth");
    if (authStatus.authRequired && !authStatus.authenticated) {
      $("authOverlay").classList.remove("hidden");
      return;
    }
    await Promise.all([loadCurriculum(), checkHealth(), refreshCards()]);

    const params = new URLSearchParams(window.location.search);
    const hash = (window.location.hash || "").replace(/^#/, "").toLowerCase();
    const initialQ = (params.get("q") || "").trim();
    const initialView = params.get("view") || (["nav", "en", "zh", "cards"].includes(hash) ? hash : initialQ ? "en" : "nav");

    if (initialView === "zh") {
      switchView("zh", false);
      if (initialQ) await searchZh(initialQ);
    } else if (initialView === "cards") {
      switchView("cards", false);
    } else if (initialView === "en" || initialQ) {
      switchView("en", false);
      if (initialQ) await searchEn(initialQ);
    } else {
      switchView("nav", false);
    }
  } catch (err) {
    if (err.message !== "AUTH_REQUIRED") console.error(err);
  }
}

bindEvents();
bootstrap();
