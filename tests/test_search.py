"""The fast search is compared with a direct one that tries everything, on small lists of words."""

from functools import cache
from pathlib import Path

import numpy as np
import pytest

from wordlefr import table
from wordlefr.feedback import SOLVED, pattern_matrix
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.search import HUGE, best_guess, hard_part, lower_bound, solvable, undivided
from wordlefr.tree import build, replay

WORDS = load()[0]
FAMILY = [w for w in WORDS if w[1:] == "OUGE"][:5]


def lowest_total(patterns, group, depth):
    """Lowest total number of guesses, by trying every word at every turn."""

    @cache
    def total(left, depth):
        if not left:
            return 0
        if depth == 0:
            return np.inf
        best = np.inf
        for row in patterns.tolist():
            groups = {}
            for a in left:
                groups.setdefault(row[a], []).append(a)
            if len(groups) == 1 and SOLVED not in groups:
                continue
            groups.pop(SOLVED, None)
            best = min(best, len(left) + sum(total(tuple(g), depth - 1) for g in groups.values()))
        return best

    return total(tuple(group), depth)


def make_cases():
    rng = np.random.default_rng(1)
    for size in (2, 4, 6, 8):
        chosen = [str(w) for w in rng.choice(WORDS, 30, replace=False)]
        yield pattern_matrix(chosen, chosen), np.arange(size)
    # Words that differ by one letter are hard to tell apart, more or less depending on the other words.
    for others in ([], WORDS[:12], ["FUGUE", "BRAVE"]):
        chosen = FAMILY + others
        yield pattern_matrix(chosen, chosen), np.arange(len(chosen) if others else len(FAMILY))


CASES = list(make_cases())


@pytest.mark.parametrize("patterns, group", CASES)
@pytest.mark.parametrize("depth", [2, 3, 4])
def test_search_agrees_with_trying_everything(patterns, group, depth):
    expected = lowest_total(patterns, group.tolist(), depth)
    total, _ = best_guess(patterns, group, depth, len(patterns), HUGE)
    assert total == (HUGE if expected == np.inf else expected)
    assert solvable(patterns, group, depth) == (expected < np.inf)
    assert lower_bound(patterns, group) <= expected

    part = hard_part(patterns, group, depth, np.random.default_rng(0))
    assert (part is None) == (expected < np.inf)
    if part is not None:
        assert set(part) <= set(group) and lowest_total(patterns, part.tolist(), depth) == np.inf


def test_the_cases_include_groups_that_cannot_be_solved():
    results = {(d, solvable(p, g, d)) for p, g in CASES for d in (2, 3, 4)}
    assert {(2, False), (2, True), (3, False), (3, True)} <= results


def test_undivided():
    patterns = pattern_matrix(["ROUGE", "ZZZZZ"], ["ROUGE", "BOUGE", "GOUGE"])
    assert undivided(patterns, np.array([0, 1])).tolist() == [False, True]


@pytest.mark.parametrize(
    "name, n, depth, average",
    [("tree_common", N_ANSWERS, 5, 3.3515), ("tree_dictionary", len(WORDS), 6, 3.8212)],
)
def test_published_strategies_find_every_secret(name, n, depth, average):
    index = {w: i for i, w in enumerate(WORDS)}
    tree = table.read(Path(__file__).parent.parent / "docs" / "data" / f"{name}.xz")["guess"]
    guesses = sorted(set(tree))
    # Only the words played and the secrets matter, so the matrix can be smaller.
    rows = {w: i for i, w in enumerate(dict.fromkeys(WORDS[:n] + guesses))}
    patterns = pattern_matrix(list(rows), WORDS[:n])
    paths = replay(patterns, [rows[w] for w in tree], np.arange(n))
    assert index[tree[0]] == index["TARIE" if n == N_ANSWERS else "TARIS"]
    for secret, path in enumerate(paths):
        assert path[-1] == secret and len(path) <= depth
    assert sum(map(len, paths)) / n == pytest.approx(average, abs=5e-5)


def test_build_then_replay():
    patterns = pattern_matrix(WORDS[:200], WORDS[:200])
    tree = build(patterns, np.arange(200), 5, 10)
    paths = replay(patterns, tree, np.arange(200))
    total, first = best_guess(patterns, np.arange(200), 5, 10, HUGE)
    assert all(path[0] == first and path[-1] == a for a, path in enumerate(paths))
    assert sum(map(len, paths)) == total


def test_search_is_exact_up_to_its_limit():
    """Many small confusable lists: the search must find the optimum exactly when the limit allows it."""
    rng, unsolvable = np.random.default_rng(3), 0
    endings = ["AIRE", "OUGE", "ARES", "ILLE", "ANTE", "OIRE", "ENTE"]
    for _ in range(120):
        ends = rng.choice(endings, 2, replace=False)
        close = [w for w in WORDS if w[1:] in ends]
        chosen = [*rng.permutation(close)[:9], *rng.choice(WORDS, 3)]
        chosen = list(dict.fromkeys(map(str, chosen)))
        patterns, group = pattern_matrix(chosen, chosen), np.arange(min(9, len(chosen)))
        for depth in (3, 5):
            expected = lowest_total(patterns, group.tolist(), depth)
            if expected == np.inf:
                unsolvable += 1
                assert best_guess(patterns, group, depth, len(chosen), HUGE)[0] == HUGE
                continue
            for limit in (expected - 1, expected, expected + 1):
                total, _ = best_guess(patterns, group, depth, len(chosen), limit)
                assert total == (expected if limit >= expected else HUGE)
    assert 0 < unsolvable < 200
