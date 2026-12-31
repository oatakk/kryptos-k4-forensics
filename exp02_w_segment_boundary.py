#!/usr/bin/env python3
"""
Kryptos K4 - Exp02: W-Segment Boundary Hypothesis Runner
Tests 3 constrained, low-parameter variants where 'W' acts as a segment boundary
(without deleting characters):
  1) Key-Pointer Reset at 'W' (Vigenere / Beaufort, Standard & KRYPTOS alphabet, L=1..12)
  2) Progressive Segment Shift (seg_id * delta mod 26, delta=1..25)
  3) Segment-Internal Transposition (reverse, even/odd, col 2..5) + Global Substitution

Includes:
  - Exact round-trip unit test on K1-K3 style plaintext
  - Strict Train/Holdout crib validation (EASTNORTHEAST <-> BERLINCLOCK)
  - JSON export to runs/exp02_results.json
"""

import json
import math
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)

# 0-based crib slices (1-based: 22-34 and 64-74)
CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}

MOD = 26


def build_segments(text: str, boundary_char: str = "W") -> list[tuple[int, int]]:
    """Returns (start, end_exclusive) index spans between boundary_char positions."""
    w_pos = [i for i, ch in enumerate(text) if ch == boundary_char]
    spans = []
    start = 0
    for wp in w_pos:
        if wp > start:
            spans.append((start, wp))
        start = wp + 1
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def get_seg_info(text: str, boundary_char: str = "W") -> list[tuple[int, int]]:
    """For each index i, returns (segment_id, offset_in_segment)."""
    seg_id = 0
    offset = 0
    info = []
    for ch in text:
        info.append((seg_id, offset))
        if ch == boundary_char:
            seg_id += 1
            offset = 0
        else:
            offset += 1
    return info


def required_key_shift(pt_ch: str, ct_ch: str, alph: str, mode: str) -> int:
    p = alph.index(pt_ch)
    c = alph.index(ct_ch)
    if mode == "vigenere":
        return (c - p) % MOD
    if mode == "beaufort":
        return (c + p) % MOD
    raise ValueError(mode)


def decrypt_char(ct_ch: str, key_shift: int, alph: str, mode: str) -> str:
    c = alph.index(ct_ch)
    if mode == "vigenere":
        return alph[(c - key_shift) % MOD]
    if mode == "beaufort":
        return alph[(key_shift - c) % MOD]
    raise ValueError(mode)


def encrypt_char(pt_ch: str, key_shift: int, alph: str, mode: str) -> str:
    p = alph.index(pt_ch)
    if mode == "vigenere":
        return alph[(p + key_shift) % MOD]
    if mode == "beaufort":
        return alph[(key_shift - p) % MOD]
    raise ValueError(mode)


def permute_segment(seg: str, rule: str) -> str:
    n = len(seg)
    if n <= 1 or rule == "identity":
        return seg
    if rule == "reverse":
        return seg[::-1]
    if rule == "even_odd":
        return seg[0::2] + seg[1::2]
    if rule.startswith("col_"):
        cols = int(rule.split("_")[1])
        rows = math.ceil(n / cols)
        grid = [seg[r * cols : (r + 1) * cols] for r in range(rows)]
        out = []
        for c in range(cols):
            for r in range(rows):
                if c < len(grid[r]):
                    out.append(grid[r][c])
        return "".join(out)
    raise ValueError(rule)


def apply_segment_perm(text: str, rule: str, boundary_char: str = "W") -> str:
    chars = list(text)
    for start, end in build_segments(text, boundary_char):
        chars[start:end] = list(permute_segment(text[start:end], rule))
    return "".join(chars)


def invert_segment_perm(text: str, rule: str, boundary_char: str = "W") -> str:
    """Computes exact inverse of apply_segment_perm using index tracking."""
    idx_map = list(range(len(text)))
    for start, end in build_segments(text, boundary_char):
        seg_len = end - start
        # Map local positions
        local = "".join(chr(65 + i) for i in range(seg_len))
        # Use index list directly for arbitrary segment lengths
        perm_indices = list(range(seg_len))
        if rule == "reverse":
            perm_indices = perm_indices[::-1]
        elif rule == "even_odd":
            perm_indices = perm_indices[0::2] + perm_indices[1::2]
        elif rule.startswith("col_"):
            cols = int(rule.split("_")[1])
            rows = math.ceil(seg_len / cols)
            grid = [perm_indices[r * cols : (r + 1) * cols] for r in range(rows)]
            perm_indices = [grid[r][c] for c in range(cols) for r in range(rows) if c < len(grid[r])]
        idx_map[start:end] = [start + p for p in perm_indices]

    out = [""] * len(text)
    for new_i, old_i in enumerate(idx_map):
        out[old_i] = text[new_i]
    return "".join(out)


