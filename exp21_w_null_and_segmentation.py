#!/usr/bin/env python3
"""
Kryptos K4 - Exp21: 'W' as Null Masking (92 = 4x23 Grid) & Segment Delimiter
Tests Hypothesis B from the intelligence leads:
  W positions in K4_CT: 20, 36, 48, 58, 74 (5 total).
  Notice W[20] immediately precedes EASTNORTHEAST (21..33) and
  W[74] immediately follows BERLINCLOCK (63..73).

Models tested:
  1) W-Stripped 92-char text (cribs shift to 20..32 and 59..69):
     a) Direct STD/KRYPTOS Vigenere/Beaufort (L=2..15)
     b) Exact 4x23 and 23x4 grid routes (col_td, col_bu, col_boustro,
        row_boustro, spiral_cw — both fwd & inv) + STD/KRYPTOS Vig/Beau (L=2..12)
  2) W-Delimited Segments (6 segments):
     Per-segment local indexing with optional segment-index shift progression
     (k_eff = key[local_pos % L] + step * seg_id mod 26, step in 0..25).

Validation:
  - Round-trip bijection sanity test
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
  - 20 shuffled K4 negative controls through exact same scanner
"""

import json
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)
MOD = 26
ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}

CRIB_A_TXT = "EASTNORTHEAST"
CRIB_B_TXT = "BERLINCLOCK"


def invert_perm(perm: list[int]) -> list[int]:
    inv = [0] * len(perm)
    for i, p in enumerate(perm):
        inv[p] = i
    return inv


def apply_perm(text: str, perm: list[int]) -> str:
    return "".join(text[p] for p in perm)


