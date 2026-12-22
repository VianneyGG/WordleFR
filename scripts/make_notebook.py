import json,sys
cells=[]
def md(s): cells.append({"cell_type":"markdown","metadata":{},"source":s.strip()})
def code(s): cells.append({"cell_type":"code","metadata":{},"source":s.strip(),"outputs":[],"execution_count":None})
md("""
# Which first word is best in French Wordle?

This notebook goes from the definition of entropy to the results of the README, and draws its figures. The long computations (every opener against every secret word) are read from `docs/data/`; `scripts/run_experiments.py` recomputes them.
""")
code("""
import csv
import sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "wordlefr").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import numpy as np

from wordlefr.entropy import bucket_sizes, entropy
from wordlefr.feedback import SOLVED, digits, pattern_matrix, score
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.solver import Solver

BLUE, ORANGE, INK, SOFT = "#257de0", "#f47230", "#1d2421", "#5a655f"
plt.rcParams.update({
    "figure.figsize": (9, 4), "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#cfd6d2",
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "svg.hashsalt": "wordlefr",
})

def save(name):
    plt.savefig(ROOT / "assets" / name, bbox_inches="tight", facecolor="white", metadata={"Date": None})

def read(name):
    with (ROOT / "docs" / "data" / name).open() as f:
        return list(csv.DictReader(f))
""")
md("""
## Feedback

Each letter of a guess gets 2 (well placed), 1 (misplaced) or 0 (absent). The five digits form one of 243 codes. Example from the 2024 slides, ADIEU against IDEAL:
""")
code("""
digits(score("ADIEU", "IDEAL"))
""")
md("""
## Entropy of a word

A guess splits the dictionary into groups, one per feedback. A feedback shared by a fraction $p$ of the words brings $-\\\\log_2 p$ bits: one bit halves the list. The entropy is the average over all the words that could be the secret:

$$H(M) = -\\\\sum_{\\\\varepsilon} p_\\\\varepsilon \\\\log_2 p_\\\\varepsilon$$

The groups made by ARBRE, the word used in the slides:
""".replace("\\\\","\\"))
code("""
words, frequency = load()
print(f"{len(words)} words, the {N_ANSWERS} most frequent are the possible secrets")

row = pattern_matrix(["ARBRE"], words)
sizes = np.sort(bucket_sizes(row)[0])[::-1]
sizes = sizes[sizes > 0]
fig, ax = plt.subplots()
ax.bar(range(len(sizes)), sizes / len(words), color=BLUE, width=0.8)
ax.set_xlabel("feedbacks, most likely first")
ax.set_ylabel("probability")
ax.set_title(f"ARBRE: {len(sizes)} feedbacks, {entropy(row)[0]:.2f} bits", loc="left")
plt.show()
""")
md("## The best openers by entropy\n\nOver the whole dictionary, then over the possible secrets only.")
code("""
openers = read("openers.csv")
for column in ("entropy_dictionary", "entropy_secrets"):
    best = sorted(openers, key=lambda r: -float(r[column]))[:10]
    print(f"{column:20}", "  ".join(f"{r['word']} {float(r[column]):.2f}" for r in best))
print(f"{'two steps (secrets)':20}", "  ".join(f"{r['word']} {float(r['entropy_two_step']):.2f}" for r in read("two_step.csv")[:10]))
""")
md("## Does entropy predict the number of guesses?\n\nEvery word of the dictionary was used as an opener against every secret word.")
code("""
bits = np.array([float(r["entropy_dictionary"]) for r in openers])
steps = np.array([float(r["steps_dictionary"]) for r in openers])
names = [r["word"] for r in openers]
print(f"correlation: {np.corrcoef(bits, steps)[0, 1]:.3f}")
order = np.argsort(steps)
for i in order[:10]:
    print(f"{names[i]}  {steps[i]:.3f} guesses  {bits[i]:.2f} bits (rank {i + 1} by entropy)")

fig, ax = plt.subplots(figsize=(9, 4.6))
ax.scatter(bits, steps, s=7, color=BLUE, alpha=0.3, linewidths=0)
for i, offset in ((0, (6, 8)), (order[0], (-4, -16)), (names.index("ADIEU"), (6, 8)), (order[-1], (8, 0))):
    ax.scatter(bits[i], steps[i], s=45, color=ORANGE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.annotate(names[i], (bits[i], steps[i]), xytext=offset, textcoords="offset points", weight="bold")
ax.set_xlabel("entropy of the first word (bits)")
ax.set_ylabel("average number of guesses")
save("entropy_vs_steps.svg")
plt.show()
""")
md("## Are the best openers really different?\n\nThe averages of the best openers differ by a few hundredths. The interval below comes from resampling the secret words, comparing both openers on the same words each time.")
code("""
patterns = pattern_matrix(words, words)
solver = Solver(patterns, np.arange(len(words)))
secrets, index = np.arange(N_ANSWERS), {w: i for i, w in enumerate(words)}
rng = np.random.default_rng(0)
best = names[order[0]]
reference = solver.steps(index[best], secrets)
for other in dict.fromkeys([names[0], "TARIE", "RAIES", "TAIRE", "ADIEU"]):
    gap = solver.steps(index[other], secrets) - reference
    means = gap[rng.integers(0, len(gap), (5000, len(gap)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    print(f"{other} - {best}: {gap.mean():+.3f} guesses, 95% interval [{low:+.3f}, {high:+.3f}]")
""")
md("## Four ways to play\n\nTwo choices matter more than the first word: which words the solver believes possible, and whether it may play a word it already knows is wrong in order to separate the others.")
code("""
TITLES = {
    "dictionary": "Any dictionary word possible\\nplays only words that can win",
    "dictionary_any_word": "Any dictionary word possible\\nmay play any word",
    "secrets": f"Knows the {N_ANSWERS} secrets\\nplays only words that can win",
    "secrets_any_word": f"Knows the {N_ANSWERS} secrets\\nmay play any word",
}
games = {r["strategy"]: r for r in read("games.csv") if r["opener"] == OPENER}
fig, axes = plt.subplots(2, 2, figsize=(9, 6), sharex=True, sharey=True)
for ax, (strategy, title) in zip(axes.flat, TITLES.items()):
    r = games[strategy]
    counts = [int(r[str(n)]) for n in range(1, 11)]
    ax.bar(range(1, 11), counts, color=[BLUE] * 6 + [ORANGE] * 4, width=0.85)
    ax.set_title(title, loc="left", fontsize=10)
    ax.text(10.4, max(counts) * 0.75, f"{float(r['mean_steps']):.2f} guesses\\n{r['lost']} lost", ha="right")
    ax.set_xticks(range(1, 11))
for ax in axes[1]:
    ax.set_xlabel("guesses (orange: lost)")
fig.tight_layout()
save("strategies.svg")
plt.show()
""")
md("## One game\n\nThe example of the slides: the secret word is MERCI and the first word is RAIES.")
code("""
def play(solver, opener, secret):
    guess, left = index[opener], solver.possible
    while True:
        code = patterns[guess, index[secret]]
        left = left[patterns[guess, left] == code]
        print(words[guess], digits(code), f"{len(left)} left")
        if code == SOLVED:
            return
        guess = solver.next_guess(left)

play(solver, "RAIES", "MERCI")
""")
out={"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python"}},"nbformat":4,"nbformat_minor":5}
for i,c in enumerate(cells): c["id"]=f"c{i:02}"; c["source"]=c["source"].replace("OPENER",repr(sys.argv[2]).replace("'",'"'))
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
