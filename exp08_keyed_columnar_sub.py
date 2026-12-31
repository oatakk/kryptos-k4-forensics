#!/usr/bin/env python3
"""
Kryptos K4 - Exp08: Keyed Columnar Transposition + Polyalphabetic Substitution
Addresses the blind spot of exp04-07 (which only tested unkeyed column orders).

Search space:
  - Masks: full_97, drop_first_96, drop_last_96
  - Keyed columnar permutations:
      * Exhaustive width 5 (5! = 120)
      * Exhaustive width 6 (6! = 720)
      * Historical keyword orders (widths 7..11):
        KRYPTOS, SANBORN, SCHEIDT, ABSCISSA, NORTHEAST, PALIMPSEST, BERLINCLOCK
  - Layer orders: trans_outer (CT = Trans(Sub(PT))), sub_outer (CT = Sub(Trans(PT)))
  - Substitution: Vigenere / Beaufort, STD & KRYPTOS alphabets, key_len 1..12
Validation: Exact round-trip unit tests + strict EASTNORTHEAST -> BERLINCLOCK holdout.
"""

import itertools
import json
import math
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)

CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
MOD = 26

HIST_KEYWORDS = [
    "KRYPTOS",
    "SANBORN",
    "SCHEIDT",
    "ABSCISSA",
    "NORTHEAST",
    "PALIMPSEST",
    "BERLINCLOCK",
]


def apply_mask(text: str, mask_name: str) -> tuple[str, dict[int, int]]:
    if mask_name == "full_97":
        keep = list(range(len(text)))
    elif mask_name == "drop_first_96":
        keep = list(range(1, len(text)))
    elif mask_name == "drop_last_96":
        keep = list(range(0, len(text) - 1))
    else:
        raise ValueError(mask_name)
    masked = "".join(text[i] for i in keep)
    old_to_new = {old_i: new_i for new_i, old_i in enumerate(keep)}
    return masked, old_to_new


def keyword_to_col_order(keyword: str) -> tuple[int, ...]:
    """Stable alphabetical ranking of keyword characters -> column read order."""
    indexed = sorted(enumerate(keyword), key=lambda x: (x[1], x[0]))
    return tuple(i for i, _ in indexed)


def build_keyed_col_perm(n: int, col_order: tuple[int, ...]) -> list[int]:
    """Returns perm where Trans(text)[new_i] = text[perm[new_i]]."""
    cols = len(col_order)
    rows = math.ceil(n / cols)
    grid = [list(range(r * cols, min((r + 1) * cols, n))) for r in range(rows)]
    return [grid[r][c] for c in col_order for r in range(rows) if c < len(grid[r])]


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


def run_round_trip_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    key = [10, 17, 24, 15, 19, 14, 18]
    alph = ALPHABETS["KRYPTOS"]
    col_order = keyword_to_col_order("KRYPTOS")
    perm = build_keyed_col_perm(len(sample_pt), col_order)

    # Order 1: Trans(Sub(PT))
    ct1 = apply_perm(encrypt_sub(sample_pt, key, alph, "vigenere"), perm)
    assert decrypt_sub(invert_perm(ct1, perm), key, alph, "vigenere") == sample_pt

    # Order 2: Sub(Trans(PT))
    ct2 = encrypt_sub(apply_perm(sample_pt, perm), key, alph, "beaufort")
    assert invert_perm(decrypt_sub(ct2, key, alph, "beaufort"), perm) == sample_pt
    return True


def main() -> None:
    assert run_round_trip_tests(), "Unit tests failed!"

    col_specs: list[tuple[str, tuple[int, ...]]] = []
    for p in itertools.permutations(range(5)):
        col_specs.append((f"w5_{''.join(map(str, p))}", p))
    for p in itertools.permutations(range(6)):
        col_specs.append((f"w6_{''.join(map(str, p))}", p))
    for kw in HIST_KEYWORDS:
        col_specs.append((f"kw_{kw}", keyword_to_col_order(kw)))

    alph_idx = {name: {ch: i for i, ch in enumerate(alph)} for name, alph in ALPHABETS.items()}

    tested = 0
    hits = []

    for mask_name in ("full_97", "drop_first_96", "drop_last_96"):
        ct_masked, old_to_new = apply_mask(K4_CT, mask_name)
        n = len(ct_masked)
        crib_a_old = [(old_to_new[CRIB_A[0] + j], ch) for j, ch in enumerate(CRIB_A[1])]
        crib_b_old = [(old_to_new[CRIB_B[0] + j], ch) for j, ch in enumerate(CRIB_B[1])]

        for spec_name, col_order in col_specs:
            perm = build_keyed_col_perm(n, col_order)
            for order in ("trans_outer", "sub_outer"):
                if order == "trans_outer":
                    work_ct = invert_perm(ct_masked, perm)
                    a_pairs = crib_a_old
                    b_pairs = crib_b_old
                else:
                    work_ct = ct_masked
                    old_to_pos = {old_i: new_i for new_i, old_i in enumerate(perm)}
                    a_pairs = [(old_to_pos[old_i], ch) for old_i, ch in crib_a_old]
                    b_pairs = [(old_to_pos[old_i], ch) for old_i, ch in crib_b_old]

                for alph_name, alph in ALPHABETS.items():
                    idx_map = alph_idx[alph_name]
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
                                    "mask": mask_name,
                                    "col_spec": spec_name,
                                    "order": order,
                                    "alphabet": alph_name,
                                    "mode": mode,
                                    "key_len": key_len,
                                    "holdout_checked": checked,
                                    "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
                                })

    results = {
        "round_trip_passed": True,
        "tested_configs": tested,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp08_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
