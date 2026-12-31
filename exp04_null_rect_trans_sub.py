#!/usr/bin/env python3
"""
Kryptos K4 - Exp04: Boundary/Null Trim (96-rect & 92-W) + 2-Stage Transposition/Substitution
Tests both layer orders:
  - trans_outer: CT = Trans(Sub(PT))
  - sub_outer:   CT = Sub(Trans(PT))

Masks (none delete known cribs):
  - full_97:       no trim, widths [7, 8, 10, 12, 14, 16, 21]
  - drop_first_96: drop index 0 (96 chars), widths [4, 6, 8, 12, 16, 24]
  - drop_last_96:  drop index 96 (96 chars), widths [4, 6, 8, 12, 16, 24]
  - drop_W_92:     drop all 'W' (92 chars), widths [4, 23]

Transposition styles: col_std, col_rev, snake_col
Substitution: Vigenere / Beaufort, STD & KRYPTOS alphabets, key_len 1..12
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
    """Returns (masked_text, old_to_new_index_map)."""
    if mask_name == "full_97":
        keep = list(range(len(text)))
    elif mask_name == "drop_first_96":
        keep = list(range(1, len(text)))
    elif mask_name == "drop_last_96":
        keep = list(range(0, len(text) - 1))
    elif mask_name == "drop_W_92":
        keep = [i for i, ch in enumerate(text) if ch != "W"]
    else:
        raise ValueError(mask_name)
    masked = "".join(text[i] for i in keep)
    old_to_new = {old_i: new_i for new_i, old_i in enumerate(keep)}
    return masked, old_to_new


def build_trans_perm(n: int, cols: int, style: str) -> list[int]:
    """Returns perm where Trans(text)[new_i] = text[perm[new_i]]."""
    rows = math.ceil(n / cols)
    grid = [list(range(r * cols, min((r + 1) * cols, n))) for r in range(rows)]
    if style == "col_std":
        return [grid[r][c] for c in range(cols) for r in range(rows) if c < len(grid[r])]
    if style == "col_rev":
        return [grid[r][c] for c in reversed(range(cols)) for r in range(rows) if c < len(grid[r])]
    if style == "snake_col":
        out = []
        for c in range(cols):
            r_iter = range(rows) if c % 2 == 0 else reversed(range(rows))
            for r in r_iter:
                if c < len(grid[r]):
                    out.append(grid[r][c])
        return out
    raise ValueError(style)


def apply_perm(text: str, perm: list[int]) -> str:
    return "".join(text[i] for i in perm)


def invert_perm(text: str, perm: list[int]) -> str:
    out = [""] * len(text)
    for new_i, old_i in enumerate(perm):
        out[old_i] = text[new_i]
    return "".join(out)


def required_shift(pt_ch: str, ct_ch: str, alph: str, mode: str) -> int:
    p = alph.index(pt_ch)
    c = alph.index(ct_ch)
    return (c - p) % MOD if mode == "vigenere" else (c + p) % MOD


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
    )[:96]
    key = [10, 17, 24, 15, 19, 14, 18]
    alph = ALPHABETS["KRYPTOS"]
    for style in ("col_std", "col_rev", "snake_col"):
        perm = build_trans_perm(len(sample_pt), 8, style)
        # Order 1: Trans(Sub(PT))
        ct1 = apply_perm(encrypt_sub(sample_pt, key, alph, "vigenere"), perm)
        assert decrypt_sub(invert_perm(ct1, perm), key, alph, "vigenere") == sample_pt
        # Order 2: Sub(Trans(PT))
        ct2 = encrypt_sub(apply_perm(sample_pt, perm), key, alph, "beaufort")
        assert invert_perm(decrypt_sub(ct2, key, alph, "beaufort"), perm) == sample_pt
    return True


def check_holdout(
    ct_masked: str,
    crib_a_pairs: list[tuple[int, str]],
    crib_b_pairs: list[tuple[int, str]],
    perm: list[int],
    order: str,
    alph: str,
    mode: str,
    key_len: int,
) -> dict | None:
    """
    If order == 'trans_outer': CT = Trans(Sub(PT)) -> InvTrans(CT) = Sub(PT).
    If order == 'sub_outer':   CT = Sub(Trans(PT)) -> CT[new_i] = Sub(PT[old_i]) at slot new_i % key_len.
    """
    if order == "trans_outer":
        work_ct = invert_perm(ct_masked, perm)
        idx_map = {i: i for i in range(len(ct_masked))}
    else:
        work_ct = ct_masked
        idx_map = {old_i: new_i for new_i, old_i in enumerate(perm)}

    key_map: dict[int, int] = {}
    for old_i, pt_ch in crib_a_pairs:
        pos = idx_map[old_i]
        slot = pos % key_len
        sh = required_shift(pt_ch, work_ct[pos], alph, mode)
        if slot in key_map:
            if key_map[slot] != sh:
                return None
        else:
            key_map[slot] = sh

    checked = 0
    matched = 0
    for old_i, pt_ch in crib_b_pairs:
        pos = idx_map[old_i]
        slot = pos % key_len
        sh = required_shift(pt_ch, work_ct[pos], alph, mode)
        if slot in key_map:
            checked += 1
            if key_map[slot] != sh:
                return None
            matched += 1

    if checked == 0:
        return None

    return {
        "key_len": key_len,
        "holdout_checked": checked,
        "holdout_matched": matched,
        "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
    }


def main() -> None:
    assert run_round_trip_tests(), "Unit tests failed!"

    mask_widths = {
        "full_97": [7, 8, 10, 12, 14, 16, 21],
        "drop_first_96": [4, 6, 8, 12, 16, 24],
        "drop_last_96": [4, 6, 8, 12, 16, 24],
        "drop_W_92": [4, 23],
    }

    tested = 0
    hits = []

    for mask_name, widths in mask_widths.items():
        ct_masked, old_to_new = apply_mask(K4_CT, mask_name)
        crib_a_pairs = [(old_to_new[CRIB_A[0] + j], ch) for j, ch in enumerate(CRIB_A[1])]
        crib_b_pairs = [(old_to_new[CRIB_B[0] + j], ch) for j, ch in enumerate(CRIB_B[1])]

        for cols in widths:
            for style in ("col_std", "col_rev", "snake_col"):
                perm = build_trans_perm(len(ct_masked), cols, style)
                for order in ("trans_outer", "sub_outer"):
                    for alph_name, alph in ALPHABETS.items():
                        for mode in ("vigenere", "beaufort"):
                            for key_len in range(1, 13):
                                tested += 1
                                hit = check_holdout(
                                    ct_masked, crib_a_pairs, crib_b_pairs, perm, order, alph, mode, key_len
                                )
                                if hit:
                                    hit.update({
                                        "mask": mask_name,
                                        "cols": cols,
                                        "style": style,
                                        "order": order,
                                        "alphabet": alph_name,
                                        "mode": mode,
                                    })
                                    hits.append(hit)

    results = {
        "round_trip_passed": True,
        "tested_configs": tested,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp04_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
