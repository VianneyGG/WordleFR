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


def two_step_entropy(patterns: np.ndarray, opener: int) -> float:
    """Entropy of `opener` plus the expected entropy of the best second guess."""
    row = patterns[opener]
    total = entropy(patterns[opener : opener + 1])[0]
    for code in np.unique(row):
        inside = row == code
        if inside.sum() > 1:
            total += inside.mean() * entropy(patterns[:, inside]).max()
    return float(total)
