import itertools
import math
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from build_lexicon import expand, fold, read_suffixes

from wordlefr import table
from wordlefr.entropy import entropy, two_step_entropy
from wordlefr.feedback import SOLVED, digits, pattern_matrix, score
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.solver import Solver


@pytest.mark.parametrize(
    "guess, answer, expected",
    [
        ("ADIEU", "IDEAL", [1, 2, 1, 1, 0]),  # the example of the slides
        ("RAIES", "MERCI", [1, 0, 1, 1, 0]),
        ("TIREE", "MERCI", [0, 1, 2, 1, 0]),  # one E in MERCI: only the first E is coloured
        ("ELLES", "BELLE", [1, 1, 2, 1, 0]),
        ("ALLEE", "LIENS", [0, 1, 0, 1, 0]),
        ("NONNE", "ANNEE", [1, 0, 2, 0, 2]),  # green copies are served before yellow ones
    ],
)
def test_score(guess, answer, expected):
    assert digits(score(guess, answer)) == expected


def test_matrix_agrees_with_score_on_every_repeated_letter_case():
    words = ["".join(w) for w in itertools.product("AB", repeat=5)] + ["ABCDE", "CCABA", "EDCBA"]
    matrix = pattern_matrix(words, words)
    for (i, g), (j, a) in itertools.product(enumerate(words), repeat=2):
        assert matrix[i, j] == score(g, a), (g, a)


def test_entropy():
    # Feedbacks split 4 answers 2/1/1, then 4/0, then 1/1/1/1.
    patterns = np.array([[0, 0, 5, 9], [7, 7, 7, 7], [1, 2, 3, 4]], dtype=np.uint8)
    assert entropy(patterns) == pytest.approx([1.5, 0, 2])


def test_two_step_entropy():
    # The opener isolates one answer in four; the second guess then splits the other three 2/1.
    patterns = np.array([[0, 0, 0, 5], [1, 1, 2, 2], [1, 1, 1, 1]], dtype=np.uint8)
    first, second = entropy(np.array([[0, 0, 0, 5], [0, 0, 1, 1]], dtype=np.uint8))[0], math.log2(3) - 2 / 3
    assert first == pytest.approx(2 - 0.75 * math.log2(3))
    assert two_step_entropy(patterns, 0, np.arange(4)) == pytest.approx(first + 0.75 * second)


def naive_best(words, left, any_word):
    """Highest entropy, then a word that can win, then the most frequent: written without numpy."""

    def bits(guess):
        groups = Counter(score(guess, a) for a in left).values()
        return round(-sum(n / len(left) * math.log2(n / len(left)) for n in groups), 9)

    return max(words if any_word else left, key=lambda w: (bits(w), w in left))


@pytest.mark.parametrize("any_word", [False, True])
def test_next_guess_is_the_best_word(any_word):
    words = load()[0][:400]
    solver = Solver(pattern_matrix(words, words), np.arange(400), any_word)
    for size in (3, 4, 6, 10, 25, 60):
        for start in range(0, 300, 60):
            left = np.arange(start, start + size)
            expected = naive_best(words, [words[i] for i in left], any_word)
            assert words[solver.next_guess(left)] == expected


def test_two_moves_ahead_is_the_best_pair():
    words = load()[0][:300]
    patterns = pattern_matrix(words, words)
    solver = Solver(patterns, np.arange(300), any_word=True, two_moves=True)
    for start in range(0, 280, 40):
        left = np.arange(start, start + 12)
        chosen = two_step_entropy(patterns, solver.next_guess(left), left)
        greedy = Solver(patterns, np.arange(300), any_word=True).next_guess(left)
        assert chosen >= two_step_entropy(patterns, greedy, left)
        # Plain computation of the two-move score, one group at a time.
        groups = [[a for a in left if patterns[greedy, a] == c] for c in set(patterns[greedy, left])]
        after = sum(len(g) * entropy(patterns[:, g]).max() for g in groups) / len(left)
        expected = entropy(patterns[[greedy]][:, left])[0] + after
        assert two_step_entropy(patterns, greedy, left) == pytest.approx(expected)


