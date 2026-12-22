# WordleFR

**Which first word is best in French Wordle? An entropy-based solver, measured on every possible opener.**

The solver plays the word that is expected to bring the most information. I tried all 7,130 five-letter words of a French dictionary as openers, each against the 2,000 most common words as secrets.

Solo project, started for my TIPE (the research project of the French preparatory classes) and presented in 2024. To play against the solver, open [`index.html`](index.html) in a browser (no build step). Notebook with the method and every figure: [`notebooks/wordlefr.ipynb`](notebooks/wordlefr.ipynb).

## Results

- **TARIE is a very good opener, but not the only one.** It has the best two-guess entropy, and the lowest average of the 30 openers tried with the full strategy: 3.70 guesses. In the simpler setting of section 2, 145 openers are within 0.05 guesses of the lowest average.
- **The highest entropy does not give the shortest games.** RAIES has the highest entropy (6.35 bits), yet 508 openers beat it. Over all openers, entropy and average number of guesses have a correlation of -0.79; the link is much weaker among the best ones.
- **Playing a word that cannot win avoids every loss.** Starting with TARIE, a solver that plays only words that can still win loses 23 games out of 2,000. Allowed to play any word, it loses none.

## 1. Entropy of a guess

A guess gets one of 243 patterns of colours, and each pattern keeps part of the dictionary. A pattern shared by a fraction $p$ of the words brings $-\log_2 p$ bits: one bit halves the list. The entropy of a guess $M$ is the average over all words that can still be the secret:

$$H(M) = -\sum_{\varepsilon} p_\varepsilon \log_2 p_\varepsilon$$

The solver is greedy: at each turn it plays the word with the highest entropy, and on a tie a word that can win, then the most frequent.

## 2. Entropy against games played

![Average number of guesses against entropy of the first word, for the 7,130 openers](assets/entropy_vs_steps.svg)

| Opener | Entropy (bits) | Average guesses | Lost out of 2,000 |
|---|---|---|---|
| SITAR (lowest average) | 5.95 | 3.703 | 13 |
| TARIS | 6.14 | 3.718 | 19 |
| TARIE | 6.29 | 3.732 | 23 |
| RAIES (highest entropy) | 6.35 | 3.786 | 30 |
| ADIEU | 5.20 | 3.921 | 34 |
| KAYAK (highest average) | 2.66 | 4.459 | 71 |

Here the solver believes any dictionary word can be the secret and plays only words that can still win. The gap between TARIE and SITAR is not resolved: +0.029 guesses, 95% interval -0.010 to +0.069. The gap for RAIES is: +0.083, from +0.040 to +0.123.

Adding the entropy of the best second guess ranks openers better. Among the 200 openers with the highest entropy, its correlation with the average number of guesses is -0.62, against -0.37 for the entropy of the first guess alone. Both are computed over the 2,000 secrets.

## 3. Four ways to play

![Number of guesses for four strategies, starting with TARIE](assets/strategies.svg)

The strategies differ on two points: the words the solver believes possible, and whether it may play a word already ruled out. Such a word cannot win, but it can separate words that differ by one letter, which otherwise have to be tried one by one.

## 4. Compared with 2024

The code of the 2024 version was lost, and its word lists with it. This version was rewritten in 2026 from the [slides](docs/tipe-2024/slides.pdf) (in French) and from the [measurements](docs/tipe-2024/steps.csv) that remained. The averages are not comparable, because the word lists differ, but the main findings agree:

- RAIES has the highest entropy over the full dictionary in both versions.
- Of the 20 openers measured in the remaining file, TARIS had the lowest average (4.05 guesses). It ranks 9th of 7,130 here.
- With a short list of secrets, RIANT came first in 2024. It ranks 9th here.

New in this version: the average is measured for every opener, and the solver can play words that cannot win.

## 5. Limits

- The secrets are the 2,000 most frequent words, not the list of a real Wordle site.
- The strategies that may play any word are slower to run, so they were measured on 30 openers taken from the top of each ranking.
- The solver is greedy. Neither it nor the two-guess score is proven optimal.

## Run it

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest                                      # tests
uv run python -m scripts.run_experiments           # tables in docs/data/, about 5 minutes on 8 cores
uv run python -m scripts.build_page_data           # data of index.html
```

| Path | Content |
|---|---|
| `wordlefr/` | feedback, entropy, solver |
| `scripts/` | word list, measurements, page data |
| `data/` | word list, with its sources and licences |
| `docs/data/` | measured results |
| `docs/tipe-2024/` | slides and results of the 2024 version |
| `index.html`, `assets/` | the page and its figures |