def run_round_trip_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLE"
    )
    key = [10, 17, 24, 15, 19, 14, 18]  # KRYPTOS-like shifts
    alph = ALPHABETS["KRYPTOS"]

    # Test 1: Key-pointer reset + progressive shift
    seg_info = get_seg_info(sample_pt, "W")
    delta = 5
    ct_chars = []
    for i, ch in enumerate(sample_pt):
        s_id, off = seg_info[i]
        k = (key[off % len(key)] + s_id * delta) % MOD
        ct_chars.append(encrypt_char(ch, k, alph, "vigenere"))
    ct = "".join(ct_chars)
    pt_back = "".join(
        decrypt_char(ct[i], (key[seg_info[i][1] % len(key)] + seg_info[i][0] * delta) % MOD, alph, "vigenere")
        for i in range(len(ct))
    )
    assert pt_back == sample_pt, "Round-trip failed for Variant 1/2"

    # Test 2: Segment-internal transposition inverse
    for rule in ["reverse", "even_odd", "col_2", "col_3", "col_4", "col_5"]:
        p = apply_segment_perm(sample_pt, rule, "W")
        inv = invert_segment_perm(p, rule, "W")
        assert inv == sample_pt, f"Round-trip failed for perm rule: {rule}"

    return True


def check_crib_consistency(
    ct: str,
    alph: str,
    mode: str,
    key_len: int,
    reset_at_w: bool,
    delta: int,
    seg_info: list[tuple[int, int]],
) -> dict | None:
    """
    Train on CRIB_A, check internal consistency, then validate holdout on CRIB_B.
    Returns hit dict if 100% consistent on both cribs, else None.
    """
    key_map: dict[int, int] = {}

    def process_crib(start_idx: int, crib_text: str, train: bool) -> tuple[bool, int, int]:
        matched = 0
        checked = 0
        for j, pt_ch in enumerate(crib_text):
            idx = start_idx + j
            s_id, off = seg_info[idx]
            k_slot = (off if reset_at_w else idx) % key_len
            raw_shift = required_key_shift(pt_ch, ct[idx], alph, mode)
            base_k = (raw_shift - s_id * delta) % MOD

            if k_slot in key_map:
                checked += 1
                if key_map[k_slot] != base_k:
                    return False, matched, checked
                matched += 1
            elif train:
                key_map[k_slot] = base_k
        return True, matched, checked

    ok_a, _, _ = process_crib(CRIB_A[0], CRIB_A[1], train=True)
    if not ok_a:
        return None

    ok_b, matched_b, checked_b = process_crib(CRIB_B[0], CRIB_B[1], train=False)
    if not ok_b:
        return None

    # Require at least some holdout overlap to avoid trivial unconstrained fits
    if checked_b == 0:
        return None

    return {
        "key_len": key_len,
        "reset_at_w": reset_at_w,
        "delta": delta,
        "holdout_checked": checked_b,
        "holdout_matched": matched_b,
        "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
    }


def main() -> None:
    assert run_round_trip_tests(), "Unit tests failed!"
    seg_info = get_seg_info(K4_CT, "W")

    results = {
        "round_trip_passed": True,
        "variant_1_key_reset_hits": [],
        "variant_2_progressive_shift_hits": [],
        "variant_3_seg_perm_global_sub_hits": [],
        "tested_configs": {"v1": 0, "v2": 0, "v3": 0},
    }

    # Variant 1 & 2
    for alph_name, alph in ALPHABETS.items():
        for mode in ("vigenere", "beaufort"):
            for key_len in range(1, 13):
                # Variant 1: reset_at_w=True, delta=0
                results["tested_configs"]["v1"] += 1
                hit = check_crib_consistency(K4_CT, alph, mode, key_len, True, 0, seg_info)
                if hit:
                    hit.update({"alphabet": alph_name, "mode": mode})
                    results["variant_1_key_reset_hits"].append(hit)

                # Variant 2: progressive shift delta=1..25 (both reset True/False)
                for reset_at_w in (False, True):
                    for delta in range(1, 26):
                        results["tested_configs"]["v2"] += 1
                        hit = check_crib_consistency(K4_CT, alph, mode, key_len, reset_at_w, delta, seg_info)
                        if hit:
                            hit.update({"alphabet": alph_name, "mode": mode})
                            results["variant_2_progressive_shift_hits"].append(hit)

    # Variant 3: Segment-internal transposition + global substitution (delta=0, reset=False)
    for rule in ("reverse", "even_odd", "col_2", "col_3", "col_4", "col_5"):
        inv_ct = invert_segment_perm(K4_CT, rule, "W")
        inv_seg_info = get_seg_info(inv_ct, "W")
        for alph_name, alph in ALPHABETS.items():
            for mode in ("vigenere", "beaufort"):
                for key_len in range(1, 13):
                    results["tested_configs"]["v3"] += 1
                    hit = check_crib_consistency(inv_ct, alph, mode, key_len, False, 0, inv_seg_info)
                    if hit:
                        hit.update({"alphabet": alph_name, "mode": mode, "perm_rule": rule})
                        results["variant_3_seg_perm_global_sub_hits"].append(hit)

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp02_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {results['tested_configs']}")
    print(f"V1 (Key-Pointer Reset) hits: {len(results['variant_1_key_reset_hits'])}")
    print(f"V2 (Progressive Shift) hits: {len(results['variant_2_progressive_shift_hits'])}")
    print(f"V3 (Seg-Perm + Global Sub) hits: {len(results['variant_3_seg_perm_global_sub_hits'])}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
