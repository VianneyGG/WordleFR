# WordleFR

**Which first word is best in French Wordle? An entropy-based solver, measured on every possible opener.**

The solver plays the word that is expected to bring the most information. I tried all 7,130 five-letter words of a French dictionary as openers, each against the 2,000 most common words as secrets.

Solo project, started for my TIPE (the research project of the French preparatory classes) and presented in 2024. To play against the solver, open [`index.html`](index.html) in a browser (no build step). Notebook with the method and every figure: [`notebooks/wordlefr.ipynb`](notebooks/wordlefr.ipynb).

## Results

- **TARIS is a very good opener, but not the only one.** It has the lowest average of the 30 openers tried with the full strategy: 3.66 guesses. TARIE needs 3.68. In the simpler setting of section 2, 145 openers are within 0.05 guesses of the lowest average.
- **The highest entropy does not give the shortest games.** RAIES has the highest entropy (6.35 bits), yet 508 openers beat it. Over all openers, entropy and average number of guesses have a correlation of -0.79; the link is much weaker among the best ones.
- **Playing a word that cannot win avoids every loss.** Starting with TARIS, a solver that plays only words that can still win loses 19 games out of 2,000. Allowed to play any word, it loses none.
- **Five guesses are enough for the 2,000 common words.** A strategy planned in advance, starting with TARIE, finds each of them in at most 5 guesses, 3.35 on average. No strategy has a lower average or a shorter longest game. For the whole dictionary, the best one found needs at most 6.
- **Looking two moves ahead helps a little.** It saves 0.06 guesses on average over the 30 openers, and saves some for each of them.

## 1. Entropy of a guess

A guess gets one of 243 patterns of colours, and each pattern keeps part of the dictionary. A pattern shared by a fraction $p$ of the words brings $-\log_2 p$ bits: one bit halves the list. The entropy of a guess $M$ is the average over all words that can still be the secret:

$$H(M) = -\sum_{\varepsilon} p_\varepsilon \log_2 p_\varepsilon$$

The basic solver plays the word with the highest entropy at each turn. On a tie it prefers a word that can win, then the most frequent.

The full solver looks two moves ahead. It adds to the entropy of a guess the average entropy of the best guess that can follow, over the groups the first one makes. To stay fast, it compares only the 20 words with the highest entropy and the 20 best words that can still win. This is the solver of the page.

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

## 3. Six ways to play

![Number of guesses for six strategies, starting with TARIS](assets/strategies.svg)

Starting with TARIS:

| Words believed possible | Words it may play | Moves ahead | Average guesses | Lost out of 2,000 |
|---|---|---|---|---|
| whole dictionary | those that can win | 1 | 3.718 | 19 |
| whole dictionary | any | 1 | 3.712 | 0 |
| whole dictionary | any | 2 | 3.661 | 0 |
| the 2,000 secrets | those that can win | 1 | 3.468 | 11 |
| the 2,000 secrets | any | 1 | 3.361 | 0 |
| the 2,000 secrets | any | 2 | 3.407 | 0 |

A word already ruled out cannot win, but it can separate words that differ by one letter, which otherwise have to be tried one by one.

With the whole dictionary, the second move ahead saves 0.057 guesses on average over the 30 openers (0.022 to 0.098). When the solver knows the 2,000 secrets, it makes games 0.038 guesses longer. More information after two guesses is not the same as fewer guesses.

## 4. Every word in a guaranteed number of guesses

The strategies above choose one guess at a time. Here the whole game is planned: a decision tree gives the next word for every possible feedback, and the search minimises the average while keeping the longest game under a limit.

| Secrets | First word | Longest game | Average guesses | Is it the best possible? |
|---|---|---|---|---|
| 2,000 common words | TARIE | 5 | 3.3515 | **yes, both proven** |
| whole dictionary, 7,130 words | TARIS | 6 | 3.821 | best found; 5 is neither found nor excluded |

A guarantee holds only for its own list: a secret outside the 2,000 words may take longer with the first strategy.

**The proofs** (`scripts/search_strategies.py`). A group of *n* words needs at least 2*n* - 1 more guesses. This leaves 265 other first words that could do better than TARIE, and trying every word at every turn finds nothing lower than 3.3515 for any of them. For the longest game, the script looks, after each of the 7,130 first words, for a group of secrets that three more guesses cannot always solve. It finds one every time, so 4 guesses are never enough. This also holds for the whole dictionary, which contains these 2,000 words.

**A fixed list of words.** Playing the same words whatever the colours is simpler, but slower. The table gives the best lists found, not proven optimal. After the fixed words, the play is free again.

| Secrets | Fixed words | Longest game | Average guesses |
|---|---|---|---|
| 2,000 | SORTE CALIN | 5 | 3.564 |
| 2,000 | PAINS CULOT GERME | 6 | 4.152 |
| 2,000 | TRAIT POLYS DRAME GAMBE VEUFS SKONS CURER AMISH | 9 | 8.993 |
| 7,130 | GRIPS DONUT CALME | 6 | 4.354 |
| 7,130 | UNITE NYLON CAGUA DRAPS BEZEF VETIT SIKHS LORRY JUMBO EXCLU KILOS | 12 | 11.991 |

The 8-word and 11-word lists give a different set of colours for every secret of their list, so the secret is always known at the next guess.

## 5. Compared with 2024

The code of the 2024 version was lost, and its word lists with it. This version was rewritten in 2026 from the [slides](docs/tipe-2024/slides.pdf) (in French) and from the [measurements](docs/tipe-2024/steps.csv) that remained. The averages are not comparable, because the word lists differ, but the main findings agree:

- RAIES has the highest entropy over the full dictionary in both versions.
- Of the 20 openers measured in the remaining file, TARIS had the lowest average (4.05 guesses). It ranks 9th of 7,130 here.
- With a short list of secrets, RIANT came first in 2024. It ranks 9th here.

New in this version: the average is measured for every opener, the solver can play words that cannot win, and it looks two moves ahead during the game, not only to rank first words.

## 6. Limits

- The secrets are the 2,000 most frequent words, not the list of a real Wordle site.
- The strategies that may play any word are slower to run, so they were measured on 30 openers taken from the top of each ranking.
- Only the strategy of section 4 for the 2,000 common words is proven optimal. The entropy strategies are not: entropy is a guide to short games, not their length.
- The averages count games beyond six guesses. The page plays only possible words on the last guess; the measured strategies do not.

## Run it

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest                                      # tests
uv run python -m scripts.run_experiments openers   # every opener, about 5 minutes on 8 cores
uv run python -m scripts.run_experiments games     # the six strategies, about 5 minutes
uv run python -m scripts.search_strategies trees   # section 4; `average` and `worst` run the proofs
uv run python -m scripts.build_page_data           # data of index.html
```

| Path | Content |
|---|---|
| `wordlefr/` | feedback, entropy, solver, guaranteed strategies, compressed tables |
| `scripts/` | word list, measurements, page data |
| `data/` | word list, with its sources and licences |
| `docs/data/` | measured results, compressed: `uv run python -m wordlefr.table docs/data/games.xz` prints a table as CSV |
| `docs/tipe-2024/` | slides and results of the 2024 version |
| `index.html`, `assets/` | the page and its figures |
