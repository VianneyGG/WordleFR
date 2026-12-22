"""The page has its own copy of the solver in JavaScript: both must agree."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from wordlefr.entropy import entropy
from wordlefr.feedback import pattern_matrix
from wordlefr.lexicon import load
from wordlefr.solver import Solver

SOLVER_JS = Path(__file__).parent.parent / "assets" / "solver.js"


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
    solver = Solver(pattern_matrix(words, words), np.arange(400), any_word=True)
    lists = [list(range(start, start + size)) for size in (1, 2, 3, 6, 25, 60) for start in (0, 90, 200)]
    script = f"""
        const s = require({json.dumps(str(SOLVER_JS))}), words = {json.dumps(words)};
        console.log(JSON.stringify({json.dumps(lists)}.map(
            left => s.bestGuesses(words, left.map(i => words[i]), 5)[0].word)));
    """
    assert run_node(script) == [words[solver.next_guess(np.array(left))] for left in lists]
