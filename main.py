#!/usr/bin/env python3
"""Futoshiki Blitz - fast exact Futoshiki solver.

Reads a batch of Futoshiki puzzles (from /input/<id>.in when run under the
make.fun harness, otherwise from stdin) and writes the solved grids to
/output/<id>.out (or stdout in the stdin case).

Method: bitmask domains + queue-driven arc consistency (row/column
elimination, inequality bound propagation through empty cells, and
hidden singles in rows/columns) + MRV branching with forward checking.
Python standard library only, deterministic, no network.
"""

import os
import sys
from math import isqrt

_PEERS_CACHE = {}
_UNITS_CACHE = {}


def _peers(n):
    """Row+column peers for every cell of an n x n grid (cached per n)."""
    p = _PEERS_CACHE.get(n)
    if p is not None:
        return p
    peers = []
    for r in range(n):
        for c in range(n):
            lst = []
            base = r * n
            for cc in range(n):
                if cc != c:
                    lst.append(base + cc)
            for rr in range(n):
                if rr != r:
                    lst.append(rr * n + c)
            peers.append(tuple(lst))
    _PEERS_CACHE[n] = peers
    return peers


def _units(n):
    """Row and column units of an n x n grid (cached per n)."""
    u = _UNITS_CACHE.get(n)
    if u is not None:
        return u
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    _UNITS_CACHE[n] = units
    return units


def _propagate(dom, peers, lt, gt, full, seeds):
    """Propagate constraints in place on the domain bitmask list.

    dom[i] is a bitmask over values 1..n (bit v-1 set <=> value v possible).
    lt[i] lists cells j with dom[i] < dom[j]; gt[i] lists cells j with
    dom[j] < dom[i]. seeds are the cells whose domains just changed.
    Returns False on contradiction.
    """
    n = isqrt(len(dom))
    units = _units(n)
    q = list(seeds)
    inq = bytearray(len(dom))
    for s in seeds:
        inq[s] = 1
    head = 0
    while True:
        while head < len(q):
            c = q[head]
            head += 1
            inq[c] = 0
            d = dom[c]
            if d == 0:
                return False
            # Singleton: remove its value from every row/column peer.
            if d & (d - 1) == 0:
                for p in peers[c]:
                    dp = dom[p]
                    if dp & d:
                        nd = dp & ~d
                        if nd == 0:
                            return False
                        dom[p] = nd
                        if not inq[p]:
                            inq[p] = 1
                            q.append(p)
            # Inequalities: c < g for g in lt[c]; l < c for l in gt[c].
            changed = False
            for g in lt[c]:
                dg = dom[g]
                # g must be greater than c's smallest value.
                nd = dg & (full ^ ((1 << ((d & -d).bit_length())) - 1))
                if nd == 0:
                    return False
                if nd != dg:
                    dom[g] = nd
                    if not inq[g]:
                        inq[g] = 1
                        q.append(g)
                # c must be smaller than g's largest value.
                nd2 = d & ((1 << (nd.bit_length() - 1)) - 1)
                if nd2 == 0:
                    return False
                if nd2 != d:
                    d = nd2
                    dom[c] = d
                    changed = True
            for l in gt[c]:
                dl = dom[l]
                # l must be smaller than c's largest value.
                nd = dl & ((1 << (d.bit_length() - 1)) - 1)
                if nd == 0:
                    return False
                if nd != dl:
                    dom[l] = nd
                    if not inq[l]:
                        inq[l] = 1
                        q.append(l)
                # c must be greater than l's smallest value.
                nd2 = d & (full ^ ((1 << ((nd & -nd).bit_length())) - 1))
                if nd2 == 0:
                    return False
                if nd2 != d:
                    d = nd2
                    dom[c] = d
                    changed = True
            if changed and not inq[c]:
                inq[c] = 1
                q.append(c)
        # Hidden singles: a value that fits in only one cell of a
        # row/column must go there. Repeat until no more are found.
        found = False
        for unit in units:
            for v in range(n):
                bit = 1 << v
                place = -1
                cnt = 0
                for cell in unit:
                    if dom[cell] & bit:
                        cnt += 1
                        place = cell
                        if cnt > 1:
                            break
                if cnt == 1 and dom[place] != bit:
                    dom[place] = bit
                    if not inq[place]:
                        inq[place] = 1
                        q.append(place)
                    found = True
        if not found:
            return True


def _search(dom, peers, lt, gt, full):
    """Depth-first search on the propagated domains; dom holds the
    solution on success. Returns True when solved."""
    best = -1
    bestc = 100
    for i, d in enumerate(dom):
        bc = d.bit_count()
        if bc == 1:
            continue
        if bc < bestc:
            bestc = bc
            best = i
            if bc == 2:
                break
    if best < 0:
        return True
    d = dom[best]
    while d:
        bit = d & -d
        d ^= bit
        nd = dom[:]
        nd[best] = bit
        if _propagate(nd, peers, lt, gt, full, (best,)) and _search(nd, peers, lt, gt, full):
            dom[:] = nd
            return True
    return False


def solve_one(n, givens, ineqs):
    """Solve one puzzle. givens: flat list of n*n ints (0 = empty).
    ineqs: list of (a, b) flat indices meaning grid[a] < grid[b].
    Returns a flat list of n*n solved values, or None."""
    n2 = n * n
    full = (1 << n) - 1
    dom = [full] * n2
    for i, v in enumerate(givens):
        if v:
            dom[i] = 1 << (v - 1)
    lt = [[] for _ in range(n2)]
    gt = [[] for _ in range(n2)]
    for a, b in ineqs:
        lt[a].append(b)
        gt[b].append(a)
    peers = _peers(n)
    if not _propagate(dom, peers, lt, gt, full,
                      [i for i, v in enumerate(givens) if v]):
        return None
    if not _search(dom, peers, lt, gt, full):
        return None
    return [d.bit_length() for d in dom]


def solve_bytes(data):
    """Parse the whole batch and return the output text."""
    nums = list(map(int, data.split()))
    p = 0
    t = nums[p]
    p += 1
    out_lines = []
    for _ in range(t):
        n = nums[p]
        k = nums[p + 1]
        p += 2
        n2 = n * n
        givens = nums[p:p + n2]
        p += n2
        ineqs = []
        for _ in range(k):
            a = nums[p] * n + nums[p + 1]
            b = nums[p + 2] * n + nums[p + 3]
            p += 4
            ineqs.append((a, b))
        sol = solve_one(n, givens, ineqs)
        if sol is None:
            # Should not happen (every puzzle has a unique solution);
            # emit the givens so the output keeps its shape.
            sol = givens
        for r in range(n):
            out_lines.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    in_path = None
    try:
        names = [x for x in os.listdir("/input") if x.endswith(".in")]
        if names:
            in_path = "/input/" + names[0]
    except OSError:
        pass
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
        out = solve_bytes(data)
        os.makedirs("/output", exist_ok=True)
        stem = os.path.basename(in_path)[:-3]
        with open("/output/" + stem + ".out", "w") as f:
            f.write(out)
    else:
        sys.stdout.write(solve_bytes(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