def build_rect_routes(h: int, w: int) -> list[tuple[str, list[int]]]:
    grid = [[r * w + c for c in range(w)] for r in range(h)]
    raw = {}

    raw[f"col_td_{h}x{w}"] = [grid[r][c] for c in range(w) for r in range(h)]
    raw[f"col_bu_{h}x{w}"] = [grid[r][c] for c in range(w) for r in range(h - 1, -1, -1)]

    cb = []
    for c in range(w):
        rows = range(h) if c % 2 == 0 else range(h - 1, -1, -1)
        cb.extend(grid[r][c] for r in rows)
    raw[f"col_boustro_{h}x{w}"] = cb

    rb = []
    for r in range(h):
        cols = range(w) if r % 2 == 0 else range(w - 1, -1, -1)
        rb.extend(grid[r][c] for c in cols)
    raw[f"row_boustro_{h}x{w}"] = rb

    sp = []
    top, bottom, left, right = 0, h - 1, 0, w - 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            sp.append(grid[top][c])
        top += 1
        for r in range(top, bottom + 1):
            sp.append(grid[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                sp.append(grid[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                sp.append(grid[r][left])
            left += 1
    raw[f"spiral_cw_{h}x{w}"] = sp

    out = []
    seen = set()
    for name, p in raw.items():
        for suffix, perm in (("fwd", p), ("inv", invert_perm(p))):
            t = tuple(perm)
            if t not in seen:
                seen.add(t)
                out.append((f"{name}_{suffix}", perm))
    return out


def run_code_sanity_tests(routes92: list[tuple[str, list[int]]]) -> bool:
    sample92 = "".join(chr(65 + (i % 26)) for i in range(92))
    for _, p in routes92:
        inv = invert_perm(p)
        assert len(p) == 92 and len(set(p)) == 92
        assert apply_perm(apply_perm(sample92, p), inv) == sample92
    # Verify W-stripping on K4 yields 92 chars
    stripped = K4_CT.replace("W", "")
    assert len(stripped) == 92
    return True


def check_periodic_holdout(
    a_pairs: list[tuple[int, int]],
    b_pairs: list[tuple[int, int]],
    L: int,
) -> tuple[bool, int, dict]:
    key_map = {}
    for pos, sh in a_pairs:
        slot = pos % L
        prev = key_map.get(slot)
        if prev is None:
            key_map[slot] = sh
        elif prev != sh:
            return False, 0, {}
    checked = 0
    for pos, sh in b_pairs:
        slot = pos % L
        prev = key_map.get(slot)
        if prev is not None:
            if prev != sh:
                return False, 0, {}
            checked += 1
    return (checked > 0), checked, key_map


def scan_ciphertext(ct: str, routes92: list[tuple[str, list[int]]]) -> tuple[list[dict], int]:
    hits = []
    tested = 0

    # --- Model 1: W-stripped 92-char text ---
    s92 = ct.replace("W", "")
    if len(s92) == 92:
        a_pos92 = [(20 + j, ch) for j, ch in enumerate(CRIB_A_TXT)]
        b_pos92 = [(59 + j, ch) for j, ch in enumerate(CRIB_B_TXT)]

        # 1a: Direct polyalphabetic on 92-char text (L=2..15)
        for alph_name, alph in ALPHABETS.items():
            idx = ALPH_IDX[alph_name]
            for mode in ("vigenere", "beaufort"):
                if mode == "vigenere":
                    a_sh = [(p, (idx[s92[p]] - idx[ch]) % MOD) for p, ch in a_pos92]
                    b_sh = [(p, (idx[s92[p]] - idx[ch]) % MOD) for p, ch in b_pos92]
                else:
                    a_sh = [(p, (idx[s92[p]] + idx[ch]) % MOD) for p, ch in a_pos92]
                    b_sh = [(p, (idx[s92[p]] + idx[ch]) % MOD) for p, ch in b_pos92]
                for L in range(2, 16):
                    tested += 1
                    ok, checked, km = check_periodic_holdout(a_sh, b_sh, L)
                    if ok:
                        hits.append({
                            "model": "w_null_direct_92",
                            "alphabet": alph_name,
                            "mode": mode,
                            "key_len": L,
                            "holdout_checked": checked,
                            "partial_key": {str(k): alph[v] for k, v in sorted(km.items())},
                        })

        # 1b: 4x23 & 23x4 grid routes on 92-char text + polyalphabetic (L=2..12)
        for rname, perm in routes92:
            untrans = apply_perm(s92, perm)
            for alph_name, alph in ALPHABETS.items():
                idx = ALPH_IDX[alph_name]
                for mode in ("vigenere", "beaufort"):
                    if mode == "vigenere":
                        a_sh = [(p, (idx[untrans[p]] - idx[ch]) % MOD) for p, ch in a_pos92]
                        b_sh = [(p, (idx[untrans[p]] - idx[ch]) % MOD) for p, ch in b_pos92]
                    else:
                        a_sh = [(p, (idx[untrans[p]] + idx[ch]) % MOD) for p, ch in a_pos92]
                        b_sh = [(p, (idx[untrans[p]] + idx[ch]) % MOD) for p, ch in b_pos92]
                    for L in range(2, 13):
                        tested += 1
                        ok, checked, km = check_periodic_holdout(a_sh, b_sh, L)
                        if ok:
                            hits.append({
                                "model": "w_null_rect92_route",
                                "route": rname,
                                "alphabet": alph_name,
                                "mode": mode,
                                "key_len": L,
                                "holdout_checked": checked,
                                "partial_key": {str(k): alph[v] for k, v in sorted(km.items())},
                            })

    # --- Model 2: W-delimited segments with per-segment shift progression ---
    # In K4: EASTNORTHEAST is at local pos 0..12 in seg 1; BERLINCLOCK is at local pos 4..14 in seg 4 (delta_seg = 3).
    a_seg = [(j, ch, ct[21 + j]) for j, ch in enumerate(CRIB_A_TXT)]
    b_seg = [(4 + j, ch, ct[63 + j]) for j, ch in enumerate(CRIB_B_TXT)]

    for alph_name, alph in ALPHABETS.items():
        idx = ALPH_IDX[alph_name]
        for mode in ("vigenere", "beaufort"):
            if mode == "vigenere":
                a_raw = [(lp, (idx[c] - idx[p]) % MOD) for lp, p, c in a_seg]
                b_raw = [(lp, (idx[c] - idx[p]) % MOD) for lp, p, c in b_seg]
            else:
                a_raw = [(lp, (idx[c] + idx[p]) % MOD) for lp, p, c in a_seg]
                b_raw = [(lp, (idx[c] + idx[p]) % MOD) for lp, p, c in b_seg]

            for seg_offset in range(MOD):
                b_adj = [(lp, (sh - seg_offset) % MOD) for lp, sh in b_raw]
                for L in range(2, 13):
                    tested += 1
                    ok, checked, km = check_periodic_holdout(a_raw, b_adj, L)
                    if ok:
                        hits.append({
                            "model": "w_segment_offset",
                            "alphabet": alph_name,
                            "mode": mode,
                            "seg_offset": seg_offset,
                            "key_len": L,
                            "holdout_checked": checked,
                            "partial_key": {str(k): alph[v] for k, v in sorted(km.items())},
                        })

    return hits, tested


def main() -> None:
    routes92 = build_rect_routes(4, 23) + build_rect_routes(23, 4)
    assert run_code_sanity_tests(routes92), "Code sanity tests failed!"

    hits, tested = scan_ciphertext(K4_CT, routes92)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars), routes92)
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "routes_92_count": len(routes92),
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp21_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"92-char (4x23 / 23x4) routes: {len(routes92)}")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    if hits:
        print("Sample hit:", hits[0])
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
