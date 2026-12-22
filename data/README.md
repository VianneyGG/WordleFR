# words.xz

Compressed; `uv run python -m wordlefr.table data/words.xz` prints it as CSV.

7,130 French words of five letters, most frequent first, without accents. Built by `scripts/build_lexicon.py`. The first 2,000 are used as secret words.

| Column | Source | Licence |
|---|---|---|
| `word` | word forms of the Hunspell French dictionary, "toutes variantes" 7.7, by Olivier R. ([Grammalecte](https://grammalecte.net/)), proper nouns removed | MPL 2.0 |
| `frequency` | sum of the frequencies of the accented spellings in [`wordfreq`](https://github.com/rspeer/wordfreq) 3.1.1, by Robyn Speer | CC BY-SA 4.0 |
