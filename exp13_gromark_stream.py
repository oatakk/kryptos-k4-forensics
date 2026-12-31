#!/usr/bin/env python3
"""
Kryptos K4 - Exp13: Gromark (5-Digit Lagged-Fibonacci Mod-10) Stream Cipher
Genuinely distinct from exp01-12: non-repeating decimal keystream generated from
a 5-digit primer via d[i] = (d[i-5] + d[i-4]) mod 10.

Search space:
  - Primers: all 100,000 5-digit primers (00000..99999)
  - Base offsets: 0..25 -> shift(i) = (base + d[i]) mod 26
  - Alphabet pairs (6): (STD,STD), (KRYPTOS,KRYPTOS), (PALIMPSEST,PALIMPSEST),
                        (ABSCISSA,ABSCISSA), (KRYPTOS,STD), (STD,KRYPTOS)
  - Modes: vigenere, beaufort
  - Total effective configs: 31,200,000
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Exact 24/24 crib match + best partial score vs 20 shuffled K4 negative controls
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
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}

ALPH_PAIRS = [
    ("STD", "STD"),
    ("KRYPTOS", "KRYPTOS"),
    ("PALIMPSEST", "PALIMPSEST"),
    ("ABSCISSA", "ABSCISSA"),
    ("KRYPTOS", "STD"),
    ("STD", "KRYPTOS"),
]


def gromark_stream(primer: tuple[int, int, int, int, int], length: int) -> list[int]:
    d = list(primer)
    while len(d) < length:
        d.append((d[-5] + d[-4]) % 10)
    return d[:length]


def encrypt_gromark(
    pt: str, primer: tuple[int, int, int, int, int], base: int, a_pt: str, a_ct: str, mode: str
) -> str:
    stream = gromark_stream(primer, len(pt))
    pt_m = ALPH_IDX[a_pt]
    ct_a = ALPHABETS[a_ct]
    out = []
    for ch, d in zip(pt, stream):
        p = pt_m[ch]
        sh = (base + d) % MOD
        c = (p + sh) % MOD if mode == "vigenere" else (sh - p) % MOD
        out.append(ct_a[c])
    return "".join(out)


def decrypt_gromark(
    ct: str, primer: tuple[int, int, int, int, int], base: int, a_pt: str, a_ct: str, mode: str
) -> str:
    stream = gromark_stream(primer, len(ct))
    ct_m = ALPH_IDX[a_ct]
    pt_a = ALPHABETS[a_pt]
    out = []
    for ch, d in zip(ct, stream):
        c = ct_m[ch]
        sh = (base + d) % MOD
        p = (c - sh) % MOD if mode == "vigenere" else (sh - c) % MOD
        out.append(pt_a[p])
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    primer = (2, 3, 4, 5, 2)
    for mode in ("vigenere", "beaufort"):
        ct = encrypt_gromark(sample_pt, primer, 7, "KRYPTOS", "STD", mode)
        assert decrypt_gromark(ct, primer, 7, "KRYPTOS", "STD", mode) == sample_pt
    return True


def scan_ciphertext(ct: str) -> tuple[list[dict], int, int]:
    """
    Analytical arc filter + exact 100,000-primer verification whenever all 24
    required shifts fall in [0..9] after subtracting base.
    Also tracks max crib positions falling inside any 10-element arc.
    """
    crib_positions = (
        [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
        + [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]
    )
    hits = []
    effective_configs = 0
    max_in_arc = 0

    for a_pt, a_ct in ALPH_PAIRS:
        pt_m = ALPH_IDX[a_pt]
        ct_m = ALPH_IDX[a_ct]
        pc = [(pos, pt_m[ch], ct_m[ct[pos]]) for pos, ch in crib_positions]

        for mode in ("vigenere", "beaufort"):
            if mode == "vigenere":
                raw = [(pos, (c - p) % MOD) for pos, p, c in pc]
            else:
                raw = [(pos, (c + p) % MOD) for pos, p, c in pc]

            for base in range(MOD):
                effective_configs += 100000
                digits_req = [(pos, (r - base) % MOD) for pos, r in raw]
                in_arc = sum(1 for _, d in digits_req if d < 10)
                if in_arc > max_in_arc:
                    max_in_arc = in_arc

                if in_arc == 24:
                    # Only if all 24 shifts fit in 0..9 do we sweep all 100,000 primers
                    req_map = dict(digits_req)
                    for n in range(100000):
                        primer = (
                            (n // 10000) % 10,
                            (n // 1000) % 10,
                            (n // 100) % 10,
                            (n // 10) % 10,
                            n % 10,
                        )
                        st = gromark_stream(primer, 74)
                        if all(st[pos] == d for pos, d in req_map.items()):
                            hits.append({
                                "a_pt": a_pt,
                                "a_ct": a_ct,
                                "mode": mode,
                                "base": base,
                                "primer": f"{n:05d}",
                            })

    return hits, effective_configs, max_in_arc


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    hits, effective_configs, max_in_arc = scan_ciphertext(K4_CT)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    neg_max_arc = []
    for _ in range(20):
        rng.shuffle(chars)
        nh, _, ma = scan_ciphertext("".join(chars))
        neg_hits += len(nh)
        neg_max_arc.append(ma)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_effective_configs": effective_configs,
        "k4_max_cribs_in_mod10_arc": max_in_arc,
        "negative_control_20_shuffled": {
            "hits": neg_hits,
            "max_cribs_in_mod10_arc": max(neg_max_arc),
            "mean_max_in_arc": round(sum(neg_max_arc) / len(neg_max_arc), 3),
        },
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp13_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested effective configs: {effective_configs}")
    print(f"K4 max cribs in mod-10 arc: {max_in_arc}/24")
    print(f"Negative control (20 shuffled): hits={neg_hits}, max_in_arc={max(neg_max_arc)}/24")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
