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

// The `n` words with the highest entropy; on a tie, a word that can still win comes first, then the most frequent.
function bestGuesses(words, left, n) {
  if (left.length <= 2) return left.map(w => ({ word: w, bits: left.length - 1, canWin: true }));
  const possible = new Set(left);
  return words.map(w => ({ word: w, bits: entropy(w, left), canWin: possible.has(w) }))
    .sort((a, b) => b.bits - a.bits || b.canWin - a.canWin)
    .slice(0, n);
}

if (typeof module !== "undefined") module.exports = { score, digits, buckets, entropy, bestGuesses, SOLVED };
