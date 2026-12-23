"""Strategies that solve every word in at most `depth` guesses, with a low average.

`patterns[g, a]` is the feedback of word g when the secret is word a. A group is an array of the
secrets that are still possible. All functions may play any word, even one already ruled out.
"""

import numpy as np
from numba import njit

HUGE = 1 << 40
SOLVED = 242


@njit(cache=True)
def separates(row, group):
    """True if a guess gives a different feedback for each secret of the group."""
    low = mid = high = extra = 0
    for a in group:
        code = int(row[a])
        bit = 1 << (code % 62)
        k = code // 62
        if k == 0:
            seen, low = low & bit, low | bit
        elif k == 1:
            seen, mid = mid & bit, mid | bit
        elif k == 2:
            seen, high = high & bit, high | bit
        else:
            seen, extra = extra & bit, extra | bit
        if seen:
            return False
    return True


@njit(cache=True)
def split(row, group):
    """Secrets sorted by feedback, and where each feedback starts: group c is order[start[c]:start[c + 1]]."""
    start = np.zeros(244, np.int64)
    for a in group:
        start[row[a] + 1] += 1
    for c in range(243):
        start[c + 1] += start[c]
    place, order = start.copy(), np.empty_like(group)
    for a in group:
        order[place[row[a]]] = a
        place[row[a]] += 1
    return order, start


@njit(cache=True)
def profile(patterns, group):
    """For each guess: number of feedbacks, size of the largest group, and 1 if it can win."""
    n_groups = np.zeros(len(patterns), np.int64)
    largest = np.zeros(len(patterns), np.int64)
    wins = np.zeros(len(patterns), np.int64)
    count = np.zeros(243, np.int64)
    for g in range(len(patterns)):
        count[:] = 0
        row = patterns[g]
        for a in group:
            count[row[a]] += 1
        wins[g] = count[SOLVED]
        n_groups[g] = np.count_nonzero(count)
        largest[g] = count[:SOLVED].max()
    return n_groups, largest, wins


@njit("b1(u1[:, ::1], i8[::1], i8)", cache=True)
def solvable(patterns, group, depth):
    """Exact: can every secret of the group be found in at most `depth` guesses?"""
    n = len(group)
    if n <= 1 or depth >= n:
        return n == 0 or depth >= 1
    if depth <= 1:
        return False
    if depth == 2:
        for g in range(len(patterns)):
            if separates(patterns[g], group):
                return True
        return False
    _, largest, _ = profile(patterns, group)
    for g in np.argsort(largest):
        if largest[g] == n:
            return False  # this guess and all the following ones bring nothing
        order, start = split(patterns[g], group)
        sizes = start[1:] - start[:-1]
        sizes[SOLVED] = 0
        for c in np.argsort(-sizes):
            if sizes[c] <= depth - 1:
                return True
            if not solvable(patterns, order[start[c] : start[c + 1]], depth - 1):
                break
    return False


@njit("i8(u1[:, ::1], i8[::1])", cache=True)
def lower_bound(patterns, group):
    """No strategy can use fewer guesses in total on this group.

    After one guess, a group of s secrets needs at least 1 + 2 (s - 1) more: one win, then two each.
    """
    n = len(group)
    if n <= 2:
        return 2 * n - 1
    n_groups, _, wins = profile(patterns, group)
    return 3 * n - (n_groups + wins).max()


@njit("Tuple((i8, i8))(u1[:, ::1], i8[::1], i8, i8, i8)", cache=True)
def best_guess(patterns, group, depth, width, limit):
    """Lowest total number of guesses found on the group, and the first guess that reaches it.

    Every secret is found within `depth` guesses. Only the `width` most promising guesses are tried at
    each turn, so the total is an upper bound of the true minimum; it is the true minimum when `width` is
    the number of words. Returns (HUGE, -1) above `limit`.
    """
    n = len(group)
    if n == 1:
        return (1, group[0]) if depth >= 1 and limit >= 1 else (HUGE, -1)
    if depth <= 1 or 2 * n - 1 > limit:
        return HUGE, -1
    if n == 2:
        return 3, group[0]
    n_groups, _, wins = profile(patterns, group)
    bound = 3 * n - n_groups - wins
    order_g = np.argsort(bound * 2 - wins, kind="mergesort")[:width]
    best, chosen = HUGE, -1
    for g in order_g:
        if bound[g] >= best or bound[g] > limit:
            break
        if n_groups[g] == n:
            return bound[g], g  # all separated: nothing can do better than its bound
        if depth == 2:
            continue
        order, start = split(patterns[g], group)
        sizes = start[1:] - start[:-1]
        sizes[SOLVED] = 0
        total = bound[g]
        for c in np.argsort(-sizes):
            if sizes[c] <= 1:
                break
            floor = 2 * sizes[c] - 1
            room = min(best - 1, limit) - total + floor
            cost, _ = best_guess(patterns, order[start[c] : start[c + 1]], depth - 1, width, room)
            if cost == HUGE:
                total = HUGE
                break
            total += cost - floor
        if total < best:
            best, chosen = total, g
    return best, chosen


@njit(cache=True)
def shrink_pair_level(patterns, group):
    """Smallest part found of a group that no single guess separates, still not separated by any."""
    i = 0
    while i < len(group):
        fewer = np.concatenate((group[:i], group[i + 1 :]))
        if solvable(patterns, fewer, 2):
            i += 1
        else:
            group = fewer
    return group


@njit(cache=True)
def undivided(patterns, group):
    """For each guess, True if it gives the same feedback for the whole group."""
    out = np.zeros(len(patterns), np.bool_)
    for g in range(len(patterns)):
        row = patterns[g]
        out[g] = True
        for a in group:
            if row[a] != row[group[0]]:
                out[g] = False
                break
    return out


def hard_part(patterns, group, depth, rng):
    """None if `depth` guesses always solve the group; otherwise a small part of it that they do not.

    If every guess leaves undivided some set that depth - 1 guesses cannot solve, then depth guesses
    cannot solve the union of these sets. One such set rules out many guesses at once.
    """
    if len(group) <= depth:
        return None
    if depth == 2:
        return None if solvable(patterns, group, 2) else shrink_pair_level(patterns, rng.permutation(group))
    blocked, parts, blocks = np.zeros(len(patterns), bool), [], []
    for guess in np.argsort(profile(patterns, group)[1], kind="stable"):
        if blocked[guess]:
            continue
        order, start = split(patterns[guess], group)
        left = sorted((order[start[c] : start[c + 1]] for c in range(SOLVED)), key=len, reverse=True)
        part = next((p for g in left if (p := hard_part(patterns, g, depth - 1, rng)) is not None), None)
        if part is None:
            return None
        parts.append(part)
        blocks.append(undivided(patterns, part))
        blocked |= blocks[-1]

    # Drop the secrets that are not needed: every guess must still leave one of the parts undivided.
    blocks, kept = np.array(blocks), np.ones(len(parts), bool)
    count = blocks.sum(axis=0)
    for a in rng.permutation(np.unique(np.concatenate(parts))):
        dropped = np.array([k and a in p for k, p in zip(kept, parts)])
        fewer = count - blocks[dropped].sum(axis=0)
        if fewer.min() >= 1:
            count = fewer
            kept &= ~dropped
    return np.unique(np.concatenate([p for k, p in zip(kept, parts) if k]))
