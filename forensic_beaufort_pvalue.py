#!/usr/bin/env python3
"""
Monte Carlo p-value test for the observed STD_beaufort clustering on K4's 24 cribs.
Computes both:
  1) Single-table empirical p-values (100,000 uniform 24-draw trials)
  2) Multiple-testing corrected p-values across all 4 tables simultaneously
     (25,000 shuffled-K4 trials, taking the most extreme of STD/KRYPTOS x Vig/Beau)
"""

import json
import random
from collections import Counter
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


def metrics_from_shifts(vals: list[int]) -> dict:
    # vals[0:13] = CRIB_A (pos 21..33), vals[13:24] = CRIB_B (pos 63..73)
    counts = Counter(vals)
    unique_cnt = len(counts)
    top_counts = sorted(counts.values(), reverse=True)
    max_freq = top_counts[0]
    top2_sum = top_counts[0] + (top_counts[1] if len(top_counts) > 1 else 0)

    # Max consecutive run within contiguous blocks
    max_run = 1
    for block in (vals[:13], vals[13:]):
        cur = 1
        for i in range(1, len(block)):
            if block[i] == block[i - 1]:
                cur += 1
                if cur > max_run:
                    max_run = cur
            else:
                cur = 1

    # Lag-1 and Lag-2 matches within contiguous blocks
    lag1 = sum(1 for i in range(12) if vals[i] == vals[i + 1]) + sum(
        1 for i in range(13, 23) if vals[i] == vals[i + 1]
    )
    lag2 = sum(1 for i in range(11) if vals[i] == vals[i + 2]) + sum(
        1 for i in range(13, 22) if vals[i] == vals[i + 2]
    )

    return {
        "unique": unique_cnt,
        "max_freq": max_freq,
        "top2_sum": top2_sum,
        "max_run": max_run,
        "lag1": lag1,
        "lag2": lag2,
    }


def compute_4tables_metrics(ct: str) -> list[dict]:
    pos_pt = (
        [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
        + [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]
    )
    out = []
    for a_name in ("STD", "KRYPTOS"):
        idx = ALPH_IDX[a_name]
        pc = [(idx[pt], idx[ct[pos]]) for pos, pt in pos_pt]
        vig = [(c - p) % MOD for p, c in pc]
        beau = [(c + p) % MOD for p, c in pc]
        out.append(metrics_from_shifts(vig))
        out.append(metrics_from_shifts(beau))
    return out


def main() -> None:
    obs_all = compute_4tables_metrics(K4_CT)
    obs = obs_all[1]  # index 1 = STD_beaufort
    print("Observed STD_beaufort metrics:", obs)

    # 1) Single-table Monte Carlo (100,000 trials)
    rng = random.Random(1337)
    n_single = 100_000
    c_single = {k: 0 for k in obs}
    c_single["joint_u12_run3_top2_9"] = 0

    for _ in range(n_single):
        vals = [rng.randrange(MOD) for _ in range(24)]
        m = metrics_from_shifts(vals)
        if m["unique"] <= obs["unique"]:
            c_single["unique"] += 1
        if m["max_freq"] >= obs["max_freq"]:
            c_single["max_freq"] += 1
        if m["top2_sum"] >= obs["top2_sum"]:
            c_single["top2_sum"] += 1
        if m["max_run"] >= obs["max_run"]:
            c_single["max_run"] += 1
        if m["lag1"] >= obs["lag1"]:
            c_single["lag1"] += 1
        if m["lag2"] >= obs["lag2"]:
            c_single["lag2"] += 1
        if m["unique"] <= obs["unique"] and m["max_run"] >= obs["max_run"] and m["top2_sum"] >= obs["top2_sum"]:
            c_single["joint_u12_run3_top2_9"] += 1

    # 2) Multiple-testing corrected Monte Carlo (25,000 shuffled K4 trials, best of 4 tables)
    n_multi = 25_000
    chars = list(K4_CT)
    c_multi = {k: 0 for k in obs}
    c_multi["joint_u12_run3_top2_9"] = 0

    for _ in range(n_multi):
        rng.shuffle(chars)
        ms = compute_4tables_metrics("".join(chars))
        if any(m["unique"] <= obs["unique"] for m in ms):
            c_multi["unique"] += 1
        if any(m["max_freq"] >= obs["max_freq"] for m in ms):
            c_multi["max_freq"] += 1
        if any(m["top2_sum"] >= obs["top2_sum"] for m in ms):
            c_multi["top2_sum"] += 1
        if any(m["max_run"] >= obs["max_run"] for m in ms):
            c_multi["max_run"] += 1
        if any(m["lag1"] >= obs["lag1"] for m in ms):
            c_multi["lag1"] += 1
        if any(m["lag2"] >= obs["lag2"] for m in ms):
            c_multi["lag2"] += 1
        if any(
            m["unique"] <= obs["unique"] and m["max_run"] >= obs["max_run"] and m["top2_sum"] >= obs["top2_sum"]
            for m in ms
        ):
            c_multi["joint_u12_run3_top2_9"] += 1

    p_single = {k: round(v / n_single, 5) for k, v in c_single.items()}
    p_multi = {k: round(v / n_multi, 5) for k, v in c_multi.items()}

    print("\n=== EMPIRICAL P-VALUES ===")
    print(f"{'Metric':<24} | {'Single-table (100k)':<20} | {'4-table corrected (25k)'}")
    print("-" * 72)
    for k in c_single:
        print(f"{k:<24} | {p_single[k]:<20.5f} | {p_multi[k]:.5f}")

    out_path = Path("runs/forensic_beaufort_pvalue.json")
    out_path.write_text(
        json.dumps({"observed": obs, "p_single_100k": p_single, "p_4table_25k": p_multi}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
