#!/usr/bin/env python3
"""
Kryptos K4 - Exp07: Progressive-Key Polyalphabetic (Block & Linear) + Transposition
Tests non-repeating progressive shifts with only 1 extra parameter (step = 1..25):
  - block_prog:  shift(pos) = (key[pos % L] + (pos // L) * step) % 26
  - linear_prog: shift(pos) = (key[pos % L] + pos * step) % 26

Masks:
  - full_97:       widths [7, 8, 10, 12, 14]
  - drop_first_96: widths [6, 8, 12, 16]
  - drop_last_96:  widths [6, 8, 12, 16]
Transpositions: none, col_std, col_rev (both layer orders: trans_outer, sub_outer)
Alphabets: STD, KRYPTOS | Modes: vigenere, beaufort | key_len: 1..12 | step: 1..25
Validation: Exact round-trip unit tests + strict EASTNORTHEAST -> BERLINCLOCK holdout.
"""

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


def build_trans_perm(n: int, cols: int, style: str) -> list[int]:
    if style == "none":
        return list(range(n))
    rows = math.ceil(n / cols)
    grid = [list(range(r * cols, min((r + 1) * cols, n))) for r in range(rows)]
    if style == "col_std":
        return [grid[r][c] for c in range(cols) for r in range(rows) if c < len(grid[r])]
    if style == "col_rev":
        return [grid[r][c] for c in reversed(range(cols)) for r in range(rows) if c < len(grid[r])]
    raise ValueError(style)


def apply_perm(text: str, perm: list[int]) -> str:
    return "".join(text[i] for i in perm)


def invert_perm(text: str, perm: list[int]) -> str:
    out = [""] * len(text)
    for new_i, old_i in enumerate(perm):
        out[old_i] = text[new_i]
    return "".join(out)


def prog_offset(pos: int, key_len: int, step: int, prog_type: str) -> int:
    if prog_type == "block_prog":
        return ((pos // key_len) * step) % MOD
    if prog_type == "linear_prog":
        return (pos * step) % MOD
    raise ValueError(prog_type)


def encrypt_prog(text: str, key: list[int], step: int, prog_type: str, alph: str, mode: str) -> str:
    L = len(key)
    out = []
    for i, ch in enumerate(text):
        p = alph.index(ch)
        k = (key[i % L] + prog_offset(i, L, step, prog_type)) % MOD
        c = (p + k) % MOD if mode == "vigenere" else (k - p) % MOD
        out.append(alph[c])
    return "".join(out)


def decrypt_prog(text: str, key: list[int], step: int, prog_type: str, alph: str, mode: str) -> str:
    L = len(key)
    out = []
    for i, ch in enumerate(text):
        c = alph.index(ch)
        k = (key[i % L] + prog_offset(i, L, step, prog_type)) % MOD
        p = (c - k) % MOD if mode == "vigenere" else (k - c) % MOD
        out.append(alph[p])
    return "".join(out)


def run_round_trip_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:96]
    key = [10, 17, 24, 15, 19, 14, 18]
    alph = ALPHABETS["KRYPTOS"]
    perm = build_trans_perm(96, 8, "col_std")

    for prog_type in ("block_prog", "linear_prog"):
        for mode in ("vigenere", "beaufort"):
            ct1 = apply_perm(encrypt_prog(sample_pt, key, 5, prog_type, alph, mode), perm)
            assert decrypt_prog(invert_perm(ct1, perm), key, 5, prog_type, alph, mode) == sample_pt
            ct2 = encrypt_prog(apply_perm(sample_pt, perm), key, 5, prog_type, alph, mode)
            assert invert_perm(decrypt_prog(ct2, key, 5, prog_type, alph, mode), perm) == sample_pt
    return True


def main() -> None:
    assert run_round_trip_tests(), "Unit tests failed!"

    mask_widths = {
        "full_97": [7, 8, 10, 12, 14],
        "drop_first_96": [6, 8, 12, 16],
        "drop_last_96": [6, 8, 12, 16],
    }

    alph_idx = {name: {ch: i for i, ch in enumerate(alph)} for name, alph in ALPHABETS.items()}

    tested = 0
    hits = []

    for mask_name, widths in mask_widths.items():
        ct_masked, old_to_new = apply_mask(K4_CT, mask_name)
        n = len(ct_masked)
        crib_a_old = [(old_to_new[CRIB_A[0] + j], ch) for j, ch in enumerate(CRIB_A[1])]
        crib_b_old = [(old_to_new[CRIB_B[0] + j], ch) for j, ch in enumerate(CRIB_B[1])]

        trans_specs = [(0, "none")] + [
            (cols, style) for cols in widths for style in ("col_std", "col_rev")
        ]

        for cols, style in trans_specs:
            perm = build_trans_perm(n, cols, style)
            orders = ["trans_outer"] if style == "none" else ["trans_outer", "sub_outer"]

            for order in orders:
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
                        # Precompute raw shifts for crib A and crib B
                        if mode == "vigenere":
                            a_raw = [(pos, (idx_map[work_ct[pos]] - idx_map[ch]) % MOD) for pos, ch in a_pairs]
                            b_raw = [(pos, (idx_map[work_ct[pos]] - idx_map[ch]) % MOD) for pos, ch in b_pairs]
                        else:
                            a_raw = [(pos, (idx_map[work_ct[pos]] + idx_map[ch]) % MOD) for pos, ch in a_pairs]
                            b_raw = [(pos, (idx_map[work_ct[pos]] + idx_map[ch]) % MOD) for pos, ch in b_pairs]

                        for prog_type in ("block_prog", "linear_prog"):
                            for key_len in range(1, 13):
                                for step in range(1, 26):
                                    tested += 1
                                    key_map = {}
                                    ok = True
                                    for pos, rsh in a_raw:
                                        slot = pos % key_len
                                        off = ((pos // key_len) * step) if prog_type == "block_prog" else (pos * step)
                                        bk = (rsh - off) % MOD
                                        prev = key_map.get(slot)
                                        if prev is None:
                                            key_map[slot] = bk
                                        elif prev != bk:
                                            ok = False
                                            break
                                    if not ok:
                                        continue

                                    checked = 0
                                    for pos, rsh in b_raw:
                                        slot = pos % key_len
                                        prev = key_map.get(slot)
                                        if prev is not None:
                                            off = ((pos // key_len) * step) if prog_type == "block_prog" else (pos * step)
                                            bk = (rsh - off) % MOD
                                            if prev != bk:
                                                ok = False
                                                break
                                            checked += 1
                                    if ok and checked > 0:
                                        hits.append({
                                            "mask": mask_name,
                                            "cols": cols,
                                            "style": style,
                                            "order": order,
                                            "alphabet": alph_name,
                                            "mode": mode,
                                            "prog_type": prog_type,
                                            "key_len": key_len,
                                            "step": step,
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
    out_path = out_dir / "exp07_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
