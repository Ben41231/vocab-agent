const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

async function api(path, opts) {
  const res = await fetch(path, opts);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

// ---------------- Tabs ----------------

$$(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    $$(".tab-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    $$(".panel").forEach((p) => p.classList.remove("active"));
    $(`#panel-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "words") loadWords();
    if (btn.dataset.tab === "quiz") loadQuiz();
    if (btn.dataset.tab === "games") ensureGameLoaded();
  });
});

// ---------------- Dashboard ----------------

function heatmapColor(count, goal, quizDone) {
  let hex = "var(--gridline)";
  if (count >= goal || quizDone) hex = "var(--seq-600)";
  else if (count >= 7) hex = "var(--seq-450)";
  else if (count >= 4) hex = "var(--seq-350)";
  else if (count >= 1) hex = "var(--seq-250)";
  return hex;
}

async function loadDashboard() {
  const stats = await api("/api/stats");
  $("#streakPill").textContent = `🔥 ${stats.streak}`;
  $("#statToday").textContent = stats.words_today;
  $("#statStreak").textContent = stats.streak;
  $("#statTotal").textContent = stats.total_words;
  $("#goalText").textContent = `${stats.words_today} / ${stats.goal}`;
  $("#goalFill").style.width = `${Math.min(100, (stats.words_today / stats.goal) * 100)}%`;

  const heatmap = $("#heatmap");
  heatmap.innerHTML = "";
  const days = 90;
  const today = new Date();
  for (let i = days - 1; i >= 0; i--) {
    const d = new Date(today);
    d.setDate(d.getDate() - i);
    const iso = d.toISOString().slice(0, 10);
    const rec = stats.activity[iso];
    const count = rec ? rec.words_added : 0;
    const quizDone = rec ? !!rec.quiz_completed : false;
    const cell = document.createElement("div");
    cell.className = "cell" + (quizDone ? " quiz-done" : "");
    cell.style.background = heatmapColor(count, stats.goal, quizDone);
    cell.title = `${iso}: ${count} word(s)${quizDone ? ", quiz done" : ""}`;
    heatmap.appendChild(cell);
  }
  return stats;
}

// ---------------- Words ----------------

let searchDebounce;
$("#searchInput").addEventListener("input", () => {
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(() => loadWords($("#searchInput").value), 200);
});

async function loadWords(search) {
  const list = $("#wordList");
  const words = await api(`/api/words${search ? `?search=${encodeURIComponent(search)}` : ""}`);
  if (!words.length) {
    list.innerHTML = `<div class="empty-state">No words yet. Highlight something and press your hotkey!</div>`;
    return;
  }
  list.innerHTML = words
    .map(
      (w) => `
    <div class="word-item">
      <div class="word-head">
        <span class="word">${escapeHtml(w.word)}</span>
        <span class="pos">${escapeHtml(w.part_of_speech || "")}</span>
        <span class="translation">${escapeHtml(w.translation_de || "")}</span>
      </div>
      <div class="definition">${escapeHtml(w.definition || "")}</div>
      ${w.example_sentence ? `<div class="example">“${escapeHtml(w.example_sentence)}”</div>` : ""}
    </div>`
    )
    .join("");
}

function escapeHtml(str) {
  return (str || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ---------------- Quiz ----------------

let quizWords = [];
let quizIndex = 0;

async function loadQuiz() {
  const card = $("#quizCard");
  card.innerHTML = `<div class="empty-state">Loading quiz…</div>`;
  try {
    const data = await api("/api/quiz");
    quizWords = data.words;
    quizIndex = 0;
    renderQuizStep();
  } catch (e) {
    card.innerHTML = `<div class="empty-state">${escapeHtml(e.message)}</div>`;
  }
}

function renderQuizStep() {
  const card = $("#quizCard");
  if (quizIndex >= quizWords.length) {
    card.innerHTML = `
      <div class="empty-state">
        🎉 Quiz complete! Great work.<br/><br/>
        <button class="primary" id="finishQuizBtn">Finish & update streak</button>
      </div>`;
    $("#finishQuizBtn").addEventListener("click", async () => {
      await api("/api/quiz/complete", { method: "POST" });
      await loadDashboard();
      card.innerHTML = `<div class="empty-state">✅ Streak updated. See you tomorrow!</div>`;
    });
    return;
  }
  const w = quizWords[quizIndex];
  card.innerHTML = `
    <div class="quiz-progress">Word ${quizIndex + 1} of ${quizWords.length}</div>
    <div class="quiz-word">${escapeHtml(w.word)}</div>
    <div class="quiz-hint">${escapeHtml(w.part_of_speech || "")} · ${escapeHtml(w.definition || "")} · ${escapeHtml(w.translation_de || "")}</div>
    <textarea class="quiz-input" id="quizSentence" placeholder="Write a sentence using this word…"></textarea>
    <div id="quizFeedback"></div>
    <div class="quiz-actions">
      <button class="secondary" id="quizSkipBtn">Skip</button>
      <button class="primary" id="quizSubmitBtn">Submit</button>
    </div>`;

  $("#quizSubmitBtn").addEventListener("click", async () => {
    const sentence = $("#quizSentence").value;
    const result = await api("/api/quiz/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ word_id: w.id, sentence }),
    });
    const fb = $("#quizFeedback");
    fb.innerHTML = `<div class="feedback ${result.passed ? "pass" : "fail"}">${result.passed ? "✅" : "⚠️"} ${escapeHtml(result.feedback)}</div>`;
    $("#quizSubmitBtn").textContent = "Next";
    $("#quizSubmitBtn").onclick = () => {
      quizIndex++;
      renderQuizStep();
    };
  });

  $("#quizSkipBtn").addEventListener("click", () => {
    quizIndex++;
    renderQuizStep();
  });
}

// ---------------- Games ----------------

$$(".game-tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    $$(".game-tab-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    $$(".game-panel").forEach((p) => p.classList.remove("active"));
    $(`#game-${btn.dataset.game}`).classList.add("active");
    loadGame(btn.dataset.game);
  });
});

