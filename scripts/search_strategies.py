"""Strategies that solve every secret in a guaranteed number of guesses, and proofs of their limits.

    python -m scripts.search_strategies trees      # best strategies found, into docs/data: 2 minutes
    python -m scripts.search_strategies average    # proof of the lowest average, 2,000 secrets: 5 minutes
    python -m scripts.search_strategies worst      # proof that 4 guesses are not enough: 45 minutes
    python -m scripts.search_strategies fixed      # words played in advance, whatever the colours: 2 minutes

The times are for a computer with 22 threads.
"""

import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

from wordlefr import table
from wordlefr.feedback import pattern_matrix
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.search import HUGE, best_guess, hard_part, lower_bound, undivided
from wordlefr.tree import build, groups_after, replay

OUT = Path(__file__).parent.parent / "docs" / "data"
WORKERS = max(1, mp.cpu_count() - 4)
# name: number of secrets, first word, guesses allowed, guesses tried at each turn
TREES = {"tree_common": (N_ANSWERS, "TARIE", 5, 60), "tree_dictionary": (7130, "TARIS", 6, 20)}
# Fixed words found by a random search, then the best play found: number of secrets, words, guesses allowed
FIXED = [
    (N_ANSWERS, "SORTE CALIN", 5),
    (N_ANSWERS, "PAINS CULOT GERME", 6),
    (N_ANSWERS, "TABES COLIN PEDUM GREVE", 6),
    (N_ANSWERS, "TARIR COLIN PEDUM BIGRE FEVES", 7),
    (N_ANSWERS, "TRAIT POLYS DRAME GAMBE VEUFS SKONS CURER AMISH", 9),
    (7130, "GRIPS DONUT CALME", 6),
    (7130, "GAVAS DONUT CALME BIPER", 7),
    (7130, "UNITE NYLON CAGUA DRAPS BEZEF VETIT SIKHS LORRY JUMBO EXCLU KILOS", 12),
]

words, _ = load()
index = {w: i for i, w in enumerate(words)}
dictionary = pattern_matrix(words, words)
common = np.ascontiguousarray(dictionary[:, :N_ANSWERS])


def patterns_for(n):
    return common if n == N_ANSWERS else dictionary


def subtree(job):
    n, group, depth, width = job
    return build(patterns_for(n), group, depth, width)


def trees(pool):
    for name, (n, opener, depth, width) in TREES.items():
        patterns, secrets, first = patterns_for(n), np.arange(n), index[opener]
        jobs = [(n, group, depth - 1, width) for _, group in groups_after(patterns, first, secrets)]
        tree = [first, *(g for part in pool.map(subtree, jobs, chunksize=1) for g in part)]
        table.write(OUT / f"{name}.xz", {"guess": [words[g] for g in tree]})
        games = np.array([len(path) for path in replay(patterns, tree, secrets)])
        counts = np.bincount(games)[1:]
        print(f"{name}: {opener}, {len(tree)} guesses stored, average {games.mean():.4f}, by length {counts}")


def cheaper(job):
    """The lowest total for an opener if it is at most `limit`, trying every word at every turn."""
    opener, limit = job
    groups = sorted((g for _, g in groups_after(common, opener, np.arange(N_ANSWERS))), key=len)
    floors = [lower_bound(common, g) for g in groups]
    total = N_ANSWERS + sum(floors)
    for group, floor in zip(groups, floors):
        if total > limit:
            return None
        # No real limit on the number of guesses: a useful guess always splits the group.
        cost, _ = best_guess(common, group, len(group), len(words), limit - total + floor)
        total += cost - floor
    return total if total <= limit else None


def average(pool):
    """Openers whose lower bound is above the best strategy need no search."""
    tree = [index[w] for w in table.read(OUT / "tree_common.xz")["guess"]]
    best = sum(len(path) for path in replay(common, tree, np.arange(N_ANSWERS)))
    totals = pool.imap_unordered(cheaper, [(o, best - 1) for o in range(len(words))])
    better = [t for t in totals if t is not None]
    print(f"openers that can average less than {best / N_ANSWERS}: {len(better)}", better)


def hard_group(opener):
    """Secrets with the same feedback that three more guesses cannot always solve, or None."""
    rng = np.random.default_rng(opener)
    for _, group in sorted(groups_after(common, opener, np.arange(N_ANSWERS)), key=lambda g: -len(g[1])):
        part = hard_part(common, group, 3, rng)
        if part is not None:
            for _ in range(2):  # a second pass finds a smaller part, which rules out more openers
                part = hard_part(common, part, 3, rng)
            return part
    return None


def worst(pool):
    left, running, solved, start = np.ones(len(words), bool), {}, [], time.time()
    queue = iter(np.random.default_rng(0).permutation(len(words)))
    n_groups = 0
    while left.any():
        while len(running) < WORKERS and (opener := next((o for o in queue if left[o]), None)) is not None:
            running[opener] = pool.apply_async(hard_group, (opener,))
        for opener in [o for o, r in running.items() if r.ready()]:
            group = running.pop(opener).get()
            left[opener] = False
            if group is None:
                solved.append(words[opener])
                continue
            n_groups += 1
            left &= ~undivided(common, group)
            if n_groups % 100 == 0:
                print(f"{time.time() - start:.0f} s: {left.sum()} openers left", flush=True)
        time.sleep(0.01)
    print(f"{n_groups} hard groups; openers that may solve everything in 4 guesses: {solved or 'none'}")


def fixed(_):
    for n, text, depth in FIXED:
        patterns, groups, total = patterns_for(n), [np.arange(n)], 0
        for word in text.split():
            total += sum(map(len, groups))
            groups = [left for g in groups for _, left in groups_after(patterns, index[word], g)]
        costs = [best_guess(patterns, g, depth - len(text.split()), 20, HUGE)[0] for g in groups]
        found = "not found" if HUGE in costs else f"average {(total + sum(costs)) / n:.3f}"
        print(f"{n} secrets, {text}: {len(groups)} groups, at most {depth} guesses: {found}", flush=True)


if __name__ == "__main__":
    with mp.get_context("fork").Pool(WORKERS) as workers:
        {"trees": trees, "average": average, "worst": worst, "fixed": fixed}[sys.argv[1]](workers)
