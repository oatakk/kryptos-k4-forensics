#!/usr/bin/env python3
"""
Kryptos K4 - Exp14: Chaocipher (Dynamic Self-Permuting Two-Alphabet Cipher)
Genuinely distinct from exp01-13: both CT (left) and PT (right) alphabets mutate
deterministically after every single character using Byrne's mechanical rule.

Search space:
  - 4 historical base alphabets: STD, KRYPTOS, PALIMPSEST, ABSCISSA (16 ordered pairs)
  - All 26 x 26 circular starting rotations of (left, right)
  - Total configs: 10,816 (zero free parameters)
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Exact 24/24 crib match + best partial score vs 10 shuffled K4 negative controls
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
CRIB_PAIRS = (
    [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
    + [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]
)


def build_alphabet(keyword: str) -> str:
    seen = set()
    out = []
    for ch in keyword + "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if ch not in seen:
            seen.add(ch)
            out.append(ch)
    return "".join(out)


ALPHABETS = {
    "STD": build_alphabet(""),
    "KRYPTOS": build_alphabet("KRYPTOS"),
    "PALIMPSEST": build_alphabet("PALIMPSEST"),
    "ABSCISSA": build_alphabet("ABSCISSA"),
}


def permute_alphabets(left: str, right: str, idx: int) -> tuple[str, str]:
    # Left (CT) alphabet: bring idx to zenith (0), extract pos 1, insert at nadir (13)
    left = left[idx:] + left[:idx]
    left = left[0] + left[2:14] + left[1] + left[14:]
    # Right (PT) alphabet: bring idx to zenith, shift 1 more left, extract pos 2, insert at nadir (13)
    right = right[idx + 1 :] + right[: idx + 1]
    right = right[0:2] + right[3:14] + right[2] + right[14:]
    return left, right


def chaocipher_encrypt(pt: str, left: str, right: str) -> str:
    out = []
    for ch in pt:
        idx = right.index(ch)
        out.append(left[idx])
        left, right = permute_alphabets(left, right, idx)
    return "".join(out)


def chaocipher_decrypt(ct: str, left: str, right: str) -> str:
    out = []
    for ch in ct:
        idx = left.index(ch)
        out.append(right[idx])
        left, right = permute_alphabets(left, right, idx)
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    l_init = ALPHABETS["KRYPTOS"]
    r_init = ALPHABETS["ABSCISSA"]
    ct = chaocipher_encrypt(sample_pt, l_init, r_init)
    assert chaocipher_decrypt(ct, l_init, r_init) == sample_pt
    return True


def scan_ciphertext(ct: str) -> tuple[list[dict], dict, int]:
    exact_hits = []
    best_match = -1
    best_cfg = {}
    tested = 0

    # Only need to decrypt up to index 73 (end of BERLINCLOCK)
    ct_prefix = ct[:74]

    for l_name, l_base in ALPHABETS.items():
        l_rots = [l_base[r:] + l_base[:r] for r in range(26)]
        for r_name, r_base in ALPHABETS.items():
            r_rots = [r_base[r:] + r_base[:r] for r in range(26)]
            for lr, left0 in enumerate(l_rots):
                for rr, right0 in enumerate(r_rots):
                    tested += 1
                    pt = chaocipher_decrypt(ct_prefix, left0, right0)
                    matches = sum(1 for pos, ch in CRIB_PAIRS if pt[pos] == ch)
                    if matches > best_match:
                        best_match = matches
                        best_cfg = {
                            "left_alph": l_name,
                            "right_alph": r_name,
                            "left_rot": lr,
                            "right_rot": rr,
                            "matches": matches,
                        }
                    if matches == 24:
                        full_pt = chaocipher_decrypt(ct, left0, right0)
                        hit = dict(best_cfg)
                        hit["plaintext"] = full_pt
                        exact_hits.append(hit)

    return exact_hits, best_cfg, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    exact_hits, best_cfg, tested = scan_ciphertext(K4_CT)

    # 10 shuffled negative controls
    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_exact = 0
    neg_best = []
    for _ in range(10):
        rng.shuffle(chars)
        eh, bc, _ = scan_ciphertext("".join(chars))
        neg_exact += len(eh)
        neg_best.append(bc["matches"])

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_10_shuffled": {
            "exact_hits": neg_exact,
            "max_partial_match": max(neg_best),
            "mean_best_partial_match": round(sum(neg_best) / len(neg_best), 3),
        },
        "best_observed": best_cfg,
        "exact_hits": exact_hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp14_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (10 shuffled): exact={neg_exact}, max_partial={max(neg_best)}/24")
    print(f"Best observed on K4: {best_cfg}")
    print(f"Exact K4 Hits (24/24): {len(exact_hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
