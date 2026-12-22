"""Build data/words.csv: every French 5-letter word with its frequency.

Word forms come from the Hunspell French dictionary (Grammalecte, MPL 2.0), whose
suffix rules are expanded here. Frequencies come from the `wordfreq` package.
Accents are dropped, as in the French Wordle: "épées" and "epees" are one word.

    python scripts/build_lexicon.py /usr/share/hunspell/fr_FR
"""

import csv
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).parent.parent / "data" / "words.csv"


def flags(text):
    """Flags are two characters each (`FLAG long` in the .aff file)."""
    return [text[i : i + 2] for i in range(0, len(text), 2)]


def read_suffixes(aff_path):
    rules = defaultdict(list)
    for line in aff_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "SFX":
            _, flag, strip, affix, condition = parts[:5]
            affix, _, more = affix.partition("/")
            strip, affix = ("" if x == "0" else x for x in (strip, affix))
            rules[flag].append((strip, affix, flags(more), re.compile(condition + "$")))
    return rules


def expand(stem, stem_flags, rules, depth=2):
    if "()" not in stem_flags:  # NEEDAFFIX: the bare form is not a word
        yield stem
    if depth == 0:
        return
    for flag in stem_flags:
        for strip, affix, more, condition in rules.get(flag, ()):
            if stem.endswith(strip) and condition.search(stem):
                form = stem[: len(stem) - len(strip)] + affix
                yield from expand(form, more, rules, depth - 1)


def fold(word):
    word = word.replace("œ", "oe").replace("æ", "ae")
    decomposed = unicodedata.normalize("NFD", word)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).upper()


def main(dictionary):
    from wordfreq import word_frequency

    rules = read_suffixes(Path(dictionary + ".aff"))
    spellings = defaultdict(set)
    for line in Path(dictionary + ".dic").read_text(encoding="utf-8").splitlines()[1:]:
        entry = line.split()[0] if line.split() else ""
        stem, _, stem_flags = entry.partition("/")
        # Lower-case entries only: proper nouns are capitalised in the dictionary.
        if not stem.isalpha() or not stem.islower() or "{}" in flags(stem_flags):
            continue
        for form in expand(stem, flags(stem_flags), rules):
            if re.fullmatch("[A-Z]{5}", fold(form)):
                spellings[fold(form)].add(form)

    rows = [(w, sum(word_frequency(s, "fr") for s in forms)) for w, forms in spellings.items()]
    rows.sort(key=lambda r: (-r[1], r[0]))
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["word", "frequency"])
        writer.writerows((w, f"{p:.3g}") for w, p in rows)
    print(f"{len(rows)} words, {sum(p > 0 for _, p in rows)} with a frequency -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
