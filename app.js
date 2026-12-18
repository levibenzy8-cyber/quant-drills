// quant-drills front end. Plain JS: no framework, no build step.
// Every rule lives in the Python server; this file only shows things and
// sends what you typed.

const $ = (sel) => document.querySelector(sel);

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail?.[0]?.msg || data.detail || res.statusText);
  return data;
}

// ---------------------------------------------------------------- markdown
// A tiny renderer for the content files: paragraphs, "- " bullets, **bold**, `code`.
function esc(s) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}
function inline(s) {
  return esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`(.+?)`/g, "<code>$1</code>");
}
function md(text) {
  return text.trim().split(/\n\s*\n/).map((block) => {
    const lines = block.split("\n");
    if (lines.every((l) => l.trim().startsWith("- "))) {
      return "<ul>" + lines.map((l) => `<li>${inline(l.trim().slice(2))}</li>`).join("") + "</ul>";
    }
    const bullets = lines.findIndex((l) => l.trim().startsWith("- "));
    if (bullets > 0 && lines.slice(bullets).every((l) => l.trim().startsWith("- "))) {
      return `<p>${inline(lines.slice(0, bullets).join(" "))}</p><ul>` +
        lines.slice(bullets).map((l) => `<li>${inline(l.trim().slice(2))}</li>`).join("") + "</ul>";
    }
    return `<p>${inline(lines.join(" "))}</p>`;
  }).join("");
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 3500);
}

// -------------------------------------------------------------------- tabs
let currentTab = "learn";
function showTab(name) {
  currentTab = name;
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach((s) => (s.hidden = s.id !== `tab-${name}`));
  ({ learn: loadLevels, problems: loadProblems, review: loadReview, race: () => {}, stats: loadStats }[name])();
}
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));

async function refreshHeader() {
  const s = await api("/api/stats");
  $("#day-streak").textContent = s.day_streak ? `🔥 ${s.day_streak}-day streak` : "Start a streak today";
  const badge = $("#review-badge");
  badge.hidden = !s.review_due;
  badge.textContent = s.review_due;
}

// ------------------------------------------------------------------- learn
let levelsCache = [];
async function loadLevels() {
  const { levels, unlock_streak } = await api("/api/levels");
  levelsCache = levels;
  const opts = levels.map((l) => `<option value="${l.number}">Level ${l.number}: ${esc(l.name)}</option>`).join("");
  $("#f-level").innerHTML = `<option value="">All levels</option>${opts}`;
  $("#levels").innerHTML = levels.map((l) => {
    const dots = Array.from({ length: unlock_streak }, (_, i) =>
      `<span class="dot ${Math.min(l.best_streak, unlock_streak) > i ? "on" : ""}"></span>`).join("");
    return `
    <div class="level ${l.unlocked ? "" : "locked"}">
      <div class="level-head">
        <div class="level-num">${l.unlocked ? l.number : "🔒"}</div>
        <h3>${esc(l.name)}</h3>
        <span class="progress">${l.solved}/${l.total} solved</span>
      </div>
      <div class="summary">${esc(l.summary)}</div>
      ${l.unlocked ? `
      <div class="actions">
        <button class="ghost" data-lesson="${l.number}">Read lesson</button>
        <button class="primary" data-start="${l.number}">Practice</button>
        <span class="progress">unlock streak</span><span class="dots" title="Best streak: ${l.best_streak} (now: ${l.streak})">${dots}</span>
      </div>
      <div class="lesson" id="lesson-${l.number}" hidden>${md(l.lesson)}</div>` :
      `<div class="actions"><span class="progress">Get ${unlock_streak} in a row in Level ${l.number - 1} to unlock.</span></div>`}
    </div>`;
  }).join("");
  document.querySelectorAll("[data-lesson]").forEach((b) => b.addEventListener("click", () => {
    const el = $(`#lesson-${b.dataset.lesson}`);
    el.hidden = !el.hidden;
    b.textContent = el.hidden ? "Read lesson" : "Hide lesson";
  }));
  document.querySelectorAll("[data-start]").forEach((b) =>
    b.addEventListener("click", () => pickAndOpen(Number(b.dataset.start))));
}

