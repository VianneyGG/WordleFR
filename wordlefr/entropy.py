"""Expected information of a guess, in bits."""

import numpy as np

N_PATTERNS = 243


def bucket_sizes(patterns: np.ndarray) -> np.ndarray:
    """Number of answers behind each feedback, as a (guesses, 243) array."""
    n = len(patterns)
    index = patterns + N_PATTERNS * np.arange(n, dtype=np.int64)[:, None]
    return np.bincount(index.ravel(), minlength=n * N_PATTERNS).reshape(n, N_PATTERNS)


def entropy(patterns: np.ndarray) -> np.ndarray:
    """Entropy of the feedback of each guess (rows) when all answers (columns) are equally likely.

    Rounded so that equal splits give equal values: `argmax` then keeps the most frequent word.
    """
    p = bucket_sizes(patterns) / patterns.shape[1]
    return -np.sum(p * np.log2(p, out=np.zeros_like(p), where=p > 0), axis=1).round(9)


def best_entropy(patterns: np.ndarray, left: np.ndarray) -> float:
    """Highest entropy any word can reach when the answer is one of `left`."""
    n = len(left)
    if n == 1:
        return 0.0
    inside = np.sort(patterns[np.ix_(left, left)], axis=1)
    if (inside[:, 1:] != inside[:, :-1]).all(axis=1).any():
        return round(float(np.log2(n)), 9)  # one word separates all the others: the maximum
    rows = patterns[:, left]
    if n > 24:
        return float(entropy(rows).max())
    # Same value as `entropy`, faster for a short list: each answer shares its feedback with `same`.
    same = (rows[:, :, None] == rows[:, None, :]).sum(axis=2)
    return round(float(np.log2(n) - np.log2(same).mean(axis=1).min()), 9)


def two_step_entropy(patterns: np.ndarray, guess: int, left: np.ndarray) -> float:
    """Entropy of `guess` plus the average entropy of the best guess that follows it."""
    row = patterns[guess, left]
    groups = [left[row == code] for code in np.unique(row)]
    after = sum(len(group) * best_entropy(patterns, group) for group in groups) / len(left)
    return round(float(entropy(row[None])[0] + after), 9)
