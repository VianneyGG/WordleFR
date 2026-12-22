"""Measure openers and strategies; write the tables of docs/data/.

python -m scripts.run_experiments openers   # openers.csv, two_step.csv: 5 minutes on 8 cores
python -m scripts.run_experiments games     # games.csv, from the best openers: 5 minutes
"""

import csv
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

from wordlefr.entropy import entropy, two_step_entropy
from wordlefr.feedback import pattern_matrix
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.solver import Solver

OUT = Path(__file__).parent.parent / "docs" / "data"
WORKERS = 8
MAX_TURNS = 6  # a game is lost after six guesses

words, _ = load()
patterns = pattern_matrix(words, words)
everything, secrets = np.arange(len(words)), np.arange(N_ANSWERS)
STRATEGIES = {
    "dictionary": Solver(patterns, everything),
    "dictionary_any_word": Solver(patterns, everything, any_word=True),
    "dictionary_two_moves": Solver(patterns, everything, any_word=True, two_moves=True),
    "secrets": Solver(patterns, secrets),
    "secrets_any_word": Solver(patterns, secrets, any_word=True),
    "secrets_two_moves": Solver(patterns, secrets, any_word=True, two_moves=True),
}


def two_step(opener):
    return two_step_entropy(patterns, opener, secrets)


def play(job):
    strategy, opener = job
    return STRATEGIES[strategy].steps(opener, secrets)


def read(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def write(name, header, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def measure_openers(pool):
    h_dictionary, h_secrets = entropy(patterns), entropy(patterns[:, secrets])
    # Playing only words that can still win is fast enough to try every opener.
    columns, header = [h_dictionary, h_secrets], ["word", "entropy_dictionary", "entropy_secrets"]
    for strategy in ("dictionary", "secrets"):
        games = np.array(pool.map(play, [(strategy, o) for o in everything], chunksize=50))
        columns += [games.mean(axis=1), (games > MAX_TURNS).sum(axis=1)]
        header += [f"steps_{strategy}", f"lost_{strategy}"]
    rows = [[words[o], *(f"{c[o]:.4f}" if c.dtype == float else c[o] for c in columns)] for o in everything]
    write("openers.csv", header, sorted(rows, key=lambda r: -float(r[1])))

    depth = np.argsort(-h_secrets, kind="stable")[:200]
    two = pool.map(two_step, depth, chunksize=2)
    rows = [[words[o], f"{h_secrets[o]:.4f}", f"{t:.4f}"] for o, t in zip(depth, two)]
    write(
        "two_step.csv",
        ["word", "entropy_secrets", "entropy_two_step"],
        sorted(rows, key=lambda r: -float(r[2])),
    )


def measure_games(pool):
    """The slower strategies, on the 8 best openers of each ranking."""
    index = {w: i for i, w in enumerate(words)}
    rankings = [
        sorted(read("openers.csv"), key=lambda r: -float(r["entropy_dictionary"])),
        sorted(read("openers.csv"), key=lambda r: -float(r["entropy_secrets"])),
        sorted(read("two_step.csv"), key=lambda r: -float(r["entropy_two_step"])),
        sorted(read("openers.csv"), key=lambda r: float(r["steps_dictionary"])),
        sorted(read("openers.csv"), key=lambda r: float(r["steps_secrets"])),
    ]
    openers = list(dict.fromkeys(r["word"] for ranking in rankings for r in ranking[:8]))
    jobs = [(s, index[o]) for s in STRATEGIES for o in openers]
    rows = []
    for (strategy, o), games in zip(jobs, pool.map(play, jobs, chunksize=1)):
        counts = np.bincount(games, minlength=13)[1:]
        lost = (games > MAX_TURNS).sum()
        rows.append([strategy, words[o], f"{games.mean():.4f}", games.max(), lost, *counts])
    write("games.csv", ["strategy", "opener", "mean_steps", "worst", "lost", *range(1, 13)], rows)


if __name__ == "__main__":
    with mp.get_context("fork").Pool(WORKERS) as pool:
        {"openers": measure_openers, "games": measure_games}[sys.argv[1]](pool)
