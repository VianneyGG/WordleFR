const WORDS = DATA.words.match(/.{5}/g), KNOWN = new Set(WORDS), INDEX = new Map(WORDS.map((w, i) => [w, i]));
const $ = id => document.getElementById(id);
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const COLOURS = ["absent", "misplaced", "well placed"];
const bits = x => `${x.toFixed(1)} bits`;
const count = n => n.toLocaleString("en-US");
const plural = n => `${count(n)} word${n === 1 ? "" : "s"}`;

/* ---------- tooltip ---------- */
const tip = $("tip");
function showTip(event, text) {
  tip.textContent = text;
  tip.style.display = "block";
  tip.style.left = Math.min(event.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = Math.max(8, event.clientY - tip.offsetHeight - 10) + "px";
}
const hideTip = () => { tip.style.display = "none"; };

/* ---------- the game ---------- */
let secret, guesses, typed, left, over;

function newGame() {
  secret = WORDS[Math.floor(Math.random() * DATA.secrets)];
  guesses = []; typed = ""; left = WORDS; over = false;
  $("log").replaceChildren(); $("hints").replaceChildren();
  say("Type a French word of five letters, without accents.");
  draw();
}
const say = text => { $("say").textContent = text; };

function press(key) {
  if (over) return;
  if (key === "Enter") return submit(typed);
  if (key === "Backspace") typed = typed.slice(0, -1);
  else if (typed.length < 5) typed += key;
  draw();
}

function submit(word) {
  if (word.length < 5) return say("The word needs five letters.");
  if (!KNOWN.has(word)) return say(`${word} is not in the word list.`);
  const code = score(word, secret), before = left.length;
  const expected = left === WORDS ? DATA.bits[INDEX.get(word)] : entropy(word, left);
  left = left.filter(w => score(word, w) === code);
  guesses.push({ word, code });
  typed = "";
  $("hints").replaceChildren();
  const item = document.createElement("li"), name = document.createElement("b"), text = document.createElement("span");
  name.textContent = word;
  text.textContent = `expected ${bits(expected)}, got ${bits(Math.log2(before / left.length))}`;
  item.append(name, text);
  $("log").append(item);
  over = code === SOLVED || guesses.length === 6;
  say(code === SOLVED ? `Solved in ${guesses.length}.` : over ? `Lost. The word was ${secret}.` : "");
  draw();
}

function suggestions() {
  if (left !== WORDS) return bestGuesses(WORDS, left, 5);
  return WORDS.map((word, i) => ({ word, bits: DATA.bits[i], canWin: true })).sort((a, b) => b.bits - a.bits).slice(0, 5);
}

function draw() {
  $("board").replaceChildren(...Array.from({ length: 6 }, (_, r) => {
    const row = document.createElement("div");
    row.className = "row";
    const played = guesses[r], letters = played ? played.word : r === guesses.length ? typed : "";
    const colours = played && digits(played.code);
    for (let i = 0; i < 5; i++) {
      const tile = document.createElement("div");
      tile.className = "tile" + (played ? ` c${colours[i]}` : letters[i] ? " typed" : "");
      tile.textContent = letters[i] || "";
      if (played) tile.setAttribute("aria-label", `${letters[i]}, ${COLOURS[colours[i]]}`);
      row.append(tile);
    }
    return row;
  }));
  const best = {};
  for (const g of guesses) digits(g.code).forEach((c, i) => { best[g.word[i]] = Math.max(best[g.word[i]] ?? 0, c); });
  for (const key of document.querySelectorAll("#keys button:not(.wide)")) key.className = key.textContent in best ? `c${best[key.textContent]}` : "";
  $("count").textContent = plural(left.length);
  $("play").disabled = $("show").disabled = over;
  drawDots();
}

// One dot per word of the dictionary, most frequent first; a dot fades when a guess rules it out.
function drawDots() {
  const canvas = $("dots"), width = canvas.clientWidth, cell = width < 420 ? 5 : 7;
  const columns = Math.floor(width / cell), height = Math.ceil(WORDS.length / columns) * cell, ratio = devicePixelRatio || 1;
  canvas.width = width * ratio; canvas.height = height * ratio; canvas.style.height = height + "px";
  const pen = canvas.getContext("2d");
  pen.scale(ratio, ratio);
  const alive = new Set(left), big = left.length < 60 ? 2 : 0;
  for (const pass of [false, true]) {
    pen.fillStyle = css(pass ? "--green" : "--line");
    WORDS.forEach((w, i) => {
      if (alive.has(w) !== pass) return;
      const grow = pass ? big : 0;
      pen.fillRect(i % columns * cell - grow, Math.floor(i / columns) * cell - grow, cell - 2 + 2 * grow, cell - 2 + 2 * grow);
    });
  }
}

for (const line of ["AZERTYUIOP", "QSDFGHJKLM", "WXCVBN"]) {
  const row = document.createElement("div");
  const add = (label, key, wide) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label; if (wide) b.className = "wide";
    b.onclick = () => press(key);
    row.append(b);
  };
  if (line[0] === "W") add("Enter", "Enter", true);
  for (const letter of line) add(letter, letter);
  if (line[0] === "W") add("Delete", "Backspace", true);
  $("keys").append(row);
}
addEventListener("keydown", e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.matches("input")) return;
  if (e.target.matches("button") && (e.key === "Enter" || e.key === " ")) return;
  if (e.key === "Enter" || e.key === "Backspace") { e.preventDefault(); press(e.key); }
  else if (/^[a-z]$/i.test(e.key)) press(e.key.toUpperCase());
});
$("new").onclick = newGame;
$("play").onclick = () => submit(suggestions()[0].word);
$("show").onclick = () => $("hints").replaceChildren(...suggestions().map(s => {
  const li = document.createElement("li"), b = document.createElement("b");
  b.textContent = s.word;
  li.append(b, ` ${bits(s.bits)}${s.canWin ? "" : ", cannot win"}`);
  return li;
}));