def test_equal_splits_keep_the_most_frequent_word():
    # EPRIS and PIERS split this list equally well; floating-point noise used to pick PIERS.
    words = [w for w in load()[0] if w in {"TIERS", "ECRIS", "FIERS", "EPRIS", "PIERS", "PERIS"}]
    solver = Solver(pattern_matrix(words, words), np.arange(6))
    assert words[solver.next_guess(np.arange(6))] == "EPRIS"


def play(solver, opener, secret):
    """One game played naively, to check the tree in Solver.steps."""
    left, guess, turn = solver.possible, opener, 1
    while (code := solver.patterns[guess, secret]) != SOLVED:
        left = left[solver.patterns[guess, left] == code]
        guess, turn = solver.next_guess(left), turn + 1
    return turn


@pytest.mark.parametrize("any_word", [False, True])
def test_steps_match_games_played_one_by_one(any_word):
    words = load()[0][:300]
    solver = Solver(pattern_matrix(words, words), np.arange(300), any_word)
    secrets = np.arange(0, 300, 7)
    assert solver.steps(5, secrets).tolist() == [play(solver, 5, s) for s in secrets]


def test_any_word_escapes_a_trap():
    # Six words differing by one letter: candidates alone need up to six guesses.
    trap = ["BOUGE", "ROUGE", "COUGE", "GOUGE", "LOUGE", "VOUGE"]
    words = trap + ["CRABL", "VRAIC"]
    patterns, possible = pattern_matrix(words, words), np.arange(len(trap))
    narrow = Solver(patterns, possible).steps(0, possible)
    wide = Solver(patterns, possible, any_word=True).steps(0, possible)
    assert wide.max() < narrow.max()


def test_lexicon():
    words, frequency = load()
    assert len(words) == len(set(words)) > N_ANSWERS
    assert all(len(w) == 5 and w.isascii() and w.isalpha() and w.isupper() for w in words)
    assert (np.diff(frequency) <= 0).all() and frequency[N_ANSWERS - 1] > 0
    assert {"MERCI", "TARIE", "RAIES", "EPEES"} <= set(words)


def test_dictionary_expansion(tmp_path):
    aff = tmp_path / "mini.aff"
    aff.write_text("SFX a0 Y 2\nSFX a0 er e/S. er\nSFX a0 er ant er\nSFX S. Y 1\nSFX S. 0 s [^sxz]\n")
    rules = read_suffixes(aff)
    assert set(expand("aimer", ["a0"], rules)) == {"aimer", "aime", "aimes", "aimant"}
    assert set(expand("aimer", ["a0", "()"], rules)) == {"aime", "aimes", "aimant"}
    assert list(expand("bras", ["S."], rules)) == ["bras"]
    assert [fold(w) for w in ("épées", "œufs", "ça")] == ["EPEES", "OEUFS", "CA"]


def test_published_results_match_the_code():
    published = table.read(Path(__file__).parent.parent / "docs" / "data" / "openers.xz")
    words = load()[0]
    assert {len(column) for column in published.values()} == {len(words)}
    secrets = np.arange(N_ANSWERS)
    patterns = pattern_matrix(words[:N_ANSWERS], words[:N_ANSWERS])
    for opener in (0, 500):
        games = Solver(patterns, secrets).steps(opener, secrets)
        assert published["steps_secrets"][opener] == games.mean()
        assert published["lost_secrets"][opener] == (games > 6).sum()


def test_tables_keep_every_digit(tmp_path):
    texts, numbers = ["TARIE", "OS", "RAIES"], [2.57e-3, 0.0, -1.05e-8]
    table.write(
        tmp_path / "t.xz", {"text": texts, "number": (numbers, 10**10), "count": ([300, 7, 70000], 1)}
    )
    assert table.read(tmp_path / "t.xz") == {"text": texts, "number": numbers, "count": [300, 7, 70000]}
