#!/usr/bin/env python3
"""
Kryptos K4 - Exp05: Aperiodic Autokey (PT-Autokey & CT-Autokey) + Transposition + Null Trim
Tests both layer orders:
  - trans_outer: CT = Trans(Autokey(PT))
  - sub_outer:   CT = Autokey(Trans(PT))

Masks: full_97, drop_first_96, drop_last_96, drop_W_92
Transpositions: none, col_std, col_rev, snake_col
Alphabets: STD, KRYPTOS
Modes: vigenere, beaufort
Autokey types: pt_autokey, ct_autokey (primer length L = 1..12)
Validation: Exact round-trip unit tests + zero-free-parameter crib consistency.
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
    elif mask_name == "drop_W_92":
        keep = [i for i, ch in enumerate(text) if ch != "W"]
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


def enc_ch(pt_ch: str, key_ch: str, alph: str, mode: str) -> str:
    p = alph.index(pt_ch)
    k = alph.index(key_ch)
    return alph[(p + k) % MOD] if mode == "vigenere" else alph[(k - p) % MOD]


def dec_ch(ct_ch: str, key_ch: str, alph: str, mode: str) -> str:
    c = alph.index(ct_ch)
    k = alph.index(key_ch)
    return alph[(c - k) % MOD] if mode == "vigenere" else alph[(k - c) % MOD]


def autokey_encrypt(pt: str, primer: str, alph: str, mode: str, ak_type: str) -> str:
    L = len(primer)
    ct = []
    for i, ch in enumerate(pt):
        if i < L:
            k_ch = primer[i]
        else:
            k_ch = pt[i - L] if ak_type == "pt_autokey" else ct[i - L]
        ct.append(enc_ch(ch, k_ch, alph, mode))
    return "".join(ct)


def autokey_decrypt(ct: str, primer: str, alph: str, mode: str, ak_type: str) -> str:
    L = len(primer)
    pt = []
    for i, ch in enumerate(ct):
        if i < L:
            k_ch = primer[i]
        else:
            k_ch = pt[i - L] if ak_type == "pt_autokey" else ct[i - L]
        pt.append(dec_ch(ch, k_ch, alph, mode))
    return "".join(pt)


def run_round_trip_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:96]
    primer = "KRYPTOS"
    alph = ALPHABETS["KRYPTOS"]
    perm = build_trans_perm(len(sample_pt), 8, "snake_col")

    for ak_type in ("pt_autokey", "ct_autokey"):
        for mode in ("vigenere", "beaufort"):
            # Order 1: Trans(Autokey(PT))
            ct1 = apply_perm(autokey_encrypt(sample_pt, primer, alph, mode, ak_type), perm)
            assert autokey_decrypt(invert_perm(ct1, perm), primer, alph, mode, ak_type) == sample_pt
            # Order 2: Autokey(Trans(PT))
            ct2 = autokey_encrypt(apply_perm(sample_pt, perm), primer, alph, mode, ak_type)
            assert invert_perm(autokey_decrypt(ct2, primer, alph, mode, ak_type), perm) == sample_pt
    return True


def check_autokey_consistency(
    ct_masked: str,
    known_pt_by_old: dict[int, str],
    perm: list[int],
    order: str,
    alph: str,
    mode: str,
    ak_type: str,
    primer_len: int,
) -> dict | None:
    if order == "trans_outer":
        work_ct = invert_perm(ct_masked, perm)
        known_pt = known_pt_by_old
    else:
        work_ct = ct_masked
        old_to_pos = {old_i: new_i for new_i, old_i in enumerate(perm)}
        known_pt = {old_to_pos[old_i]: ch for old_i, ch in known_pt_by_old.items()}

    checked = 0
    matched = 0
    for pos, pt_ch in known_pt.items():
        if pos < primer_len:
            continue
        if ak_type == "ct_autokey":
            key_ch = work_ct[pos - primer_len]
        else:
            prev_pos = pos - primer_len
            if prev_pos not in known_pt:
                continue
            key_ch = known_pt[prev_pos]

        checked += 1
        if dec_ch(work_ct[pos], key_ch, alph, mode) != pt_ch:
            return None
        matched += 1

    # Require at least 4 verified positions to avoid vacuous matches
    if checked < 4:
        return None

    return {
        "primer_len": primer_len,
        "checked": checked,
        "matched": matched,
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
        known_pt_by_old = {}
        for j, ch in enumerate(CRIB_A[1]):
            known_pt_by_old[old_to_new[CRIB_A[0] + j]] = ch
        for j, ch in enumerate(CRIB_B[1]):
            known_pt_by_old[old_to_new[CRIB_B[0] + j]] = ch

        # Build unique (cols, style) list including 'none' once per mask
        trans_specs = [(0, "none")] + [
            (cols, style) for cols in widths for style in ("col_std", "col_rev", "snake_col")
        ]

        for cols, style in trans_specs:
            perm = build_trans_perm(len(ct_masked), cols, style)
            orders = ["trans_outer"] if style == "none" else ["trans_outer", "sub_outer"]
            for order in orders:
                for alph_name, alph in ALPHABETS.items():
                    for mode in ("vigenere", "beaufort"):
                        for ak_type in ("pt_autokey", "ct_autokey"):
                            for primer_len in range(1, 13):
                                tested += 1
                                hit = check_autokey_consistency(
                                    ct_masked, known_pt_by_old, perm, order, alph, mode, ak_type, primer_len
                                )
                                if hit:
                                    hit.update({
                                        "mask": mask_name,
                                        "cols": cols,
                                        "style": style,
                                        "order": order,
                                        "alphabet": alph_name,
                                        "mode": mode,
                                        "ak_type": ak_type,
                                    })
                                    hits.append(hit)

    results = {
        "round_trip_passed": True,
        "tested_configs": tested,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp05_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