async function pickAndOpen(level) {
  const { id, why } = await api(`/api/pick${level ? `?level=${level}` : ""}`);
  if (why === "review") toast("Review first: you missed this one before.");
  openProblem(id, level);
}

// ---------------------------------------------------------------- problems
const STATUS_ICON = { solved: "✅", missed: "✖️", unsolved: "" };
async function loadProblems() {
  if (!levelsCache.length) await loadLevels();
  const params = new URLSearchParams();
  for (const [k, sel] of [["q", "#f-q"], ["level", "#f-level"], ["difficulty", "#f-diff"], ["status", "#f-status"]]) {
    if ($(sel).value) params.set(k, $(sel).value);
  }
  const { problems } = await api(`/api/problems?${params}`);
  $("#problem-rows").innerHTML = problems.map((p) => `
    <tr class="row ${p.locked ? "locked" : ""}" data-id="${p.id}" data-locked="${p.locked}">
      <td class="status">${p.locked ? "🔒" : STATUS_ICON[p.status]}${p.due ? " ⏰" : ""}</td>
      <td>${esc(p.title)}</td><td>${p.level}</td><td class="muted">${esc(p.topic)}</td>
      <td><span class="diff ${p.difficulty}">${p.difficulty}</span></td>
    </tr>`).join("") || `<tr><td colspan="5" class="muted">Nothing matches.</td></tr>`;
  document.querySelectorAll("#problem-rows tr.row").forEach((tr) => tr.addEventListener("click", () => {
    if (tr.dataset.locked === "true") return toast("Locked: finish the level before it first.");
    openProblem(tr.dataset.id);
  }));
}
let searchTimer;
$("#f-q").addEventListener("input", () => { clearTimeout(searchTimer); searchTimer = setTimeout(loadProblems, 200); });
["#f-level", "#f-diff", "#f-status"].forEach((s) => $(s).addEventListener("change", loadProblems));
$("#pick").addEventListener("click", () => pickAndOpen(Number($("#f-level").value) || null));

// ------------------------------------------------------------------ review
async function loadReview() {
  const { problems } = await api("/api/problems?status=review");
  $("#review-list").innerHTML = problems.length
    ? `<table class="list"><tbody>${problems.map((p) => `
        <tr class="row" data-id="${p.id}"><td>⏰</td><td>${esc(p.title)}</td>
        <td>Level ${p.level}</td><td><span class="diff ${p.difficulty}">${p.difficulty}</span></td></tr>`).join("")}
       </tbody></table>`
    : `<p class="muted">Nothing due. Nice.</p>`;
  document.querySelectorAll("#review-list tr.row").forEach((tr) =>
    tr.addEventListener("click", () => openProblem(tr.dataset.id)));
}

