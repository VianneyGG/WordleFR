"""Pack the word list and docs/data/ into assets/data.js, so index.html opens without a server.

The bytes of `wordlefr.table`, compressed with deflate because browsers can read it, then written as text.
"""

import base64
import zlib
from pathlib import Path

from wordlefr import table
from wordlefr.entropy import entropy
from wordlefr.feedback import pattern_matrix
from wordlefr.lexicon import N_ANSWERS, load

ROOT = Path(__file__).parent.parent


def deflate(columns):
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    data = compressor.compress(table.pack(columns)) + compressor.flush()
    return base64.b85encode(data).decode()


words, _ = load()
steps = table.read(ROOT / "docs" / "data" / "openers.xz")["steps_dictionary"]
# The page shows entropies with two decimals.
openers = {"word": words, "bits": (entropy(pattern_matrix(words, words)), 10**2), "steps": (steps, N_ANSWERS)}
games = table.read(ROOT / "docs" / "data" / "games.xz")
games = {k: v if isinstance(v[0], str) else (v, 1) for k, v in games.items()}
out = ROOT / "assets" / "data.js"
tables = {"openers": openers, "games": games}
for name in ("tree_common", "tree_dictionary"):
    tables[name] = table.read(ROOT / "docs" / "data" / f"{name}.xz")
packed = ",\n".join(f'{name}: "{deflate(columns)}"' for name, columns in tables.items())
out.write_text(f"const SECRETS = {N_ANSWERS}, PACKED = {{\n{packed}}};\n")
print(f"{out}: {out.stat().st_size} bytes")
