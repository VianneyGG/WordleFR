// Browser version of wordlefr/feedback.py and wordlefr/entropy.py.
const SOLVED = 242, POWERS = [81, 27, 9, 3, 1];

function score(guess, answer) {
  let code = 0, used = 0;
  for (let i = 0; i < 5; i++) if (guess[i] === answer[i]) { code += 2 * POWERS[i]; used |= 1 << i; }
  for (let i = 0; i < 5; i++) {
    if (guess[i] === answer[i]) continue;
    for (let j = 0; j < 5; j++) {
      if (!(used >> j & 1) && guess[i] === answer[j]) { code += POWERS[i]; used |= 1 << j; break; }
    }
  }
  return code;
}

const digits = code => POWERS.map(p => Math.floor(code / p) % 3);

function buckets(guess, answers) {
  const count = new Uint32Array(243);
  for (const a of answers) count[score(guess, a)]++;
  return count;
}

function entropy(guess, answers) {
  let h = 0;
  for (const n of buckets(guess, answers)) if (n) h -= n / answers.length * Math.log2(n / answers.length);
  return Math.round(h * 1e9) / 1e9;
}

// Feedback of every word for every possible secret: row w starts at w * left.length.
function patternMatrix(words, left) {
  const rows = new Uint8Array(words.length * left.length);
  let k = 0;
  for (const w of words) for (const a of left) rows[k++] = score(w, a);
  return rows;
}

const rounded = h => Math.round(h * 1e9) / 1e9;
const tally = new Uint32Array(243), LOG = Float64Array.from({ length: 10000 }, (_, n) => n && n * Math.log2(n));

// Entropy of the word at `start` in the matrix when the secret is one of the `group` columns.
function entropyIn(rows, start, group) {
  let sum = 0;
  for (const c of group) tally[rows[start + c]]++;
  for (const c of group) { const code = rows[start + c]; sum += LOG[tally[code]]; tally[code] = 0; }
  return Math.log2(group.length) - sum / group.length;
}

// Highest entropy any word can reach on `group`. `own[c]` is the row of the word in column c.
function bestEntropy(rows, width, own, group) {
  const max = Math.log2(group.length);
  if (group.length < 3) return max;
  let best = 0;
  for (const c of group) best = Math.max(best, entropyIn(rows, own[c] * width, group));
  for (let start = 0; start < rows.length && best < max - 1e-9; start += width) best = Math.max(best, entropyIn(rows, start, group));
  return best;
}

const CANDIDATES = 20;

// Best guesses looking two moves ahead, as in wordlefr/solver.py. For each word:
// `now` is its entropy, `total` adds the average entropy of the best next guess.
function rankGuesses(words, left) {
  const possible = new Map(left.map((w, c) => [w, c])), width = left.length, all = left.map((_, c) => c);
  if (width <= 2) return left.map(word => ({ word, now: width - 1, total: width - 1, canWin: true }));
  const rows = patternMatrix(words, left), own = [];
  const scored = words.map((word, i) => {
    if (possible.has(word)) own[possible.get(word)] = i;
    return { word, i, now: rounded(entropyIn(rows, i * width, all)), canWin: possible.has(word) };
  });
  const byNow = scored.slice().sort((a, b) => b.now - a.now || a.i - b.i);
  const chosen = new Set([...byNow.filter(s => s.canWin).slice(0, CANDIDATES), ...byNow.slice(0, CANDIDATES)]);
  const known = new Map();
  for (const s of chosen) {
    const groups = new Map();
    for (const c of all) { const code = rows[s.i * width + c]; if (!groups.has(code)) groups.set(code, []); groups.get(code).push(c); }
    let after = 0;
    for (const group of groups.values()) {
      const key = group.join();
      if (!known.has(key)) known.set(key, bestEntropy(rows, width, own, group));
      after += group.length * known.get(key);
    }
    s.total = rounded(s.now + after / width);
    s.groups = groups.size;
  }
  // On a tie: more groups or a chance to win now, then a word that can win, then the most frequent.
  return [...chosen].sort((a, b) => b.total - a.total || (b.groups + b.canWin) - (a.groups + a.canWin) || b.canWin - a.canWin || a.i - b.i);
}

// Best guesses for a game in progress, and the words that can still be the secret.
// On the last guess only a possible secret is worth playing: the most frequent ones come first.
function advice(words, left, guessesLeft) {
  if (guessesLeft === 1) {
    const last = left.slice(0, 5).map(word => ({ word, canWin: true }));
    return { best: last, possible: last };
  }
  const ranked = rankGuesses(words, left);
  return { best: ranked.slice(0, 5), possible: ranked.filter(s => s.canWin).slice(0, 5) };
}

// Games of a planned strategy against every secret, as in wordlefr/tree.py: the list of guesses for each word.
function replayTree(tree, secrets) {
  const games = new Map();
  let next = 0;
  const follow = (group, path) => {
    if (group.length <= 2) return group.forEach((w, k) => games.set(w, [...path, ...group.slice(0, k + 1)]));
    const guess = tree[next++], after = new Map();
    for (const w of group) { const code = score(guess, w); if (!after.has(code)) after.set(code, []); after.get(code).push(w); }
    if (after.delete(SOLVED)) games.set(guess, [...path, guess]);
    for (const code of [...after.keys()].sort((a, b) => a - b)) follow(after.get(code), [...path, guess]);
  };
  follow(secrets, []);
  return games;
}

if (typeof module !== "undefined") module.exports = { score, digits, buckets, entropy, advice, replayTree, SOLVED };
