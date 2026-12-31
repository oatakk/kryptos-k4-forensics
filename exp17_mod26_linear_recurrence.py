#!/usr/bin/env python3
"""
Kryptos K4 - Exp17: Mod-26 Linear Recurrence Keystream (1-tap LCG & 2-tap LFSR)
Genuinely distinct from exp13 (mod-10 Gromark) and exp01-16:
generates full mod-26 aperiodic keystreams via:
  k[i] = (a * k[i-1] + b * k[i-2] + c) mod 26

Search space:
  - 4 historical alphabets: STD, KRYPTOS, PALIMPSEST, ABSCISSA (16 ordered pairs)
  - 2 modes: vigenere, beaufort
  - All (a, b) in [0..25]^2 \ {(0,0)} and c in [0..25] (c solved analytically)
  - Total effective configs: 561,600
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Strict EASTNORTHEAST (train + 10 internal checks) -> BERLINCLOCK (11 holdout checks)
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
STD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def build_alphabet(keyword: str) -> str:
    seen = set()
    out = []
    for ch in keyword + STD:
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
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def gen_keystream(k0: int, k1: int, a: int, b: int, c: int, length: int) -> list[int]:
    ks = [k0 % MOD, k1 % MOD]
    while len(ks) < length:
        ks.append((a * ks[-1] + b * ks[-2] + c) % MOD)
    return ks[:length]


def encrypt_lr(pt: str, ks: list[int], a_pt: str, a_ct: str, mode: str) -> str:
    pt_m = ALPH_IDX[a_pt]
    ct_a = ALPHABETS[a_ct]
    out = []
    for ch, k in zip(pt, ks):
        p = pt_m[ch]
        c_idx = (p + k) % MOD if mode == "vigenere" else (k - p) % MOD
        out.append(ct_a[c_idx])
    return "".join(out)


def decrypt_lr(ct: str, ks: list[int], a_pt: str, a_ct: str, mode: str) -> str:
    ct_m = ALPH_IDX[a_ct]
    pt_a = ALPHABETS[a_pt]
    out = []
    for ch, k in zip(ct, ks):
        c_idx = ct_m[ch]
        p = (c_idx - k) % MOD if mode == "vigenere" else (k - c_idx) % MOD
        out.append(pt_a[p])
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    ks = gen_keystream(5, 11, 7, 3, 19, 97)
    for mode in ("vigenere", "beaufort"):
        ct = encrypt_lr(sample_pt, ks, "KRYPTOS", "ABSCISSA", mode)
        assert decrypt_lr(ct, ks, "KRYPTOS", "ABSCISSA", mode) == sample_pt
    return True


def scan_ciphertext(ct: str) -> tuple[list[dict], int]:
    a_start, a_txt = CRIB_A
    b_start, b_txt = CRIB_B
    hits = []
    effective_configs = 0

    for pt_name in ALPHABETS:
        pt_m = ALPH_IDX[pt_name]
        a_p = [pt_m[ch] for ch in a_txt]
        b_p = [pt_m[ch] for ch in b_txt]

        for ct_name in ALPHABETS:
            ct_m = ALPH_IDX[ct_name]
            a_c = [ct_m[ct[a_start + j]] for j in range(len(a_txt))]
            b_c = [ct_m[ct[b_start + j]] for j in range(len(b_txt))]

            for mode in ("vigenere", "beaufort"):
                if mode == "vigenere":
                    k_a = [(c - p) % MOD for c, p in zip(a_c, a_p)]
                    k_b = [(c - p) % MOD for c, p in zip(b_c, b_p)]
                else:
                    k_a = [(c + p) % MOD for c, p in zip(a_c, a_p)]
                    k_b = [(c + p) % MOD for c, p in zip(b_c, b_p)]

                k0, k1, k2 = k_a[0], k_a[1], k_a[2]

                for a in range(MOD):
                    for b in range(MOD):
                        if a == 0 and b == 0:
                            continue
                        effective_configs += MOD
                        c_val = (k2 - a * k1 - b * k0) % MOD

                        # Verify remaining 10 positions of EASTNORTHEAST
                        ok = True
                        for j in range(3, len(k_a)):
                            if (a * k_a[j - 1] + b * k_a[j - 2] + c_val) % MOD != k_a[j]:
                                ok = False
                                break
                        if not ok:
                            continue

                        # Step forward from index 33 to index 73 and holdout on BERLINCLOCK
                        prev2, prev1 = k_a[-2], k_a[-1]
                        for pos in range(a_start + len(k_a), b_start + len(k_b)):
                            nxt = (a * prev1 + b * prev2 + c_val) % MOD
                            if pos >= b_start and nxt != k_b[pos - b_start]:
                                ok = False
                                break
                            prev2, prev1 = prev1, nxt

                        if ok:
                            hits.append({
                                "a_pt": pt_name,
                                "a_ct": ct_name,
                                "mode": mode,
                                "a": a,
                                "b": b,
                                "c": c_val,
                                "k21": k0,
                                "k22": k1,
                            })

    return hits, effective_configs


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    hits, effective_configs = scan_ciphertext(K4_CT)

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
    out_path = out_dir / "exp17_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested effective configs: {effective_configs}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