/* ---------- charts ---------- */
const svgTag = (name, attributes, text) => {
  const el = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const key in attributes) el.setAttribute(key, attributes[key]);
  if (text !== undefined) el.textContent = text;
  return el;
};
const svg = (w, h, label) => svgTag("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": label });
const hover = (el, text) => { el.onmousemove = e => showTip(e, text); el.onmouseleave = hideTip; };

// How one opener splits the dictionary: a bar per feedback, largest group first.
function drawSplit() {
  const word = $("word").value.toUpperCase();
  if (!KNOWN.has(word)) { $("split-text").textContent = word.length === 5 ? `${word} is not in the word list.` : "Type a word of five letters."; return; }
  const groups = Array.from(buckets(word, WORDS), (n, code) => ({ n, code })).filter(g => g.n).sort((a, b) => b.n - a.n);
  $("split-text").textContent = `${word} can get ${groups.length} different feedbacks. On average it brings ${bits(DATA.bits[INDEX.get(word)])}; the largest group keeps ${plural(groups[0].n)}.`;
  const W = 1000, H = 260, base = 214, step = Math.min(W / groups.length, 60), top = groups[0].n;
  const chart = svg(W, H, $("split-text").textContent);
  groups.forEach((g, i) => {
    const h = Math.max(1, g.n / top * 180);
    chart.append(svgTag("rect", { x: i * step, y: base - h, width: Math.max(1, step - 2), height: h, fill: css("--s1") }));
    const hit = svgTag("rect", { x: i * step, y: 0, width: step, height: base, fill: "transparent" });
    hover(hit, `${digits(g.code).map((c, k) => `${word[k]} ${COLOURS[c]}`).join("\n")}\n${plural(g.n)}, ${bits(Math.log2(WORDS.length / g.n))}`);
    chart.append(hit);
  });
  chart.append(svgTag("line", { x1: 0, x2: W, y1: base, y2: base, class: "axis" }));
  chart.append(svgTag("text", { x: 0, y: base - 186, class: "strong" }, plural(top)));
  chart.append(svgTag("text", { x: 0, y: base + 22 }, "One bar per feedback, from the group that keeps the most words to the one that keeps the fewest"));
  $("split").replaceChildren(chart);
}