let gamesLoadedOnce = false;
function ensureGameLoaded() {
  if (!gamesLoadedOnce) {
    gamesLoadedOnce = true;
    loadGame("flashcards");
  }
}

function loadGame(name) {
  if (name === "flashcards") loadFlashcards();
  if (name === "wordle") loadWordle();
  if (name === "connections") loadConnections();
}

// Flashcards
let flashcards = [];
let flashIndex = 0;

async function loadFlashcards() {
  const el = $("#game-flashcards");
  el.innerHTML = `<div class="empty-state">Loading…</div>`;
  flashcards = await api("/api/games/flashcards");
  flashIndex = 0;
  if (!flashcards.length) {
    el.innerHTML = `<div class="empty-state">Add some words first!</div>`;
    return;
  }
  renderFlashcard();
}

function renderFlashcard() {
  const el = $("#game-flashcards");
  const w = flashcards[flashIndex];
  el.innerHTML = `
    <div class="hint-text">Card ${flashIndex + 1} of ${flashcards.length} — tap to flip</div>
    <div class="flashcard-wrap">
      <div class="flashcard" id="flashcardEl">
        <div class="face front"><div class="big-word">${escapeHtml(w.word)}</div></div>
        <div class="face back">
          <div class="pos">${escapeHtml(w.part_of_speech || "")}</div>
          <div class="translation">${escapeHtml(w.translation_de || "")}</div>
          <div class="definition">${escapeHtml(w.definition || "")}</div>
        </div>
      </div>
    </div>
    <div class="flash-nav">
      <button class="secondary" id="flashPrev">◀ Prev</button>
      <button class="secondary" id="flashNext">Next ▶</button>
    </div>`;

  $("#flashcardEl").addEventListener("click", (e) => e.currentTarget.classList.toggle("flipped"));
  $("#flashPrev").addEventListener("click", () => {
    flashIndex = (flashIndex - 1 + flashcards.length) % flashcards.length;
    renderFlashcard();
  });
  $("#flashNext").addEventListener("click", () => {
    flashIndex = (flashIndex + 1) % flashcards.length;
    renderFlashcard();
  });
}

// Wordle
let wordlePuzzleId = null;
let wordleLength = 5;
let wordleRows = [];

async function loadWordle() {
  const el = $("#game-wordle");
  el.innerHTML = `<div class="empty-state">Loading…</div>`;
  try {
    const data = await api("/api/games/wordle/new");
    wordlePuzzleId = data.puzzle_id;
    wordleLength = data.length;
    wordleRows = [];
    renderWordle();
  } catch (e) {
    el.innerHTML = `<div class="empty-state">${escapeHtml(e.message)}</div>`;
  }
}

