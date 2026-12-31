#!/usr/bin/env python3
"""
Kryptos K4 - Exp11: Actual 31-Column Physical Sculpture Grid Routes + Substitution
Uses K4's real 4x31 physical layout on the copper sheet (4 + 31 + 31 + 31 = 97):
  - right_aligned (actual sculpture: row 0 occupies cols 27..30)
  - left_aligned  (control variant:  row 0 occupies cols 0..3)

Bounded routes (36 total per alignment):
  - col_td, col_bu, col_rev_td, col_rev_bu (4 column routes)
  - diag_dr, diag_dl (2 diagonal routes)
  - row_shift_1..30 (30 progressive row circular shifts: shift(r) = (r * s) % row_len)

Layer orders: trans_outer (CT = Route(Sub(PT))), sub_outer (CT = Sub(Route(PT)))
Substitution: Vigenere / Beaufort, STD & KRYPTOS alphabets, key_len 1..12
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
  - Shuffled K4 negative control (20 trials through exact same scanner)
"""

import json
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)

CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")
MOD = 26

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def build_31col_grid(n: int, align: str) -> list[list[int | None]]:
    """Builds 4x31 grid containing character indices 0..96 and None for empty slots."""
    assert n == 97
    grid: list[list[int | None]] = [[None] * 31 for _ in range(4)]
    if align == "right_aligned":
        for i in range(4):
            grid[0][27 + i] = i
    elif align == "left_aligned":
        for i in range(4):
            grid[0][i] = i
    else:
        raise ValueError(align)

    idx = 4
    for r in range(1, 4):
        for c in range(31):
            grid[r][c] = idx
            idx += 1
    return grid


def build_route_perm(align: str, route: str) -> list[int]:
    grid = build_31col_grid(97, align)
    perm: list[int] = []

    if route == "col_td":
        for c in range(31):
            for r in range(4):
                if grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route == "col_bu":
        for c in range(31):
            for r in reversed(range(4)):
                if grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route == "col_rev_td":
        for c in reversed(range(31)):
            for r in range(4):
                if grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route == "col_rev_bu":
        for c in reversed(range(31)):
            for r in reversed(range(4)):
                if grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route == "diag_dr":
        for s in range(4 + 31 - 1):
            for r in range(4):
                c = s - r
                if 0 <= c < 31 and grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route == "diag_dl":
        for d in range(-30, 4):
            for r in range(4):
                c = r - d
                if 0 <= c < 31 and grid[r][c] is not None:
                    perm.append(grid[r][c])
    elif route.startswith("row_shift_"):
        step = int(route.split("_")[2])
        rows = [
            [x for x in grid[0] if x is not None],
            [x for x in grid[1] if x is not None],
            [x for x in grid[2] if x is not None],
            [x for x in grid[3] if x is not None],
        ]
        for r_idx, row in enumerate(rows):
            sh = (r_idx * step) % len(row)
            perm.extend(row[sh:] + row[:sh])
    else:
        raise ValueError(route)

    assert len(perm) == 97 and len(set(perm)) == 97, f"Invalid perm for {align}/{route}"
    return perm


def apply_perm(text: str, perm: list[int]) -> str:
    return "".join(text[i] for i in perm)


def invert_perm(text: str, perm: list[int]) -> str:
    out = [""] * len(text)
    for new_i, old_i in enumerate(perm):
        out[old_i] = text[new_i]
    return "".join(out)


def encrypt_sub(text: str, key: list[int], alph: str, mode: str) -> str:
    out = []
    for i, ch in enumerate(text):
        p = alph.index(ch)
        k = key[i % len(key)]
        c = (p + k) % MOD if mode == "vigenere" else (k - p) % MOD
        out.append(alph[c])
    return "".join(out)


def decrypt_sub(text: str, key: list[int], alph: str, mode: str) -> str:
    out = []
    for i, ch in enumerate(text):
        c = alph.index(ch)
        k = key[i % len(key)]
        p = (c - k) % MOD if mode == "vigenere" else (k - c) % MOD
        out.append(alph[p])
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    key = [10, 17, 24, 15, 19, 14, 18]
    alph = ALPHABETS["KRYPTOS"]

    for align in ("right_aligned", "left_aligned"):
        for route in ("col_td", "col_rev_bu", "diag_dr", "diag_dl", "row_shift_7"):
            perm = build_route_perm(align, route)
            ct1 = apply_perm(encrypt_sub(sample_pt, key, alph, "vigenere"), perm)
            assert decrypt_sub(invert_perm(ct1, perm), key, alph, "vigenere") == sample_pt
            ct2 = encrypt_sub(apply_perm(sample_pt, perm), key, alph, "beaufort")
            assert invert_perm(decrypt_sub(ct2, key, alph, "beaufort"), perm) == sample_pt
    return True


def scan_ciphertext(ct: str, route_perms: list[tuple[str, str, list[int]]]) -> tuple[list[dict], int]:
    hits = []
    tested = 0
    crib_a_old = [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
    crib_b_old = [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]

    for align, route, perm in route_perms:
        old_to_pos = {old_i: new_i for new_i, old_i in enumerate(perm)}
        inv_ct = invert_perm(ct, perm)

        for order in ("trans_outer", "sub_outer"):
            if order == "trans_outer":
                work_ct = inv_ct
                a_pairs = crib_a_old
                b_pairs = crib_b_old
            else:
                work_ct = ct
                a_pairs = [(old_to_pos[old_i], ch) for old_i, ch in crib_a_old]
                b_pairs = [(old_to_pos[old_i], ch) for old_i, ch in crib_b_old]

            for alph_name, alph in ALPHABETS.items():
                idx_map = ALPH_IDX[alph_name]
                for mode in ("vigenere", "beaufort"):
                    if mode == "vigenere":
                        a_raw = [(pos, (idx_map[work_ct[pos]] - idx_map[ch]) % MOD) for pos, ch in a_pairs]
                        b_raw = [(pos, (idx_map[work_ct[pos]] - idx_map[ch]) % MOD) for pos, ch in b_pairs]
                    else:
                        a_raw = [(pos, (idx_map[work_ct[pos]] + idx_map[ch]) % MOD) for pos, ch in a_pairs]
                        b_raw = [(pos, (idx_map[work_ct[pos]] + idx_map[ch]) % MOD) for pos, ch in b_pairs]

                    for key_len in range(1, 13):
                        tested += 1
                        key_map = {}
                        ok = True
                        for pos, rsh in a_raw:
                            slot = pos % key_len
                            prev = key_map.get(slot)
                            if prev is None:
                                key_map[slot] = rsh
                            elif prev != rsh:
                                ok = False
                                break
                        if not ok:
                            continue

                        checked = 0
                        for pos, rsh in b_raw:
                            slot = pos % key_len
                            prev = key_map.get(slot)
                            if prev is not None:
                                if prev != rsh:
                                    ok = False
                                    break
                                checked += 1

                        if ok and checked > 0:
                            hits.append({
                                "align": align,
                                "route": route,
                                "order": order,
                                "alphabet": alph_name,
                                "mode": mode,
                                "key_len": key_len,
                                "holdout_checked": checked,
                                "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
                            })

    return hits, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    routes = ["col_td", "col_bu", "col_rev_td", "col_rev_bu", "diag_dr", "diag_dl"] + [
        f"row_shift_{s}" for s in range(1, 31)
    ]
    route_perms = [
        (align, route, build_route_perm(align, route))
        for align in ("right_aligned", "left_aligned")
        for route in routes
    ]

    hits, tested = scan_ciphertext(K4_CT, route_perms)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars), route_perms)
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp11_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
