#!/usr/bin/env python3
"""
Kryptos K4 - Exp19: Outer Geometric/Route Transposition + Inner Polyalphabetic
Tests the blind spot where an outer transposition shifts the 24 crib positions
away from indices 21..33 and 63..73 in K4_CT.

Outer transpositions (applied in both forward & inverse directions, N=97):
  - Rail Fence (rails 2..15)
  - Grid routes (widths 3..25, ragged last row):
      col_td, col_bu, col_boustro, row_boustro, diag_tl, diag_tr, spiral_cw
Inner substitution:
  - STD & KRYPTOS alphabets x vigenere & beaufort x L=2..12
Validation:
  - Round-trip bijection sanity test
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
  - 20 shuffled K4 negative controls through exact same scanner
"""

import json
import math
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)
N = len(K4_CT)
CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")
MOD = 26

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def invert_perm(perm: list[int]) -> list[int]:
    inv = [0] * len(perm)
    for i, p in enumerate(perm):
        inv[p] = i
    return inv


def apply_perm(text: str, perm: list[int]) -> str:
    return "".join(text[p] for p in perm)


def build_rail_fence_perm(n: int, rails: int) -> list[int]:
    buckets = [[] for _ in range(rails)]
    r, step = 0, 1
    for i in range(n):
        buckets[r].append(i)
        if r == 0:
            step = 1
        elif r == rails - 1:
            step = -1
        r += step
    return [idx for b in buckets for idx in b]


def build_grid_routes(n: int, w: int) -> dict[str, list[int]]:
    h = math.ceil(n / w)
    grid = [[None] * w for _ in range(h)]
    for i in range(n):
        grid[i // w][i % w] = i

    routes = {}

    # 1. Columnar top-down
    routes[f"col_td_w{w}"] = [
        grid[r][c] for c in range(w) for r in range(h) if grid[r][c] is not None
    ]
    # 2. Columnar bottom-up
    routes[f"col_bu_w{w}"] = [
        grid[r][c] for c in range(w) for r in range(h - 1, -1, -1) if grid[r][c] is not None
    ]
    # 3. Columnar boustrophedon (alternating down/up)
    cb = []
    for c in range(w):
        rows = range(h) if c % 2 == 0 else range(h - 1, -1, -1)
        for r in rows:
            if grid[r][c] is not None:
                cb.append(grid[r][c])
    routes[f"col_boustro_w{w}"] = cb

    # 4. Row boustrophedon (alternating left-right / right-left)
    rb = []
    for r in range(h):
        cols = range(w) if r % 2 == 0 else range(w - 1, -1, -1)
        for c in cols:
            if grid[r][c] is not None:
                rb.append(grid[r][c])
    routes[f"row_boustro_w{w}"] = rb

    # 5. Diagonal top-left to bottom-right
    dtl = []
    for s in range(h + w - 1):
        for r in range(h):
            c = s - r
            if 0 <= c < w and grid[r][c] is not None:
                dtl.append(grid[r][c])
    routes[f"diag_tl_w{w}"] = dtl

    # 6. Anti-diagonal top-right to bottom-left
    dtr = []
    for d in range(-(w - 1), h):
        for r in range(h):
            c = r - d
            if 0 <= c < w and grid[r][c] is not None:
                dtr.append(grid[r][c])
    routes[f"diag_tr_w{w}"] = dtr

    # 7. Clockwise spiral inward
    sp = []
    top, bottom, left, right = 0, h - 1, 0, w - 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            if grid[top][c] is not None:
                sp.append(grid[top][c])
        top += 1
        for r in range(top, bottom + 1):
            if grid[r][right] is not None:
                sp.append(grid[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                if grid[bottom][c] is not None:
                    sp.append(grid[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                if grid[r][left] is not None:
                    sp.append(grid[r][left])
            left += 1
    routes[f"spiral_cw_w{w}"] = sp

    return routes


def build_all_permutations(n: int) -> list[tuple[str, list[int]]]:
    seen = set()
    perms = []

    def add(name: str, p: list[int]) -> None:
        t = tuple(p)
        if t not in seen:
            seen.add(t)
            perms.append((name, p))

    for rails in range(2, 16):
        p = build_rail_fence_perm(n, rails)
        add(f"rail_{rails}_fwd", p)
        add(f"rail_{rails}_inv", invert_perm(p))

    for w in range(3, 26):
        for rname, p in build_grid_routes(n, w).items():
            add(f"{rname}_fwd", p)
            add(f"{rname}_inv", invert_perm(p))

    return perms


def run_code_sanity_tests(perms: list[tuple[str, list[int]]]) -> bool:
    sample = "".join(chr(65 + (i % 26)) for i in range(N))
    for _, p in perms[:30]:
        inv = invert_perm(p)
        assert len(p) == N and len(set(p)) == N
        assert apply_perm(apply_perm(sample, p), inv) == sample
    return True


def scan_ciphertext(ct: str, perms: list[tuple[str, list[int]]]) -> tuple[list[dict], int]:
    a_pos = [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
    b_pos = [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]

    hits = []
    tested = 0

    for pname, perm in perms:
        untrans = apply_perm(ct, perm)
        for alph_name, alph in ALPHABETS.items():
            idx = ALPH_IDX[alph_name]
            for mode in ("vigenere", "beaufort"):
                if mode == "vigenere":
                    a_sh = [(pos, (idx[untrans[pos]] - idx[ch]) % MOD) for pos, ch in a_pos]
                    b_sh = [(pos, (idx[untrans[pos]] - idx[ch]) % MOD) for pos, ch in b_pos]
                else:
                    a_sh = [(pos, (idx[untrans[pos]] + idx[ch]) % MOD) for pos, ch in a_pos]
                    b_sh = [(pos, (idx[untrans[pos]] + idx[ch]) % MOD) for pos, ch in b_pos]

                for L in range(2, 13):
                    tested += 1
                    key_map = {}
                    ok = True
                    for pos, sh in a_sh:
                        slot = pos % L
                        prev = key_map.get(slot)
                        if prev is None:
                            key_map[slot] = sh
                        elif prev != sh:
                            ok = False
                            break
                    if not ok:
                        continue

                    checked = 0
                    for pos, sh in b_sh:
                        slot = pos % L
                        prev = key_map.get(slot)
                        if prev is not None:
                            if prev != sh:
                                ok = False
                                break
                            checked += 1

                    if ok and checked > 0:
                        hits.append({
                            "route": pname,
                            "alphabet": alph_name,
                            "mode": mode,
                            "key_len": L,
                            "holdout_checked": checked,
                            "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
                        })

    return hits, tested


def main() -> None:
    perms = build_all_permutations(N)
    assert run_code_sanity_tests(perms), "Code sanity tests failed!"

    hits, tested = scan_ciphertext(K4_CT, perms)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars), perms)
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "unique_permutations": len(perms),
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp19_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Unique outer permutations: {len(perms)}")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    if hits:
        print("Sample hit:", hits[0])
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
