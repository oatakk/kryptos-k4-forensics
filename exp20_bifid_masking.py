#!/usr/bin/env python3
"""
Kryptos K4 - Exp20: Bifid Fractionation Masking (Two Non-Standard Models)
Because K4_CT contains all 26 letters, pure 5x5 Bifid cannot be the sole outer layer.
Tests two Scheidt-aligned masking architectures:
  1) 25+1 Passthrough Bifid: 1 letter (J, W, X, Q, Z) passes through untouched;
     remaining 25 letters undergo Bifid (row-first or col-first, P=2..30).
  2) Inner 5x5 Bifid (I=J) + Outer Vigenere/Beaufort (Caesar 0..25 or historical keywords).

Validation:
  - Round-trip bijection sanity test
  - Exact 24-char crib match (EASTNORTHEAST @ 21..33, BERLINCLOCK @ 63..73)
  - 20 shuffled K4 negative controls through exact same scanner
"""

import json
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)
N = len(K4_CT)
CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")
STD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
STD_IDX = {ch: i for i, ch in enumerate(STD)}
MOD = 26

SQUARE_KEYWORDS = ["STD", "KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLINCLOCK"]
OUTER_KEYWORDS = [
    "KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLINCLOCK",
    "EASTNORTHEAST", "SHADOW", "SANBORN", "SCHEIDT", "LANGLEY",
]
PASSTHROUGH_CHARS = ["J", "W", "X", "Q", "Z"]


