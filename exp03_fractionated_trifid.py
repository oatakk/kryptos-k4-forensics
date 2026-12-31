#!/usr/bin/env python3
"""
Kryptos K4 - Exp03: Constrained Fractionated Substitution (3x3x3 Trifid + Optional Transposition)
Note: Pure 5x5 Bifid is mathematically ruled out as final layer because K4 contains all 26 letters.

Tests:
  - 5 keywords (STD, KRYPTOS, PALIMPSEST, ABSCISSA, SANBORN) x 2 '#' placements (end/start)
  - 11 periods: [5, 7, 8, 9, 10, 11, 12, 13, 14, 21, 97]
  - 7 transpositions: none, reverse, col_7, col_8, col_10, col_12, col_14
  - 2 layer orders: Trifid->Trans and Trans->Trifid
Includes:
  - Exact round-trip unit test on K1-K3 style 97-char plaintext
  - Shuffled negative control baseline for crib matches
  - JSON export to runs/exp03_results.json
"""

import json
import math
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)

CRIB_A = (21, "EASTNORTHEAST")  # 13 chars
CRIB_B = (63, "BERLINCLOCK")    # 11 chars

KEYWORDS = ["", "KRYPTOS", "PALIMPSEST", "ABSCISSA", "SANBORN"]
PERIODS = [5, 7, 8, 9, 10, 11, 12, 13, 14, 21, 97]
TRANS_RULES = ["none", "reverse", "col_7", "col_8", "col_10", "col_12", "col_14"]


def build_cube(keyword: str, pad_start: bool = False) -> str:
    seen = set()
    chars = []
    for ch in keyword + "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if ch not in seen:
            seen.add(ch)
            chars.append(ch)
    if pad_start:
        return "#" + "".join(chars)
    return "".join(chars) + "#"


