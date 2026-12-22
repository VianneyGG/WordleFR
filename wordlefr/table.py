"""Small tables in very small files: `python -m wordlefr.table data/words.xz` prints one as CSV.

Similar bytes are put side by side before xz: a text column is stored letter position by letter
position, a number column as whole numbers (value x scale), or as the steps between them when that
is smaller, lowest bytes first. No digit is lost.
"""

import csv
import json
import lzma
import sys
from pathlib import Path

import numpy as np

XZ = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "lc": 0, "lp": 0, "pb": 0}]


def xz(data: bytes) -> bytes:
    return lzma.compress(data, check=lzma.CHECK_CRC32, filters=XZ)


def encode_numbers(values, scale):
    """Column description and bytes. The sign goes in the lowest bit, so small steps are small numbers."""
    whole = np.array([round(float(v) * scale) for v in values])
    options = []
    for steps in (False, True):
        v = np.diff(whole, prepend=0) if steps else whole
        v = (v << 1) ^ (v >> 63)
        width = max(1, (int(v.max()).bit_length() + 7) // 8)
        body = v.astype("<u8").view(np.uint8).reshape(-1, 8)[:, :width].T.tobytes()
        options.append(({"scale": scale, "steps": steps, "width": width}, body))
    return min(options, key=lambda o: len(xz(o[1])))


def encode_text(values):
    letters = max(map(len, values))
    padded = [v.ljust(letters) for v in values]
    return {"letters": letters}, "".join(map("".join, zip(*padded, strict=True))).encode("ascii")


def pack(columns) -> bytes:
    """`columns` maps a name to a list of texts, or to (numbers, scale)."""
    head, body, rows = [], b"", 0
    for name, column in columns.items():
        numbers = isinstance(column, tuple)
        kind, data = encode_numbers(*column) if numbers else encode_text(column)
        rows = len(column[0] if numbers else column)
        head.append([name, kind])
        body += data
    return json.dumps({"rows": rows, "columns": head}, separators=(",", ":")).encode() + b"\n" + body


def unpack(data: bytes) -> dict[str, list]:
    head, body = data.split(b"\n", 1)
    head, columns, at = json.loads(head), {}, 0
    n = head["rows"]
    for name, kind in head["columns"]:
        size = n * (kind.get("letters") or kind["width"])
        part, at = body[at : at + size], at + size
        if "letters" in kind:
            text = part.decode("ascii")
            columns[name] = [text[i::n].rstrip() for i in range(n)]
            continue
        planes = np.frombuffer(part, np.uint8).reshape(-1, n).astype(np.int64)
        v = sum(plane << (8 * k) for k, plane in enumerate(planes))
        v = (v >> 1) ^ -(v & 1)
        v = np.cumsum(v) if kind["steps"] else v
        columns[name] = (v if kind["scale"] == 1 else v / kind["scale"]).tolist()
    return columns


def write(path: Path, columns) -> None:
    path.write_bytes(xz(pack(columns)))


def read(path: Path) -> dict[str, list]:
    return unpack(lzma.decompress(path.read_bytes()))


if __name__ == "__main__":
    table = read(Path(sys.argv[1]))
    writer = csv.writer(sys.stdout)
    writer.writerow(table)
    writer.writerows(zip(*table.values(), strict=True))
