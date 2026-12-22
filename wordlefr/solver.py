"""Entropy solver, looking one or two guesses ahead."""

from dataclasses import dataclass

import numpy as np

from .entropy import entropy, two_step_entropy
from .feedback import SOLVED

N_CANDIDATES = 20


@dataclass(frozen=True)
class Solver:
    """`patterns[g, a]` is the feedback of word g when the secret is word a.

    possible:  indices of the words the solver believes can be the secret.
    any_word:  if True it may play a word already ruled out, to separate the others.
    two_moves: if True it also counts the average entropy of the best next guess. This is slow, so it
               compares only the `N_CANDIDATES` words with the highest entropy, and as many of those
               that can win. Needs `any_word`.
    """

    patterns: np.ndarray
    possible: np.ndarray
    any_word: bool = False
    two_moves: bool = False

    def next_guess(self, left: np.ndarray) -> int:
        """Best guess when the secret is one of `left`. Ties: a word that can win, then the most frequent."""
        if len(left) <= 2:
            return int(left[0])
        inside = entropy(self.patterns[np.ix_(left, left)])
        best = int(np.argmax(inside))
        # A candidate that separates every word cannot be beaten: skip the full search.
        if self.any_word and len(np.unique(self.patterns[left[best], left])) < len(left):
            everywhere = entropy(self.patterns[:, left])
            if self.two_moves:
                return self._best_of_two_moves(left, inside, everywhere)
            if everywhere.max() > inside[best]:
                return int(np.argmax(everywhere))
        return int(left[best])

    def _best_of_two_moves(self, left, inside, everywhere) -> int:
        can_win = set(left[np.argsort(-inside, kind="stable")[:N_CANDIDATES]].tolist())
        informative = np.argsort(-everywhere, kind="stable")[:N_CANDIDATES].tolist()
        possible = set(left.tolist())

        def rank(guess):
            # When two guesses are enough to know the secret, many words tie. Each group gives at most
            # one win at the next turn, so more groups, or a chance to win now, make shorter games.
            wins = guess in possible
            groups = len(np.unique(self.patterns[guess, left]))
            return two_step_entropy(self.patterns, guess, left), groups + wins, wins, -guess

        return max(can_win.union(informative), key=rank)

    def steps(self, opener: int, secrets: np.ndarray) -> np.ndarray:
        """Number of guesses needed for each secret, starting with `opener`."""
        out = np.zeros(self.patterns.shape[1], dtype=int)
        # Secrets that gave the same feedback so far share the next guess, so games are
        # played as a tree rather than one by one.
        todo = [(opener, self.possible, np.asarray(secrets), 1)]
        while todo:
            guess, left, hidden, turn = todo.pop()
            seen = self.patterns[guess]
            for code in np.unique(seen[hidden]):
                group = hidden[seen[hidden] == code]
                if code == SOLVED:
                    out[group] = turn
                    continue
                remaining = left[seen[left] == code]
                todo.append((self.next_guess(remaining), remaining, group, turn + 1))
        return out[secrets]
