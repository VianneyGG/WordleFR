"""Measure openers and strategies; write the tables of docs/data/. About three minutes on 8 cores.

python scripts/run_experiments.py
"""

import csv
import multiprocessing as mp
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
    "secrets": Solver(patterns, secrets),
    "secrets_any_word": Solver(patterns, secrets, any_word=True),
}


def two_step(opener):
    return two_step_entropy(patterns[:, :N_ANSWERS], opener)


def play(job):
    strategy, opener = job
    return STRATEGIES[strategy].steps(opener, secrets)


def write(name, header, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    h_dictionary, h_secrets = entropy(patterns), entropy(patterns[:, :N_ANSWERS])
    by_secrets, by_dictionary = np.argsort(-h_secrets), np.argsort(-h_dictionary)
    with mp.get_context("fork").Pool(WORKERS) as pool:
        # Playing only words that can still win is fast enough to try every opener.
        fast = {
            s: np.array(pool.map(play, [(s, o) for o in everything], chunksize=50))
            for s in ("dictionary", "secrets")
        }
        means = {s: games.mean(axis=1) for s, games in fast.items()}
        write(
            "openers.csv",
            ["word", "entropy_dictionary", "entropy_secrets", "steps_dictionary", "lost_dictionary",
             "steps_secrets", "lost_secrets"],
            [
                [words[o], f"{h_dictionary[o]:.4f}", f"{h_secrets[o]:.4f}"]
                + [x for s in fast for x in (f"{means[s][o]:.4f}", int((fast[s][o] > MAX_TURNS).sum()))]
                for o in by_dictionary
            ],
        )  # fmt: skip

        depth = by_secrets[:200]
        two = pool.map(two_step, depth, chunksize=2)
        write(
            "two_step.csv",
            ["word", "entropy_secrets", "entropy_two_step"],
            sorted(([words[o], f"{h_secrets[o]:.4f}", f"{t:.4f}"] for o, t in zip(depth, two)),
                   key=lambda r: -float(r[2])),
        )  # fmt: skip

        # The full search is slower: best openers of each ranking only.
        two_best = depth[np.argsort(two)[::-1]]
        few = [by_dictionary[:8], by_secrets[:8], two_best[:8]]
        few += [np.argsort(m)[:8] for m in means.values()]
        openers = list(dict.fromkeys(int(o) for ranking in few for o in ranking))
        rows = []
        for s in STRATEGIES:
            for o, games in zip(openers, pool.map(play, [(s, o) for o in openers], chunksize=1)):
                counts = np.bincount(games, minlength=13)[1:]
                rows.append(
                    [s, words[o], f"{games.mean():.4f}", games.max(), (games > MAX_TURNS).sum(), *counts]
                )
        write("games.csv", ["strategy", "opener", "mean_steps", "worst", "lost", *range(1, 13)], rows)


if __name__ == "__main__":
    main()
