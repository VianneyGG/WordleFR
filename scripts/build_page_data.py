"""Pack the word list and docs/data/ into assets/data.js, so index.html opens without a server."""

import csv
import json
from pathlib import Path

from wordlefr.lexicon import N_ANSWERS, load

ROOT = Path(__file__).parent.parent


def read(name):
    with (ROOT / "docs" / "data" / name).open() as f:
        return list(csv.DictReader(f))


words, _ = load()
openers = {r["word"]: r for r in read("openers.csv")}
data = {
    "words": "".join(words),
    "secrets": N_ANSWERS,
    "bits": [round(float(openers[w]["entropy_dictionary"]), 4) for w in words],
    "steps": [round(float(openers[w]["steps_dictionary"]), 3) for w in words],
    "games": [
        {"strategy": r["strategy"], "opener": r["opener"], "mean": float(r["mean_steps"]),
         "lost": int(r["lost"]), "counts": [int(r[str(n)]) for n in range(1, 13)]}
        for r in read("games.csv")
    ],
}  # fmt: skip
out = ROOT / "assets" / "data.js"
out.write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(f"{out}: {out.stat().st_size // 1024} KB")
