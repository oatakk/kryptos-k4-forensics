#!/usr/bin/env python3
"""
Kryptos K4 - Exp15: Reflectorless 2-Rotor Mechanical Stepping Machine
Genuinely distinct from exp01-14: non-commutative composition of two stepped
permutations (R1, R2) with odometer-style notch stepping (allows self-encryption
such as S->S and K->K, unlike reflector Enigma).

Search space:
  - 4 historical rotor wirings: STD, KRYPTOS, PALIMPSEST, ABSCISSA (16 ordered pairs)
  - All 26 x 26 initial rotor positions (s1_0, s2_0)
  - All 26 notch positions on Rotor 1
  - Total configs: 281,216 (zero free parameters)
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Exact 24/24 crib match (EASTNORTHEAST -> BERLINCLOCK) vs 10 shuffled K4 controls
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
STD_IDX = {ch: i for i, ch in enumerate(STD)}


def build_alphabet(keyword: str) -> str:
    seen = set()
    out = []
    for ch in keyword + STD:
        if ch not in seen:
            seen.add(ch)
            out.append(ch)
    return "".join(out)


ROTORS = {
    name: [STD_IDX[ch] for ch in build_alphabet(kw)]
    for name, kw in [
        ("STD", ""),
        ("KRYPTOS", "KRYPTOS"),
        ("PALIMPSEST", "PALIMPSEST"),
        ("ABSCISSA", "ABSCISSA"),
    ]
}

ROTORS_INV = {}
for name, r in ROTORS.items():
    inv = [0] * MOD
    for i, v in enumerate(r):
        inv[v] = i
    ROTORS_INV[name] = inv


def encrypt_2rotor(pt: str, r1: list[int], r2: list[int], s1: int, s2: int, notch: int) -> str:
    out = []
    for ch in pt:
        p = STD_IDX[ch]
        x = (r1[(p + s1) % MOD] - s1) % MOD
        c = (r2[(x + s2) % MOD] - s2) % MOD
        out.append(STD[c])
        if s1 == notch:
            s2 = (s2 + 1) % MOD
        s1 = (s1 + 1) % MOD
    return "".join(out)


def decrypt_2rotor(ct: str, r1_inv: list[int], r2_inv: list[int], s1: int, s2: int, notch: int) -> str:
    out = []
    for ch in ct:
        c = STD_IDX[ch]
        x = (r2_inv[(c + s2) % MOD] - s2) % MOD
        p = (r1_inv[(x + s1) % MOD] - s1) % MOD
        out.append(STD[p])
        if s1 == notch:
            s2 = (s2 + 1) % MOD
        s1 = (s1 + 1) % MOD
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    ct = encrypt_2rotor(sample_pt, ROTORS["KRYPTOS"], ROTORS["ABSCISSA"], 7, 19, 13)
    pt_back = decrypt_2rotor(ct, ROTORS_INV["KRYPTOS"], ROTORS_INV["ABSCISSA"], 7, 19, 13)
    assert pt_back == sample_pt
    return True


def precompute_stepping(max_len: int) -> dict[tuple[int, int], tuple[list[int], list[int]]]:
    """For each (s1_0, notch), returns (s1_seq, s2_delta_seq) of length max_len."""
    table = {}
    for s1_0 in range(MOD):
        for notch in range(MOD):
            s1_seq = []
            s2_del = []
            s1 = s1_0
            d2 = 0
            for _ in range(max_len):
                s1_seq.append(s1)
                s2_del.append(d2)
                if s1 == notch:
                    d2 = (d2 + 1) % MOD
                s1 = (s1 + 1) % MOD
            table[(s1_0, notch)] = (s1_seq, s2_del)
    return table


def scan_ciphertext(
    ct: str, step_table: dict[tuple[int, int], tuple[list[int], list[int]]]
) -> tuple[list[dict], int]:
    ct_nums = [STD_IDX[ch] for ch in ct]
    a_checks = [(CRIB_A[0] + j, STD_IDX[ch], ct_nums[CRIB_A[0] + j]) for j, ch in enumerate(CRIB_A[1])]
    b_checks = [(CRIB_B[0] + j, STD_IDX[ch], ct_nums[CRIB_B[0] + j]) for j, ch in enumerate(CRIB_B[1])]

    hits = []
    tested = 0

    for r1_name, r1_inv in ROTORS_INV.items():
        for r2_name, r2_inv in ROTORS_INV.items():
            for (s1_0, notch), (s1_seq, s2_del) in step_table.items():
                # Pre-extract s1 and d2 at crib positions
                a_s1 = [s1_seq[pos] for pos, _, _ in a_checks]
                a_d2 = [s2_del[pos] for pos, _, _ in a_checks]
                b_s1 = [s1_seq[pos] for pos, _, _ in b_checks]
                b_d2 = [s2_del[pos] for pos, _, _ in b_checks]

                for s2_0 in range(MOD):
                    tested += 1
                    ok = True
                    for idx_j in range(len(a_checks)):
                        _, p_exp, c_val = a_checks[idx_j]
                        s1 = a_s1[idx_j]
                        s2 = (s2_0 + a_d2[idx_j]) % MOD
                        x = (r2_inv[(c_val + s2) % MOD] - s2) % MOD
                        if (r1_inv[(x + s1) % MOD] - s1) % MOD != p_exp:
                            ok = False
                            break
                    if not ok:
                        continue

                    for idx_j in range(len(b_checks)):
                        _, p_exp, c_val = b_checks[idx_j]
                        s1 = b_s1[idx_j]
                        s2 = (s2_0 + b_d2[idx_j]) % MOD
                        x = (r2_inv[(c_val + s2) % MOD] - s2) % MOD
                        if (r1_inv[(x + s1) % MOD] - s1) % MOD != p_exp:
                            ok = False
                            break
                    if ok:
                        pt = decrypt_2rotor(ct, r1_inv, r2_inv, s1_0, s2_0, notch)
                        hits.append({
                            "r1": r1_name,
                            "r2": r2_name,
                            "s1_0": s1_0,
                            "s2_0": s2_0,
                            "notch": notch,
                            "plaintext": pt,
                        })

    return hits, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    step_table = precompute_stepping(74)
    hits, tested = scan_ciphertext(K4_CT, step_table)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(10):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars), step_table)
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_10_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp15_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (10 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
