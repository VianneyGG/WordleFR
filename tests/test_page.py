"""The page has its own copy of the solver in JavaScript: both must agree."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from wordlefr import table
from wordlefr.entropy import entropy
from wordlefr.feedback import pattern_matrix
from wordlefr.lexicon import N_ANSWERS, load
from wordlefr.solver import Solver
from wordlefr.tree import replay

ROOT = Path(__file__).parent.parent
SOLVER_JS = ROOT / "assets" / "solver.js"


def run_node(script):
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout
    return json.loads(out)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_javascript_solver_agrees_with_python():
    words = load()[0]
    guesses, answers = words[::50], words[::40]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))});
        const [guesses, answers] = {json.dumps([guesses, answers])};
        console.log(JSON.stringify([
            guesses.map(g => answers.map(a => s.score(g, a))), guesses.map(g => s.entropy(g, answers))]));
    """
    scores, bits = run_node(script)
    expected = pattern_matrix(guesses, answers)
    np.testing.assert_array_equal(scores, expected)
    np.testing.assert_allclose(bits, entropy(expected))


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_page_suggests_the_word_the_solver_plays():
    words = load()[0][:400]
    solver = Solver(pattern_matrix(words, words), np.arange(400), any_word=True, two_moves=True)
    lists = [list(range(start, start + size)) for size in (1, 2, 3, 6, 25, 60) for start in (0, 90, 200)]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(words)};
        console.log(JSON.stringify({json.dumps(lists)}.map(
            left => s.advice(words, left.map(i => words[i]), 5).best[0].word)));
    """
    assert run_node(script) == [words[solver.next_guess(np.array(left))] for left in lists]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_whole_games_with_the_advice_of_the_page():
    words = load()[0]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(words)};
        const known = new Map(), problems = [];
        for (let i = 0; i < {N_ANSWERS}; i += 20) {{
            const secret = words[i];
            let guess = "TARIE", left = words, turn = 1, path = "";
            while (guess !== secret && turn <= 6) {{
                const code = s.score(guess, secret);
                path += guess + code;
                left = left.filter(w => s.score(guess, w) === code);
                if (!left.includes(secret)) problems.push(secret + " was ruled out");
                if (!known.has(path)) known.set(path, s.advice(words, left, 6 - turn));
                const {{ best, possible }} = known.get(path);
                if (possible.length !== Math.min(5, left.length)) problems.push(secret + ": words missing");
                if (possible.some(p => !left.includes(p.word))) problems.push(secret + ": impossible word");
                if (best.some(b => b.canWin !== left.includes(b.word))) problems.push(secret + ": label");
                guess = best[0].word;
                turn++;
            }}
            if (turn > 6) problems.push(secret + " was not found");
        }}
        console.log(JSON.stringify(problems));
    """
    assert run_node(script) == []


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_last_guess_is_always_a_word_that_can_win():
    # Six words that differ by one letter: a word outside the list separates them better.
    words, left = load()[0], ["ROUGE", "BOUGE", "GOUGE", "VOUGE", "DOUGE", "FOUGE"]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(words)};
        console.log(JSON.stringify([4, 1].map(n => s.advice(words, {json.dumps(left)}, n))));
    """
    early, last = run_node(script)
    assert not early["best"][0]["canWin"]
    assert {p["word"] for p in early["possible"]} <= set(left)
    assert [b["word"] for b in last["best"]] == left[:5]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_a_possible_secret_wins_a_tie_over_two_moves():
    # After RAIES and MORDU. GENRE separates the four words at once, but playing one of them
    # needs two guesses on average too, and may win now.
    left = ["URNES", "CRUES", "GRUES", "UREES"]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(load()[0])};
        console.log(JSON.stringify(s.advice(words, {json.dumps(left)}, 4)));
    """
    result = run_node(script)
    assert [b["word"] for b in result["best"][:4]] == left
    assert {p["word"] for p in result["possible"]} == set(left)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_page_reads_the_same_data_as_python():
    script = (
        (ROOT / "assets" / "data.js").read_text()
        + f"""
        const {{ unpack }} = require({json.dumps(str(ROOT / "assets" / "unpack.js"))});
        Promise.all(Object.values(PACKED).map(unpack)).then(t => console.log(JSON.stringify(t)));
    """
    )
    openers, games, common, dictionary = run_node(script)
    words, data = load()[0], ROOT / "docs" / "data"
    assert openers["word"] == words
    assert openers["steps"] == table.read(data / "openers.xz")["steps_dictionary"]
    np.testing.assert_allclose(openers["bits"][:20], entropy(pattern_matrix(words[:20], words)), atol=5.1e-3)
    assert games == table.read(data / "games.xz")
    assert common == table.read(data / "tree_common.xz")
    assert dictionary == table.read(data / "tree_dictionary.xz")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("name, n, longest", [("tree_common", N_ANSWERS, 5), ("tree_dictionary", 7130, 6)])
def test_page_plays_the_planned_strategies_like_python(name, n, longest):
    words = load()[0]
    tree = table.read(ROOT / "docs" / "data" / f"{name}.xz")["guess"]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(words[:n])};
        const games = s.replayTree({json.dumps(tree)}, words);
        console.log(JSON.stringify(words.map(w => games.get(w))));
    """
    index = {w: i for i, w in enumerate(words)}
    paths = replay(pattern_matrix(words, words[:n]), [index[w] for w in tree], np.arange(n))
    games = run_node(script)
    assert games == [[words[g] for g in path] for path in paths]
    assert max(map(len, games)) == longest