// ------------------------------------------------------------ problem view
// Flow: 1) restate the question  2) commit an answer  3) hints if stuck
//       4) see the worked solution and compare your restatement.
async function openProblem(id, practiceLevel = null) {
  const p = await api(`/api/problems/${id}`);
  let hintsShown = 0;
  let done = false;
  $("#panel").hidden = false;
  $("#panel-body").innerHTML = `
    <div class="meta">
      <span>Level ${p.level}</span>·<span>${esc(p.topic)}</span>
      <span class="diff ${p.difficulty}">${p.difficulty}</span>
      <span class="muted">Source: ${esc(p.source)}</span>
    </div>
    <h2>${esc(p.title)}</h2>
    <div class="prompt">${md(p.prompt)}</div>

    <div class="step">
      <label>1. What is it asking? <small>In your own words, before any math.</small></label>
      <textarea id="restate" placeholder="e.g. the chance that at least one of the 3 rolls is a six"></textarea>
    </div>
    <div class="step">
      <label>2. Your answer <small>7, 0.25, 3/8 or 37.5% all work. Give ~3 significant figures.</small></label>
      <div class="answer-row">
        <input id="answer" class="answer-input" disabled autocomplete="off" placeholder="Restate the question first">
        <button id="submit" class="primary" disabled>Commit</button>
      </div>
    </div>
    <div class="buttons">
      <button id="hint-btn" class="ghost">Hint (${p.hint_count} left)</button>
      <button id="reveal-btn" class="ghost">Show solution</button>
    </div>
    <div id="hints"></div>
    <div id="feedback"></div>
    <div id="solution"></div>`;

  const restate = $("#restate"), answer = $("#answer"), submit = $("#submit");
  restate.focus();
  restate.addEventListener("input", () => {
    const ok = restate.value.trim().length >= 3;
    answer.disabled = submit.disabled = !ok || done;
    answer.placeholder = ok ? "Your answer" : "Restate the question first";
  });
  answer.addEventListener("keydown", (e) => { if (e.key === "Enter") submit.click(); });

  $("#hint-btn").addEventListener("click", async () => {
    if (hintsShown >= p.hint_count) return;
    hintsShown++;
    const h = await api(`/api/problems/${id}/hint/${hintsShown}`);
    $("#hints").insertAdjacentHTML("beforeend", `<div class="hint"><b>Hint ${hintsShown}:</b> ${inline(h.hint)}</div>`);
    $("#hint-btn").textContent = `Hint (${p.hint_count - hintsShown} left)`;
    $("#hint-btn").disabled = hintsShown >= p.hint_count;
  });

  submit.addEventListener("click", async () => {
    let r;
    try {
      r = await api(`/api/problems/${id}/attempt`, {
        method: "POST", body: { restated: restate.value, answer: answer.value, hints_used: hintsShown },
      });
    } catch (err) {
      $("#feedback").innerHTML = `<div class="feedback bad">${esc(err.message)}</div>`;
      return;
    }
    if (r.correct) {
      finish(r, `✅ Correct. Streak in this level: ${r.streak}.`, "good");
    } else {
      $("#feedback").innerHTML = `<div class="feedback bad">✖ Not quite (streak reset). Re-read your restatement against the question, try again, take a hint, or show the solution.</div>`;
      answer.select();
    }
  });

  $("#reveal-btn").addEventListener("click", async () => {
    if (done) return;
    const r = await api(`/api/problems/${id}/reveal`, {
      method: "POST", body: { restated: restate.value, hints_used: hintsShown },
    });
    finish(r, "Here's the full solution. This one goes into your review queue.", "bad");
  });

  function finish(r, msg, cls) {
    done = true;
    answer.disabled = submit.disabled = true;
    $("#hint-btn").disabled = $("#reveal-btn").disabled = true;
    $("#feedback").innerHTML = `<div class="feedback ${cls}">${msg}</div>`;
    $("#solution").innerHTML = `
      <div class="solution">
        <h4>Did you read it right?</h4>
        <div class="compare">
          <div><b>You said it asks</b>${esc(restate.value || "(blank)")}</div>
          <div><b>What it asks (and the key move)</b>${inline(r.asks)}</div>
        </div>
        <h4>Answer: ${esc(r.answer)}</h4>
        ${md(r.solution)}
        <h4>Pattern to remember</h4>
        <div class="takeaway">${inline(r.takeaway)}</div>
        <div class="buttons"><button id="next" class="primary">Next problem →</button></div>
      </div>`;
    $("#next").addEventListener("click", () => pickAndOpen(practiceLevel || p.level));
    for (const n of r.unlocked || []) toast(`🔓 Level ${n} unlocked!`);
    refreshHeader();
  }
}

