#!/usr/bin/env python3
"""Exact 0/1 knapsack solver - make.fun "0/1 Knapsack Blitz" bounty.

Reads one batch of cases from /input/<id>.in, writes one answer per case
to /output/<id>.out. Standard input is closed and standard output is not
read, so all I/O goes through those files.

Per case the cheapest exact method is chosen from the bound the case meets:
all items fit -> plain sum; DP over capacities when n*W is small; DP over
values when n*total_value is small; meet-in-the-middle when n is small.

Standard library only. No network, nothing installed.
"""

import os
import sys
from bisect import bisect_right

INF = 1 << 62


def dp_capacity(items, W):
    """Max value with total weight <= W; dp[c] = best value at weight <= c.

    Plain reversed loop: benchmarked faster than C-built-in map variants on
    this workload (the map forms allocate a fresh int per cell, the loop
    only adds when the item can improve the cell).
    """
    dp = [0] * (W + 1)
    for w, v in items:
        for c in range(W, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return dp[W]


def dp_value(items, total_v, W):
    """Min weight for each exact value; answer is the largest value whose
    min weight fits in W. Same reversed-loop form as dp_capacity."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        for val in range(total_v, v - 1, -1):
            nw = dp[val - v] + w
            if nw < dp[val]:
                dp[val] = nw
    feas = total_v
    dp_local = dp
    while feas >= 0 and dp_local[feas] > W:
        feas -= 1
    return feas if feas >= 0 else 0


def _subsets(part, W):
    """All (weight, value) subset pairs of part with weight <= W."""
    out = [(0, 0)]
    for w, v in part:
        out += [(sw + w, sv + v) for sw, sv in out if sw + w <= W]
    return out


def meet_in_middle(items, W):
    """Exact meet-in-the-middle for small n."""
    mid = len(items) // 2
    left = _subsets(items[:mid], W)
    right = _subsets(items[mid:], W)
    right.sort()
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0 and v + rv[i] > ans:
            ans = v + rv[i]
    return ans


def solve_case(raw, W):
    """raw is a list of (weight, value); returns the max total value."""
    if W == 0:
        return 0
    items = [(w, v) for w, v in raw if w <= W and v > 0]
    if not items:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    n = len(items)
    if n == 1:
        return items[0][1]
    cap_cost = n * W
    val_cost = n * total_v
    if n <= 34:
        # Subset generation is Python-level work per subset, several times
        # costlier than a C-level DP cell, so demand a clear margin.
        mitm_cost = (1 << (n // 2 + 1)) * n * 2
        if mitm_cost < cap_cost and mitm_cost < val_cost:
            return meet_in_middle(items, W)
    # Safety net: the brief guarantees one of the four bounds holds, but if
    # neither DP is affordable and n is still small enough to split, split.
    if cap_cost > 4_000_000 and val_cost > 4_000_000 and n <= 34:
        return meet_in_middle(items, W)
    if cap_cost <= val_cost:
        return dp_capacity(items, W)
    return dp_value(items, total_v, W)


def solve_file(in_path, out_path):
    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    pos = 1
    t = nums[0]
    answers = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        raw = []
        for _ in range(n):
            raw.append((nums[pos], nums[pos + 1]))
            pos += 2
        answers.append(str(solve_case(raw, W)))
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers) + "\n")


def main(argv):
    if len(argv) >= 2:
        in_path = argv[1]
        out_path = argv[2] if len(argv) >= 3 else None
        if out_path is None:
            out_path = os.path.splitext(in_path)[0] + ".out"
    else:
        names = os.listdir("/input")
        if not names:
            raise RuntimeError("no input file in /input")
        in_path = os.path.join("/input", names[0])
        out_path = "/output/" + os.path.splitext(names[0])[0] + ".out"
    solve_file(in_path, out_path)


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as exc:  # noqa: BLE001 - nonzero exit, nothing on stdout
        print("error: %s" % exc, file=sys.stderr)
        sys.exit(1)
