"""The word list. The first `N_ANSWERS` words, the most frequent ones, are the secret words."""

from pathlib import Path

import numpy as np

from wordlefr import table

WORDS = Path(__file__).parent.parent / "data" / "words.xz"
N_ANSWERS = 2000


def load() -> tuple[list[str], np.ndarray]:
    """All accepted words, most frequent first, and their frequencies."""
    columns = table.read(WORDS)
    return columns["word"], np.array(columns["frequency"])
