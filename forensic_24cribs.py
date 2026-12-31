#!/usr/bin/env python3
"""
Kryptos K4 - Forensic Analysis of the 24 Known Crib Positions
No cipher family assumed. Inspects raw PT->CT mappings, shift distributions,
lag collisions, and adjacent shift deltas against 1,000 random baselines.
"""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)

CRIB_A = (21, "EASTNORTHEAST")  # 21..33 (13 chars)
CRIB_B = (63, "BERLINCLOCK")    # 63..73 (11 chars)
MOD = 26

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def analyze_shifts(pairs: list[tuple[int, str, str]], alph_name: str, mode: str) -> dict:
    idx = ALPH_IDX[alph_name]
    alph = ALPHABETS[alph_name]
    shifts = []
    for pos, pt, ct in pairs:
        p, c = idx[pt], idx[ct]
        sh = (c - p) % MOD if mode == "vigenere" else (c + p) % MOD
        shifts.append((pos, sh, alph[sh]))

    vals = [s for _, s, _ in shifts]
    unique_count = len(set(vals))
    top_shifts = Counter(vals).most_common(5)

    # Lag collisions across all pairs (i < j)
    lag_hits = defaultdict(int)
    lag_total = defaultdict(int)
    for i in range(len(shifts)):
        for j in range(i + 1, len(shifts)):
            d = shifts[j][0] - shifts[i][0]
            lag_total[d] += 1
            if shifts[i][1] == shifts[j][1]:
                lag_hits[d] += 1

    notable_lags = [
        {"lag": d, "matches": lag_hits[d], "pairs": lag_total[d]}
        for d in sorted(lag_total)
        if lag_hits[d] >= 2
    ]

    # Adjacent shift deltas within each contiguous crib
    deltas_a = [(shifts[i + 1][1] - shifts[i][1]) % MOD for i in range(12)]
    deltas_b = [(shifts[i + 1][1] - shifts[i][1]) % MOD for i in range(13, 23)]
    all_deltas = deltas_a + deltas_b

    return {
        "shift_letters": "".join(ch for _, _, ch in shifts),
        "shift_nums": vals,
        "unique_shifts": unique_count,
        "top_shifts": [{"val": v, "letter": alph[v], "count": c} for v, c in top_shifts],
        "notable_lags_ge2": notable_lags,
        "deltas_crib_a": deltas_a,
        "deltas_crib_b": deltas_b,
        "unique_deltas": len(set(all_deltas)),
    }


def main() -> None:
    pairs = (
        [(CRIB_A[0] + j, ch, K4_CT[CRIB_A[0] + j]) for j, ch in enumerate(CRIB_A[1])]
        + [(CRIB_B[0] + j, ch, K4_CT[CRIB_B[0] + j]) for j, ch in enumerate(CRIB_B[1])]
    )

    print("=== 24 CRIB ALIGNMENT (POS | PT -> CT | STD_VIG | KRY_VIG | STD_BEAU | KRY_BEAU) ===")
    std_m, kry_m = ALPH_IDX["STD"], ALPH_IDX["KRYPTOS"]
    std_a, kry_a = ALPHABETS["STD"], ALPHABETS["KRYPTOS"]

    self_enc = []
    pt_to_ct = defaultdict(list)
    ct_to_pt = defaultdict(list)

    for pos, pt, ct in pairs:
        sv = (std_m[ct] - std_m[pt]) % MOD
        kv = (kry_m[ct] - kry_m[pt]) % MOD
        sb = (std_m[ct] + std_m[pt]) % MOD
        kb = (kry_m[ct] + kry_m[pt]) % MOD
        flag = "  <-- SELF-ENCRYPT" if pt == ct else ""
        if pt == ct:
            self_enc.append({"pos": pos, "char": pt})
        pt_to_ct[pt].append((pos, ct))
        ct_to_pt[ct].append((pos, pt))
        print(
            f"{pos:2d} | {pt} -> {ct} | "
            f"{std_a[sv]}({sv:2d}) | {kry_a[kv]}({kv:2d}) | "
            f"{std_a[sb]}({sb:2d}) | {kry_a[kb]}({kb:2d}){flag}"
        )

    print("\n=== REPEATED PT LETTERS ===")
    for ch, lst in sorted(pt_to_ct.items()):
        if len(lst) > 1:
            print(f"  PT '{ch}' -> {lst}")

    print("\n=== REPEATED CT LETTERS ===")
    for ch, lst in sorted(ct_to_pt.items()):
        if len(lst) > 1:
            print(f"  CT '{ch}' <- {lst}")

    # Monte Carlo baseline for unique values out of 24 draws from 0..25
    rng = random.Random(1337)
    rand_uniques = [len(set(rng.randrange(MOD) for _ in range(24))) for _ in range(1000)]
    mean_u = round(sum(rand_uniques) / len(rand_uniques), 2)
    min_u, max_u = min(rand_uniques), max(rand_uniques)

    print(f"\n=== SHIFT DISTRIBUTIONS (Random 24-draw baseline: unique mean={mean_u}, range=[{min_u}, {max_u}]) ===")
    analyses = {}
    for alph_name in ("STD", "KRYPTOS"):
        for mode in ("vigenere", "beaufort"):
            key = f"{alph_name}_{mode}"
            res = analyze_shifts(pairs, alph_name, mode)
            analyses[key] = res
            print(f"\n[{key}]")
            print(f"  Shifts ({res['unique_shifts']}/24 unique): {res['shift_letters']}")
            print(f"  Top shifts: {[(x['letter'], x['count']) for x in res['top_shifts'][:4]]}")
            print(f"  Lags with >=2 exact matches: {res['notable_lags_ge2']}")
            print(f"  Adjacent deltas unique: {res['unique_deltas']}/22")

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "forensic_24cribs.json"
    out_path.write_text(
        json.dumps(
            {
                "self_encryptions": self_enc,
                "random_baseline_unique_24": {"mean": mean_u, "min": min_u, "max": max_u},
                "analyses": analyses,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