function renderWordle(reveal, message) {
  const el = $("#game-wordle");
  const rowsHtml = wordleRows
    .map(
      (row) =>
        `<div class="wordle-row">${row.feedback
          .map((f, i) => `<div class="wordle-tile ${f}">${row.guess[i]}</div>`)
          .join("")}</div>`
    )
    .join("");
  el.innerHTML = `
    <div class="hint-text">Guess the ${wordleLength}-letter word from your list (6 tries)</div>
    <div class="wordle-grid">${rowsHtml}</div>
    ${
      !reveal
        ? `<div class="wordle-input-row">
             <input type="text" id="wordleGuessInput" maxlength="${wordleLength}" />
             <button class="primary" id="wordleGuessBtn">Guess</button>
           </div>`
        : `<div class="empty-state">${message}<br/><button class="primary" id="wordleNewBtn">Play again</button></div>`
    }`;

  if (!reveal) {
    $("#wordleGuessBtn").addEventListener("click", submitWordleGuess);
    $("#wordleGuessInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") submitWordleGuess();
    });
  } else {
    $("#wordleNewBtn").addEventListener("click", loadWordle);
  }
}

async function submitWordleGuess() {
  const input = $("#wordleGuessInput");
  const guess = input.value.trim();
  if (guess.length !== wordleLength) return;
  const result = await api("/api/games/wordle/guess", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ puzzle_id: wordlePuzzleId, guess }),
  });
  if (result.error) return;
  wordleRows.push({ guess: guess.toUpperCase(), feedback: result.feedback });
  if (result.won) {
    renderWordle(true, `🎉 You got it — <b>${escapeHtml(result.reveal.word)}</b>: ${escapeHtml(result.reveal.definition || "")}`);
  } else if (result.reveal) {
    renderWordle(true, `Out of tries. The word was <b>${escapeHtml(result.reveal.word)}</b>: ${escapeHtml(result.reveal.definition || "")}`);
  } else {
    renderWordle();
  }
}

// Connections
let connPuzzleId = null;
let connSelected = [];
let connSolved = [];
const connColors = ["var(--blue)", "var(--orange)", "var(--aqua)", "var(--yellow)"];

async function loadConnections() {
  const el = $("#game-connections");
  el.innerHTML = `<div class="empty-state">Loading…</div>`;
  try {
    const data = await api("/api/games/connections/new");
    connPuzzleId = data.puzzle_id;
    connSelected = [];
    connSolved = [];
    renderConnections(data.tiles);
  } catch (e) {
    el.innerHTML = `<div class="empty-state">${escapeHtml(e.message)}</div>`;
  }
}

function renderConnections(tiles) {
  const el = $("#game-connections");
  const solvedHtml = connSolved
    .map((s, i) => `<div class="connections-solved-row" style="background:${connColors[i % 4]}">${escapeHtml(s.label)}: ${s.words.map(escapeHtml).join(", ")}</div>`)
    .join("");
  const remaining = tiles.filter((t) => !connSolved.some((s) => s.ids.includes(t.id)));
  el.innerHTML = `
    <div class="hint-text">Find groups of 4 related words (by grammar type)</div>
    ${solvedHtml}
    <div class="connections-grid">
      ${remaining
        .map(
          (t) => `<div class="connections-tile ${connSelected.includes(t.id) ? "selected" : ""}" data-id="${t.id}">${escapeHtml(t.word)}</div>`
        )
        .join("")}
    </div>
    <div style="text-align:center;">
      <button class="primary" id="connSubmitBtn" ${connSelected.length !== 4 ? "disabled" : ""}>Submit group</button>
    </div>`;

  $$(".connections-tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      const id = parseInt(tile.dataset.id, 10);
      if (connSelected.includes(id)) {
        connSelected = connSelected.filter((x) => x !== id);
      } else if (connSelected.length < 4) {
        connSelected.push(id);
      }
      renderConnections(tiles);
    });
  });

  const submitBtn = $("#connSubmitBtn");
  if (submitBtn) {
    submitBtn.addEventListener("click", async () => {
      const result = await api("/api/games/connections/guess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ puzzle_id: connPuzzleId, word_ids: connSelected }),
      });
      if (result.correct) {
        const words = tiles.filter((t) => connSelected.includes(t.id)).map((t) => t.word);
        connSolved.push({ label: result.label, ids: connSelected, words });
        connSelected = [];
        renderConnections(tiles);
        if (result.done) {
          setTimeout(() => {
            $("#game-connections").innerHTML = `<div class="empty-state">🎉 Solved it! <button class="primary" id="connNewBtn">New puzzle</button></div>`;
            $("#connNewBtn").addEventListener("click", loadConnections);
          }, 600);
        }
      } else {
        connSelected = [];
        renderConnections(tiles);
      }
    });
  }
}

// ---------------- Init ----------------

loadDashboard();
setInterval(loadDashboard, 30000);