def build_square(keyword: str, omit: str) -> tuple[dict[str, tuple[int, int]], list[list[str]]]:
    base = "" if keyword == "STD" else keyword
    seen = {omit}
    letters = []
    for ch in base + STD:
        if ch not in seen:
            seen.add(ch)
            letters.append(ch)
    grid = [letters[r * 5 : (r + 1) * 5] for r in range(5)]
    pos = {letters[i]: (i // 5, i % 5) for i in range(25)}
    return pos, grid


def bifid_encrypt_block(block: str, pos: dict, grid: list, col_first: bool) -> str:
    rows, cols = [], []
    for ch in block:
        r, c = pos[ch]
        rows.append(r)
        cols.append(c)
    stream = (cols + rows) if col_first else (rows + cols)
    out = []
    for i in range(0, len(stream), 2):
        r, c = (stream[i + 1], stream[i]) if col_first else (stream[i], stream[i + 1])
        out.append(grid[r][c])
    return "".join(out)


def bifid_decrypt_block(block: str, pos: dict, grid: list, col_first: bool) -> str:
    stream = []
    for ch in block:
        r, c = pos[ch]
        if col_first:
            stream.extend([c, r])
        else:
            stream.extend([r, c])
    half = len(block)
    first, second = stream[:half], stream[half:]
    out = []
    for i in range(half):
        r, c = (second[i], first[i]) if col_first else (first[i], second[i])
        out.append(grid[r][c])
    return "".join(out)


def bifid_decrypt_passthrough(ct: str, period: int, pos: dict, grid: list, omit: str, col_first: bool) -> str:
    # Extract non-omitted characters, decrypt by period, re-insert omitted chars at original positions
    kept_idx = [i for i, ch in enumerate(ct) if ch != omit]
    kept_str = "".join(ct[i] for i in kept_idx)
    dec_kept = []
    for i in range(0, len(kept_str), period):
        dec_kept.append(bifid_decrypt_block(kept_str[i : i + period], pos, grid, col_first))
    dec_str = "".join(dec_kept)
    out = list(ct)
    for idx, ch in zip(kept_idx, dec_str):
        out[idx] = ch
    return "".join(out)


def bifid_encrypt_passthrough(pt: str, period: int, pos: dict, grid: list, omit: str, col_first: bool) -> str:
    kept_idx = [i for i, ch in enumerate(pt) if ch != omit]
    kept_str = "".join(pt[i] for i in kept_idx)
    enc_kept = []
    for i in range(0, len(kept_str), period):
        enc_kept.append(bifid_encrypt_block(kept_str[i : i + period], pos, grid, col_first))
    enc_str = "".join(enc_kept)
    out = list(pt)
    for idx, ch in zip(kept_idx, enc_str):
        out[idx] = ch
    return "".join(out)


def apply_outer_decrypt(ct: str, key: list[int], mode: str) -> str:
    L = len(key)
    out = []
    for i, ch in enumerate(ct):
        c = STD_IDX[ch]
        k = key[i % L]
        p = (c - k) % MOD if mode == "vigenere" else (k - c) % MOD
        out.append(STD[p])
    return "".join(out)


def check_cribs(pt: str, ij_merge: bool) -> bool:
    if ij_merge:
        a_exp = CRIB_A[1].replace("J", "I")
        b_exp = CRIB_B[1].replace("J", "I")
        a_got = pt[CRIB_A[0] : CRIB_A[0] + len(a_exp)].replace("J", "I")
        b_got = pt[CRIB_B[0] : CRIB_B[0] + len(b_exp)].replace("J", "I")
        return a_got == a_exp and b_got == b_exp
    return (
        pt[CRIB_A[0] : CRIB_A[0] + len(CRIB_A[1])] == CRIB_A[1]
        and pt[CRIB_B[0] : CRIB_B[0] + len(CRIB_B[1])] == CRIB_B[1]
    )


def run_code_sanity_tests() -> bool:
    sample = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    pos, grid = build_square("KRYPTOS", "J")
    for col_first in (False, True):
        for period in (5, 7, 13):
            ct = bifid_encrypt_passthrough(sample, period, pos, grid, "J", col_first)
            pt = bifid_decrypt_passthrough(ct, period, pos, grid, "J", col_first)
            assert pt == sample
    return True


def scan_ciphertext(ct: str) -> tuple[list[dict], int]:
    hits = []
    tested = 0

    # Model 1: 25+1 Passthrough Bifid
    for sq_kw in SQUARE_KEYWORDS:
        for omit in PASSTHROUGH_CHARS:
            pos, grid = build_square(sq_kw, omit)
            for col_first in (False, True):
                for period in range(2, 31):
                    tested += 1
                    pt = bifid_decrypt_passthrough(ct, period, pos, grid, omit, col_first)
                    if check_cribs(pt, ij_merge=False):
                        hits.append({
                            "model": "passthrough_bifid",
                            "square": sq_kw,
                            "omit": omit,
                            "col_first": col_first,
                            "period": period,
                            "pt_preview": pt[:45],
                        })

    # Model 2: Outer Vig/Beau (Caesar 0..25 + historical keywords) -> Inner 5x5 Bifid (I=J)
    outer_keys = [([s], f"caesar_{s}") for s in range(MOD)] + [
        ([STD_IDX[ch] for ch in kw], kw) for kw in OUTER_KEYWORDS
    ]
    squares_ij = {kw: build_square(kw, "J") for kw in SQUARE_KEYWORDS}

    for key_nums, key_name in outer_keys:
        for mode in ("vigenere", "beaufort"):
            inter = apply_outer_decrypt(ct, key_nums, mode)
            # If inner layer was pure 5x5 Bifid (I=J), intermediate text cannot contain 'J'
            if "J" in inter:
                tested += len(SQUARE_KEYWORDS) * 2 * 29
                continue
            for sq_kw, (pos, grid) in squares_ij.items():
                for col_first in (False, True):
                    for period in range(2, 31):
                        tested += 1
                        dec = "".join(
                            bifid_decrypt_block(inter[i : i + period], pos, grid, col_first)
                            for i in range(0, N, period)
                        )
                        if check_cribs(dec, ij_merge=True):
                            hits.append({
                                "model": "inner_bifid_outer_sub",
                                "outer_key": key_name,
                                "outer_mode": mode,
                                "square": sq_kw,
                                "col_first": col_first,
                                "period": period,
                                "pt_preview": dec[:45],
                            })

    return hits, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    hits, tested = scan_ciphertext(K4_CT)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars))
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp20_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    if hits:
        print("Sample hit:", hits[0])
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
