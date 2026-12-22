"""The word list. The first `N_ANSWERS` words, the most frequent ones, are the secret words."""

import csv
from pathlib import Path

import numpy as np

WORDS_CSV = Path(__file__).parent.parent / "data" / "words.csv"
N_ANSWERS = 2000


def load() -> tuple[list[str], np.ndarray]:
    """All accepted words, most frequent first, and their frequencies."""
    with WORDS_CSV.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["word"] for r in rows], np.array([float(r["frequency"]) for r in rows])
