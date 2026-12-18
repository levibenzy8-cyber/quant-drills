// Mental-math question generators. Plain JS, no libraries.
//
// classic = Zetamac's default settings:
//   addition       (2–100) + (2–100)
//   subtraction    addition problems in reverse
//   multiplication (2–12) × (2–100)
//   division       multiplication problems in reverse
// quant = trading-interview arithmetic: percents, fractions → decimals,
//   decimal multiplication, and two-digit squares.
//
// Each generator returns { text, answer } where answer is a number.

function randint(lo, hi) {          // inclusive on both ends
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}
function choice(xs) { return xs[Math.floor(Math.random() * xs.length)]; }

function classicQuestion() {
  const kind = randint(0, 3);
  if (kind === 0) { const a = randint(2, 100), b = randint(2, 100); return { text: `${a} + ${b}`, answer: a + b }; }
  if (kind === 1) { const a = randint(2, 100), b = randint(2, 100); return { text: `${a + b} − ${a}`, answer: b }; }
  if (kind === 2) { const a = randint(2, 12), b = randint(2, 100); return { text: `${a} × ${b}`, answer: a * b }; }
  const a = randint(2, 12), b = randint(2, 100);
  return { text: `${a * b} ÷ ${a}`, answer: b };
}

// Percents chosen so the answers come out clean.
const PERCENTS = [5, 10, 12.5, 15, 20, 25, 30, 40, 50, 60, 75];
const FRACTIONS = [[1, 8], [3, 8], [5, 8], [7, 8], [1, 16], [3, 16], [1, 6], [5, 6],
                   [1, 3], [2, 3], [1, 5], [3, 5], [1, 4], [3, 4], [1, 20], [7, 20], [1, 12]];

function round4(x) { return Math.round(x * 10000) / 10000; }

function quantQuestion() {
  const kind = randint(0, 3);
  if (kind === 0) {                         // 15% of 240
    const p = choice(PERCENTS);
    const n = 8 * randint(2, 50);           // multiple of 8 keeps 12.5% whole
    return { text: `${p}% of ${n}`, answer: round4(p * n / 100) };
  }
  if (kind === 1) {                         // 3/8 as a decimal (4 places max)
    const [a, b] = choice(FRACTIONS);
    return { text: `${a}/${b} as a decimal`, answer: a / b, tol: 0.0006 };
  }
  if (kind === 2) {                         // 0.25 × 48
    const d = choice([0.2, 0.25, 0.4, 0.5, 0.75, 1.5, 2.5, 0.125]);
    const n = 8 * randint(1, 25);
    return { text: `${d} × ${n}`, answer: round4(d * n) };
  }
  const a = randint(11, 32);                // two-digit squares
  return { text: `${a}²`, answer: a * a };
}

function makeQuestion(mode) {
  return mode === "quant" ? quantQuestion() : classicQuestion();
}

// Is the typed text right? Exact for whole numbers, small tolerance for decimals.
function raceCorrect(q, typed) {
  const t = typed.trim();
  if (t === "" || t === "-" || t === ".") return false;
  const x = Number(t);
  if (!Number.isFinite(x)) return false;
  return Math.abs(x - q.answer) <= (q.tol || 1e-9);
}

if (typeof module !== "undefined") module.exports = { makeQuestion, raceCorrect };
