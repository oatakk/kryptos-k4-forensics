#!/usr/bin/env python3
"""
Kryptos K4 - Exp10: 2-Character Block (Digraphic) Feistel/Shear Mixing over Mod 26
Genuinely distinct from exp01-09: couples adjacent plaintext pairs (p0, p1) -> (c0, c1)
across all 26 letters (unlike 5x5 Playfair/Four-Square):
  c0 = (p0 + a * p1 + k0) mod 26
  c1 = (p1 + b * c0 + k1) mod 26

Search space:
  - Pair alignments: even_pairs (0-1, 2-3, ...) and odd_pairs (1-2, 3-4, ...)
  - Alphabet pairs (A_pt, A_ct): STD, KRYPTOS (4 ordered pairs)
  - Parameters: a=1..25, b=1..25, k0=0..25, k1=0..25 (k0, k1 solved analytically from first crib pair)
  - Total effective configs: 3,380,000
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Strict EASTNORTHEAST (6 full pairs) -> BERLINCLOCK (5 full pairs) holdout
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


def encrypt_digraphic(
    pt: str, a_pt: str, a_ct: str, offset: int, a: int, b: int, k0: int, k1: int
) -> str:
    pt_map = {ch: i for i, ch in enumerate(a_pt)}
    out = list(pt)
    for i in range(offset, len(pt) - 1, 2):
        p0 = pt_map[pt[i]]
        p1 = pt_map[pt[i + 1]]
        c0 = (p0 + a * p1 + k0) % MOD
        c1 = (p1 + b * c0 + k1) % MOD
        out[i] = a_ct[c0]
        out[i + 1] = a_ct[c1]
    return "".join(out)


def decrypt_digraphic(
    ct: str, a_pt: str, a_ct: str, offset: int, a: int, b: int, k0: int, k1: int
) -> str:
    ct_map = {ch: i for i, ch in enumerate(a_ct)}
    out = list(ct)
    for i in range(offset, len(ct) - 1, 2):
        c0 = ct_map[ct[i]]
        c1 = ct_map[ct[i + 1]]
        p1 = (c1 - b * c0 - k1) % MOD
        p0 = (c0 - a * p1 - k0) % MOD
        out[i] = a_pt[p0]
        out[i + 1] = a_pt[p1]
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    for offset in (0, 1):
        ct = encrypt_digraphic(sample_pt, ALPHABETS["KRYPTOS"], ALPHABETS["STD"], offset, 7, 11, 3, 19)
        pt_back = decrypt_digraphic(ct, ALPHABETS["KRYPTOS"], ALPHABETS["STD"], offset, 7, 11, 3, 19)
        assert pt_back == sample_pt, f"Sanity round-trip failed for offset={offset}"
    return True


def get_full_crib_pairs(start: int, text: str, offset: int) -> list[tuple[int, str, str]]:
    """Returns list of (pos0, pt0, pt1) for pairs fully contained inside [start, start+len)."""
    end = start + len(text)
    pairs = []
    first = start if (start - offset) % 2 == 0 else start + 1
    for pos0 in range(first, end - 1, 2):
        pairs.append((pos0, text[pos0 - start], text[pos0 + 1 - start]))
    return pairs


def scan_ciphertext(ct: str) -> tuple[list[dict], int]:
    hits = []
    effective_configs = 0

    for offset, align_name in ((0, "even_pairs"), (1, "odd_pairs")):
        a_pairs_raw = get_full_crib_pairs(CRIB_A[0], CRIB_A[1], offset)
        b_pairs_raw = get_full_crib_pairs(CRIB_B[0], CRIB_B[1], offset)

        for pt_name in ALPHABETS:
            pt_map = ALPH_IDX[pt_name]
            a_p = [(pos0, pt_map[ch0], pt_map[ch1]) for pos0, ch0, ch1 in a_pairs_raw]
            b_p = [(pos0, pt_map[ch0], pt_map[ch1]) for pos0, ch0, ch1 in b_pairs_raw]

            for ct_name in ALPHABETS:
                ct_map = ALPH_IDX[ct_name]
                a_pc = [(p0, p1, ct_map[ct[pos0]], ct_map[ct[pos0 + 1]]) for pos0, p0, p1 in a_p]
                b_pc = [(p0, p1, ct_map[ct[pos0]], ct_map[ct[pos0 + 1]]) for pos0, p0, p1 in b_p]

                p0_0, p1_0, c0_0, c1_0 = a_pc[0]

                for a in range(1, MOD):
                    k0 = (c0_0 - p0_0 - a * p1_0) % MOD
                    # Check c0 equation on all remaining CRIB_A pairs before looping b
                    ok_a0 = True
                    for p0, p1, c0, _ in a_pc[1:]:
                        if (p0 + a * p1 + k0) % MOD != c0:
                            ok_a0 = False
                            break
                    if not ok_a0:
                        effective_configs += (MOD - 1) * MOD * MOD
                        continue

                    for b in range(1, MOD):
                        effective_configs += MOD * MOD
                        k1 = (c1_0 - p1_0 - b * c0_0) % MOD
                        ok = True
                        for _, p1, c0, c1 in a_pc[1:]:
                            if (p1 + b * c0 + k1) % MOD != c1:
                                ok = False
                                break
                        if not ok:
                            continue
                        # Strict holdout on CRIB_B (5 full pairs)
                        for p0, p1, c0, c1 in b_pc:
                            if (p0 + a * p1 + k0) % MOD != c0 or (p1 + b * c0 + k1) % MOD != c1:
                                ok = False
                                break
                        if ok:
                            hits.append({
                                "alignment": align_name,
                                "a_pt": pt_name,
                                "a_ct": ct_name,
                                "a": a,
                                "b": b,
                                "k0": k0,
                                "k1": k1,
                                "train_pairs": len(a_pc),
                                "holdout_pairs": len(b_pc),
                            })

    return hits, effective_configs


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    hits, effective_configs = scan_ciphertext(K4_CT)

    # Shuffled negative control (20 trials)
    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars))
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_effective_configs": effective_configs,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp10_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested effective configs: {effective_configs}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()