function closePanel() {
  $("#panel").hidden = true;
  showTab(currentTab);   // refresh whatever is underneath
}
$("#panel-close").addEventListener("click", closePanel);
$("#panel").addEventListener("click", (e) => { if (e.target.id === "panel") closePanel(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#panel").hidden) closePanel(); });

// -------------------------------------------------------------------- race
let race = null;
$("#race-start").addEventListener("click", startRace);

function startRace() {
  const mode = $("#race-mode").value;
  const seconds = Math.max(30, Math.min(600, Number($("#race-seconds").value) || 120));
  race = { mode, seconds, left: seconds, score: 0, q: makeQuestion(mode) };
  $("#race-setup").hidden = true;
  $("#race-result").hidden = true;
  $("#race").hidden = false;
  $("#race-score").textContent = "0";
  $("#race-time").textContent = seconds;
  $("#race-q").textContent = race.q.text;
  const input = $("#race-input");
  input.value = "";
  input.focus();
  race.timer = setInterval(() => {
    race.left--;
    $("#race-time").textContent = race.left;
    if (race.left <= 0) endRace();
  }, 1000);
}

$("#race-input").addEventListener("input", (e) => {
  if (!race) return;
  if (raceCorrect(race.q, e.target.value)) {
    race.score++;
    $("#race-score").textContent = race.score;
    race.q = makeQuestion(race.mode);
    $("#race-q").textContent = race.q.text;
    e.target.value = "";
  }
});

async function endRace() {
  clearInterval(race.timer);
  const { mode, seconds, score } = race;
  race = null;
  $("#race").hidden = true;
  const r = await api("/api/races", { method: "POST", body: { mode, score, seconds } });
  const note = seconds === 120 && mode === "classic"
    ? (score >= 80 ? "That's at the 80+ target. 🎯" : `${80 - score} more to hit 80.`)
    : "";
  $("#race-result").hidden = false;
  $("#race-result").innerHTML = `
    <div class="muted">${mode} · ${seconds}s</div>
    <div class="big">${score}</div>
    <div>Best: ${r.best}${score >= r.best && score > 0 ? " (new best!)" : ""}. ${note}</div>
    <div class="buttons" style="justify-content:center;margin-top:16px">
      <button class="primary" id="again">Go again</button>
      <button class="ghost" id="race-change">Change settings</button>
    </div>`;
  $("#again").addEventListener("click", startRace);
  $("#race-change").addEventListener("click", () => { $("#race-result").hidden = true; $("#race-setup").hidden = false; });
  refreshHeader();
}

// ------------------------------------------------------------------- stats
async function loadStats() {
  const s = await api("/api/stats");
  const classic = s.races.filter((r) => r.mode === "classic" && r.seconds === 120);
  const best = classic.length ? Math.max(...classic.map((r) => r.score)) : "–";
  const pct = (a, b) => (b ? Math.round((100 * a) / b) + "%" : "–");
  const totalRight = s.levels.reduce((a, l) => a + l.right, 0);
  const totalTries = s.levels.reduce((a, l) => a + l.total, 0);

  $("#stats").innerHTML = `
    <div class="tiles">
      <div class="tile"><div class="label">Problems solved</div><div class="value">${s.solved}<span class="muted" style="font-size:16px">/${s.total}</span></div></div>
      <div class="tile"><div class="label">Accuracy (all tries)</div><div class="value">${pct(totalRight, totalTries)}</div></div>
      <div class="tile"><div class="label">Best race (classic, 120s)</div><div class="value">${best}</div></div>
      <div class="tile"><div class="label">Day streak</div><div class="value">${s.day_streak}</div></div>
    </div>

    <div class="card">
      <h3>Mental-math race: classic 120s scores (target 80)</h3>
      <div id="race-chart"></div>
      ${classic.length ? `<details><summary>Show as table</summary><table class="list"><thead><tr><th>#</th><th>Date</th><th>Score</th></tr></thead><tbody>
        ${classic.map((r, i) => `<tr><td>${i + 1}</td><td>${r.day}</td><td>${r.score}</td></tr>`).join("")}</tbody></table></details>` : ""}
    </div>

    <div class="card">
      <h3>Solved by difficulty</h3>
      ${["easy", "medium", "hard"].map((d) => bar(d[0].toUpperCase() + d.slice(1), s.by_difficulty[d].solved, s.by_difficulty[d].total, `${s.by_difficulty[d].solved}/${s.by_difficulty[d].total}`)).join("")}
    </div>

    <div class="card">
      <h3>Accuracy by level (all tries, including repeats)</h3>
      ${s.levels.map((l) => bar(`${l.number}. ${l.name}`, l.right, l.total, l.total ? `${pct(l.right, l.total)} of ${l.total}` : "no tries")).join("")}
    </div>

    <div class="card">
      <h3>Activity, last 16 weeks</h3>
      <div class="heat">${s.activity.map((d) =>
        `<div class="${heatClass(d.n)}" title="${d.day}: ${d.n} problem${d.n === 1 ? "" : "s"}/race${d.n === 1 ? "" : "s"}"></div>`).join("")}</div>
    </div>`;
  drawRaceChart($("#race-chart"), classic);
}

function bar(label, value, total, text) {
  const w = total ? (100 * value) / total : 0;
  return `<div class="bar-row"><span>${esc(label)}</span>
    <div class="bar-track"><div class="bar-fill" style="width:${w}%"></div></div>
    <span class="num">${text}</span></div>`;
}

function heatClass(n) {
  return n === 0 ? "" : n < 3 ? "l1" : n < 6 ? "l2" : n < 10 ? "l3" : "l4";
}

// Line chart of race scores, hand-drawn SVG with a hover tooltip.
function drawRaceChart(el, races) {
  if (!races.length) {
    el.innerHTML = `<p class="muted">No classic 120-second races yet. Your Zetamac best was 68; race once to start the chart.</p>`;
    return;
  }
  const W = el.clientWidth || 600, H = 220, L = 36, R = 12, T = 12, B = 26;
  const ys = races.map((r) => r.score);
  const yMax = Math.max(90, ...ys) + 5, yMin = Math.max(0, Math.min(...ys) - 10);
  const x = (i) => L + (races.length === 1 ? (W - L - R) / 2 : (i * (W - L - R)) / (races.length - 1));
  const y = (v) => T + ((yMax - v) * (H - T - B)) / (yMax - yMin);
  const ticks = [];
  for (let v = Math.ceil(yMin / 10) * 10; v <= yMax; v += 10) ticks.push(v);
  const path = races.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r.score)}`).join(" ");
  el.innerHTML = `
    <svg class="chart" width="${W}" height="${H}" role="img" aria-label="Race scores over time">
      ${ticks.map((v) => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join("")}
      <line class="target" x1="${L}" x2="${W - R}" y1="${y(80)}" y2="${y(80)}"/>
      <text x="${W - R}" y="${y(80) - 5}" text-anchor="end">target 80</text>
      <path class="line" d="${path}"/>
      ${races.map((r, i) => `<circle class="pt" cx="${x(i)}" cy="${y(r.score)}" r="4"/>`).join("")}
      <text x="${L}" y="${H - 6}">race 1</text>
      <text x="${W - R}" y="${H - 6}" text-anchor="end">race ${races.length}</text>
      <rect id="hit" x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/>
    </svg><div class="tip" hidden></div>`;
  const svg = el.querySelector("svg"), tip = el.querySelector(".tip");
  svg.querySelector("#hit").addEventListener("mousemove", (e) => {
    const bx = svg.getBoundingClientRect();
    const px = e.clientX - bx.left;
    let i = races.length === 1 ? 0 : Math.round(((px - L) * (races.length - 1)) / (W - L - R));
    i = Math.max(0, Math.min(races.length - 1, i));
    tip.hidden = false;
    tip.innerHTML = `Race ${i + 1} · ${races[i].day} · <b>${races[i].score}</b>`;
    tip.style.left = `${Math.min(x(i) + 8, W - 160) + 20}px`;
    tip.style.top = `${y(races[i].score) + 30}px`;
  });
  svg.querySelector("#hit").addEventListener("mouseleave", () => (tip.hidden = true));
}

// --------------------------------------------------------------------- go
showTab("learn");
refreshHeader();