// Entropy against games played, one dot per opener.
function drawScatter() {
  const canvas = $("scatter"), W = canvas.clientWidth, H = Math.max(300, Math.min(460, W * .5)), ratio = devicePixelRatio || 1;
  canvas.width = W * ratio; canvas.height = H * ratio; canvas.style.height = H + "px";
  const pen = canvas.getContext("2d");
  pen.scale(ratio, ratio);
  const x0 = 46, x1 = W - 12, y0 = 34, y1 = H - 46;
  const xs = DATA.bits, ys = DATA.steps, xMin = Math.floor(Math.min(...xs)), xMax = 6.6, yMin = 3.6, yMax = Math.ceil(Math.max(...ys) * 5) / 5;
  const X = v => x0 + (v - xMin) / (xMax - xMin) * (x1 - x0), Y = v => y1 - (v - yMin) / (yMax - yMin) * (y1 - y0);
  pen.font = `13px ${css("--sans")}`;
  pen.strokeStyle = css("--line"); pen.fillStyle = css("--soft");
  for (let v = yMin; v <= yMax + 1e-9; v += .4) {
    pen.beginPath(); pen.moveTo(x0, Y(v)); pen.lineTo(x1, Y(v)); pen.stroke();
    pen.fillText(v.toFixed(1), 14, Y(v) + 4);
  }
  for (let v = xMin; v <= xMax; v++) pen.fillText(v, X(v) - 4, y1 + 20);
  pen.fillText("Entropy of the first word, in bits", x0, H - 6);
  pen.fillText("Average number of guesses", 14, 14);
  pen.globalAlpha = .3; pen.fillStyle = css("--s1");
  xs.forEach((x, i) => { pen.beginPath(); pen.arc(X(x), Y(ys[i]), 2.5, 0, 7); pen.fill(); });
  pen.globalAlpha = 1;
  const marks = [xs.indexOf(Math.max(...xs)), ys.indexOf(Math.min(...ys)), INDEX.get("ADIEU"), ys.indexOf(Math.max(...ys))];
  for (const i of new Set(marks)) {
    pen.beginPath(); pen.arc(X(xs[i]), Y(ys[i]), 5.5, 0, 7);
    pen.fillStyle = css("--s2"); pen.fill(); pen.strokeStyle = css("--paper"); pen.lineWidth = 2; pen.stroke();
    pen.fillStyle = css("--ink"); pen.font = `600 14px ${css("--sans")}`;
    pen.textAlign = X(xs[i]) > W - 90 ? "right" : "left";
    pen.fillText(WORDS[i], X(xs[i]) + (pen.textAlign === "right" ? -9 : 9), Y(ys[i]) + (i === marks[1] ? 16 : -8));
    pen.textAlign = "left";
  }
  canvas.onmousemove = e => {
    const box = canvas.getBoundingClientRect(), mx = e.clientX - box.left, my = e.clientY - box.top;
    let near = -1, distance = 144;
    xs.forEach((x, i) => { const d = (X(x) - mx) ** 2 + (Y(ys[i]) - my) ** 2; if (d < distance) { distance = d; near = i; } });
    if (near < 0) hideTip(); else showTip(e, `${WORDS[near]}\n${xs[near].toFixed(2)} bits\n${ys[near].toFixed(3)} guesses on average`);
  };
  canvas.onmouseleave = hideTip;
}

// Distribution of the number of guesses for the four strategies, same opener and same scale.
function drawStrategies() {
  const names = {
    dictionary: ["Any dictionary word may be the secret", "Plays only words that can win"],
    dictionary_any_word: ["Any dictionary word may be the secret", "May play a word that cannot win"],
    secrets: [`Knows the ${count(DATA.secrets)} secret words`, "Plays only words that can win"],
    secrets_any_word: [`Knows the ${count(DATA.secrets)} secret words`, "May play a word that cannot win"],
  };
  const games = DATA.games.filter(g => g.opener === $("strategies").dataset.opener);
  const top = Math.max(...games.flatMap(g => g.counts));
  $("strategies").replaceChildren(...games.map(g => {
    const box = document.createElement("div"), title = document.createElement("h3"), text = document.createElement("p");
    title.textContent = names[g.strategy][0]; text.textContent = names[g.strategy][1];
    const W = 460, base = 170, step = W / 10, chart = svg(W, 200, `${title.textContent}. ${text.textContent}. Average ${g.mean.toFixed(2)}, ${g.lost} lost.`);
    g.counts.slice(0, 10).forEach((n, i) => {
      const h = n / top * 135, lost = i >= 6;
      if (n) chart.append(svgTag("rect", { x: i * step + 2, y: base - Math.max(h, 1.5), width: step - 4, height: Math.max(h, 1.5), fill: css(lost ? "--s2" : "--s1") }));
      if (n) chart.append(svgTag("text", { x: (i + .5) * step, y: base - Math.max(h, 1.5) - 6, "text-anchor": "middle", class: lost ? "strong" : "" }, n));
      chart.append(svgTag("text", { x: (i + .5) * step, y: base + 18, "text-anchor": "middle" }, i + 1));
    });
    chart.append(svgTag("line", { x1: 0, x2: W, y1: base, y2: base, class: "axis" }));
    const sum = document.createElement("p");
    const b = document.createElement("b"); b.textContent = `${g.mean.toFixed(2)} guesses`;
    sum.append(b, ` on average, ${count(g.lost)} games lost`);
    box.append(title, text, chart, sum);
    return box;
  }));
}

$("word").oninput = drawSplit;
const drawCharts = () => { drawDots(); drawSplit(); drawScatter(); drawStrategies(); };
newGame(); drawCharts();
let resizing;
addEventListener("resize", () => { clearTimeout(resizing); resizing = setTimeout(drawCharts, 120); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawCharts);