def trifid_encrypt(text: str, cube: str, period: int) -> str:
    pos = {ch: (i // 9, (i % 9) // 3, i % 3) for i, ch in enumerate(cube)}
    out = []
    for i in range(0, len(text), period):
        block = text[i : i + period]
        coords = [pos[ch] for ch in block]
        flat = [c[0] for c in coords] + [c[1] for c in coords] + [c[2] for c in coords]
        for j in range(0, len(flat), 3):
            idx = flat[j] * 9 + flat[j + 1] * 3 + flat[j + 2]
            out.append(cube[idx])
    return "".join(out)


def trifid_decrypt(text: str, cube: str, period: int) -> str:
    pos = {ch: (i // 9, (i % 9) // 3, i % 3) for i, ch in enumerate(cube)}
    out = []
    for i in range(0, len(text), period):
        block = text[i : i + period]
        m = len(block)
        flat = []
        for ch in block:
            a, b, c = pos[ch]
            flat.extend((a, b, c))
        l_part = flat[0:m]
        r_part = flat[m : 2 * m]
        c_part = flat[2 * m : 3 * m]
        for j in range(m):
            idx = l_part[j] * 9 + r_part[j] * 3 + c_part[j]
            out.append(cube[idx])
    return "".join(out)


def apply_trans(text: str, rule: str) -> str:
    if rule == "none":
        return text
    if rule == "reverse":
        return text[::-1]
    if rule.startswith("col_"):
        cols = int(rule.split("_")[1])
        rows = math.ceil(len(text) / cols)
        grid = [text[r * cols : (r + 1) * cols] for r in range(rows)]
        return "".join(grid[r][c] for c in range(cols) for r in range(rows) if c < len(grid[r]))
    raise ValueError(rule)


def invert_trans(text: str, rule: str) -> str:
    if rule == "none":
        return text
    if rule == "reverse":
        return text[::-1]
    if rule.startswith("col_"):
        n = len(text)
        cols = int(rule.split("_")[1])
        rows = math.ceil(n / cols)
        idx_grid = [list(range(r * cols, min((r + 1) * cols, n))) for r in range(rows)]
        perm = [idx_grid[r][c] for c in range(cols) for r in range(rows) if c < len(idx_grid[r])]
        out = [""] * n
        for new_i, old_i in enumerate(perm):
            out[old_i] = text[new_i]
        return "".join(out)
    raise ValueError(rule)


def score_cribs(pt: str) -> tuple[int, int, int]:
    a_start, a_txt = CRIB_A
    b_start, b_txt = CRIB_B
    ma = sum(1 for i, ch in enumerate(a_txt) if pt[a_start + i] == ch)
    mb = sum(1 for i, ch in enumerate(b_txt) if pt[b_start + i] == ch)
    return ma, mb, ma + mb


def run_round_trip_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBXYZ"
    )[:97]
    assert len(sample_pt) == 97
    cube = build_cube("KRYPTOS", pad_start=False)
    for p in (7, 11, 97):
        ct = trifid_encrypt(sample_pt, cube, p)
        assert trifid_decrypt(ct, cube, p) == sample_pt, f"Trifid round-trip failed p={p}"
    for rule in TRANS_RULES:
        t = apply_trans(sample_pt, rule)
        assert invert_trans(t, rule) == sample_pt, f"Trans round-trip failed rule={rule}"
        # Combined order 1: Trans(Trifid(PT))
        ct1 = apply_trans(trifid_encrypt(sample_pt, cube, 7), rule)
        assert trifid_decrypt(invert_trans(ct1, rule), cube, 7) == sample_pt
        # Combined order 2: Trifid(Trans(PT))
        ct2 = trifid_encrypt(apply_trans(sample_pt, rule), cube, 7)
        assert invert_trans(trifid_decrypt(ct2, cube, 7), rule) == sample_pt
    return True


def main() -> None:
    assert run_round_trip_tests(), "Unit tests failed!"

    # Negative control: 200 shuffled K4 strings decrypted with default cube, p=7
    rng = random.Random(1337)
    base_cube = build_cube("KRYPTOS", False)
    neg_scores = []
    chars = list(K4_CT)
    for _ in range(200):
        rng.shuffle(chars)
        pt_neg = trifid_decrypt("".join(chars), base_cube, 7)
        neg_scores.append(score_cribs(pt_neg)[2])
    neg_max = max(neg_scores)
    neg_mean = sum(neg_scores) / len(neg_scores)

    tested = 0
    best_total = -1
    best_cfg = None
    candidates = []

    for kw in KEYWORDS:
        for pad_start in (False, True):
            cube = build_cube(kw, pad_start)
            for p in PERIODS:
                for rule in TRANS_RULES:
                    orders = ["trifid_only"] if rule == "none" else ["trans_outer", "trans_inner"]
                    for order in orders:
                        tested += 1
                        if order == "trifid_only":
                            pt = trifid_decrypt(K4_CT, cube, p)
                        elif order == "trans_outer":
                            pt = trifid_decrypt(invert_trans(K4_CT, rule), cube, p)
                        else:
                            pt = invert_trans(trifid_decrypt(K4_CT, cube, p), rule)

                        ma, mb, total = score_cribs(pt)
                        cfg = {
                            "keyword": kw or "STD",
                            "pad_start": pad_start,
                            "period": p,
                            "trans_rule": rule,
                            "order": order,
                            "crib_a_match": ma,
                            "crib_b_match": mb,
                            "total_match": total,
                            "has_pad_in_pt": "#" in pt,
                        }
                        if total > best_total:
                            best_total = total
                            best_cfg = cfg
                        # Keep only strict candidates (>= 6/24 and above negative control max)
                        if total >= 6 and total > neg_max:
                            cfg["plaintext_preview"] = pt
                            candidates.append(cfg)

    results = {
        "round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_200": {"mean_match": round(neg_mean, 3), "max_match": neg_max},
        "best_observed": best_cfg,
        "candidates": candidates,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp03_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Round-trip unit tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (200 shuffled): mean={neg_mean:.3f}, max={neg_max}/24")
    print(f"Best observed on K4: {best_total}/24 -> {best_cfg}")
    print(f"Candidates (>=6 and > neg_max): {len(candidates)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()

