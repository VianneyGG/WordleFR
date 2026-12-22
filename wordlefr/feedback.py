"""Wordle feedback, encoded as one integer from 0 to 242.

Each letter gets 0 (absent), 1 (misplaced) or 2 (well placed). The five digits are read in
base 3, first letter first, so all green is 242.
"""

import numpy as np

SOLVED = 242
POWERS = np.array([81, 27, 9, 3, 1], dtype=np.uint8)


def score(guess: str, answer: str) -> int:
    """Feedback for one guess. Repeated letters are coloured at most as often as in `answer`."""
    digits = [2 if g == a else 0 for g, a in zip(guess, answer)]
    left = [a for a, d in zip(answer, digits) if d == 0]
    for i, g in enumerate(guess):
        if digits[i] == 0 and g in left:
            digits[i] = 1
            left.remove(g)
    return int(np.dot(digits, POWERS.astype(int)))


def digits(code: int) -> list[int]:
    return [int(code) // int(p) % 3 for p in POWERS]


def encode(words) -> np.ndarray:
    """Words as an (n, 5) array of letter codes."""
    return np.frombuffer("".join(words).encode("ascii"), dtype=np.uint8).reshape(-1, 5)


def pattern_matrix(guesses, answers) -> np.ndarray:
    """`score` for every pair, as a (guesses, answers) uint8 array."""
    a = encode(answers)
    out = np.empty((len(guesses), len(answers)), dtype=np.uint8)
    for row, guess in zip(out, encode(guesses)):
        green = a == guess  # (answers, 5)
        free = ~green
        total = (green * (2 * POWERS)).sum(axis=1, dtype=np.uint8)
        for i in range(5):
            # Yellow: this copy of the letter is not green, and the answer still has an
            # uncoloured copy once the earlier non-green copies in the guess took theirs.
            available = (free & (a == guess[i])).sum(axis=1)
            earlier = sum((free[:, j] for j in range(i) if guess[j] == guess[i]), np.zeros(len(a), int))
            total += (free[:, i] & (earlier < available)) * POWERS[i]
        row[:] = total
    return out
