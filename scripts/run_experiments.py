"""Measure openers and strategies; write the tables of docs/data/.

`python -m wordlefr.table docs/data/games.xz` prints one of them. Averages and entropies that follow from the
other columns or from the word list are not stored.

python -m scripts.run_experiments openers   # openers.xz, two_step.xz: 5 minutes on 8 cores
python -m scripts.run_experiments games     # games.xz, from the best openers: 5 minutes
"""

import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

from wordlefr import table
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


def measure_openers(pool):
    """One row per word of the lexicon, in the same order."""
    # Playing only words that can still win is fast enough to try every opener.
    columns = {}
    for strategy in ("dictionary", "secrets"):
        games = np.array(pool.map(play, [(strategy, o) for o in everything], chunksize=50))
        columns[f"steps_{strategy}"] = games.mean(axis=1), N_ANSWERS
        columns[f"lost_{strategy}"] = (games > MAX_TURNS).sum(axis=1), 1
    table.write(OUT / "openers.xz", columns)

    depth = np.argsort(-entropy(patterns[:, secrets]), kind="stable")[:200]
    two = sorted(zip(pool.map(two_step, depth, chunksize=2), depth), key=lambda r: -round(r[0], 4))
    table.write(
        OUT / "two_step.xz",
        {"word": [words[o] for _, o in two], "entropy_two_step": ([h for h, _ in two], 10**4)},
    )


def measure_games(pool):
    """The slower strategies, on the 8 best openers of each ranking."""
    index = {w: i for i, w in enumerate(words)}
    measured, two = table.read(OUT / "openers.xz"), table.read(OUT / "two_step.xz")
    h_dictionary = entropy(patterns).round(4)

    def best(values):  # on a tie, the highest entropy
        return sorted(everything, key=lambda o: (values[o], -h_dictionary[o]))[:8]

    openers = [
        *best(-h_dictionary),
        *best(-entropy(patterns[:, secrets]).round(4)),
        *(index[w] for w in two["word"][:8]),
        *best(measured["steps_dictionary"]),
        *best(measured["steps_secrets"]),
    ]
    jobs = [(s, o) for s in STRATEGIES for o in dict.fromkeys(openers)]
    counts = np.array([np.bincount(g, minlength=13)[1:] for g in pool.map(play, jobs, chunksize=1)])
    table.write(
        OUT / "games.xz",
        {
            "strategy": [s for s, _ in jobs],
            "opener": [words[o] for _, o in jobs],
            **{str(n): (counts[:, n - 1], 1) for n in range(1, 13)},
        },
    )


if __name__ == "__main__":
    with mp.get_context("fork").Pool(WORKERS) as pool:
        {"openers": measure_openers, "games": measure_games}[sys.argv[1]](pool)
