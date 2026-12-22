"""A complete strategy: which word to play after each feedback, whatever the secret.

A tree is the list of its guesses, first the guess itself, then the guesses after each feedback, from
the lowest code to the highest. When one or two secrets are left there is nothing to choose: they are
played in order, and nothing is stored.
"""

import numpy as np

from wordlefr.feedback import SOLVED
from wordlefr.search import HUGE, best_guess


def groups_after(patterns, guess, group):
    row = patterns[guess, group]
    return [(int(c), group[row == c]) for c in np.unique(row) if c != SOLVED]


def build(patterns, group, depth, width):
    """Guesses of the best strategy found that solves the group in at most `depth` guesses."""
    if len(group) <= 2:
        return []
    total, guess = best_guess(patterns, group, depth, width, HUGE)
    if total == HUGE:
        raise ValueError(f"no strategy found in {depth} guesses for a group of {len(group)} words")
    after = groups_after(patterns, guess, group)
    return [int(guess), *(g for _, left in after for g in build(patterns, left, depth - 1, width))]


def replay(patterns, tree, secrets):
    """Play the tree against every secret: the path of guesses for each one."""
    guesses, paths = iter(tree), {}

    def follow(group, path):
        if len(group) <= 2:
            for k, a in enumerate(group):
                paths[int(a)] = [*path, *map(int, group[: k + 1])]
            return
        guess = next(guesses)
        if patterns[guess, group].max() == SOLVED:
            paths[guess] = [*path, guess]
        for _, left in groups_after(patterns, guess, group):
            follow(left, [*path, guess])

    follow(secrets, [])
    return [paths[int(a)] for a in secrets]
