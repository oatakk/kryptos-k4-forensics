#!/usr/bin/env python3
"""
Kryptos K4 - Exp18: Targeted Forensics on the STD_beaufort Keystream
Focuses exclusively on the 24-char STD_beaufort shift sequence:
  Pos 21..33 (EASTNORTHEAST): JLJODEGKUKKKL
  Pos 63..73 (BERLINCLOCK):   OCGGBGOKTRU

Tests 4 concrete structural hypotheses against 10,000 uniform random baselines:
  1) Exact & near-miss periodicity for L = 1..52 (min conflicts per period)
  2) Internal Index of Coincidence (IoC) of the 24-char keystream
  3) Local smoothness / small-step transitions (mean circular step |d_i| mod 26)
  4) Minimum circular arc covering all 24 shifts (and covering 20/24 shifts)
"""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)
CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")
STD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
STD_IDX = {ch: i for i, ch in enumerate(STD)}
MOD = 26


def get_beaufort_shifts(ct: str) -> list[tuple[int, int]]:
    out = []
    for start, text in (CRIB_A, CRIB_B):
        for j, ch in enumerate(text):
            pos = start + j
            val = (STD_IDX[ct[pos]] + STD_IDX[ch]) % MOD
            out.append((pos, val))
    return out


def compute_ioc(vals: list[int]) -> float:
    n = len(vals)
    c = Counter(vals)
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1))


def min_period_conflicts(pos_vals: list[tuple[int, int]], max_l: int = 52) -> list[dict]:
    """For each period L, counts minimum mismatches needed to make slots consistent."""
    results = []
    for L in range(1, max_l + 1):
        slots = defaultdict(list)
        for pos, v in pos_vals:
            slots[pos % L].append(v)
        conflicts = 0
        constrained_pairs = 0
        for grp in slots.values():
            if len(grp) > 1:
                constrained_pairs += len(grp) - 1
                top = Counter(grp).most_common(1)[0][1]
                conflicts += len(grp) - top
        if constrained_pairs > 0:
            results.append({
                "L": L,
                "conflicts": conflicts,
                "constrained": constrained_pairs,
                "match_ratio": round((constrained_pairs - conflicts) / constrained_pairs, 4),
            })
    results.sort(key=lambda x: (x["conflicts"], -x["constrained"]))
    return results


def mean_circular_step(vals: list[int]) -> float:
    steps = []
    for block in (vals[:13], vals[13:]):
        for i in range(len(block) - 1):
            d = (block[i + 1] - block[i]) % MOD
            steps.append(min(d, MOD - d))
    return sum(steps) / len(steps)


def min_circular_arc(vals: list[int]) -> int:
    s = sorted(set(vals))
    if len(s) <= 1:
        return 0
    max_gap = max((s[(i + 1) % len(s)] - s[i]) % MOD for i in range(len(s)))
    return MOD - max_gap


def main() -> None:
    pos_vals = get_beaufort_shifts(K4_CT)
    vals = [v for _, v in pos_vals]
    letters = "".join(STD[v] for v in vals)

    obs_ioc = compute_ioc(vals)
    obs_step = mean_circular_step(vals)
    obs_arc = min_circular_arc(vals)
    periods = min_period_conflicts(pos_vals, 52)
    best_zero_conflict = [p for p in periods if p["conflicts"] == 0]
    best_ratio = max(p["match_ratio"] for p in periods)

    # 10,000 Monte Carlo random baselines
    rng = random.Random(1337)
    n_trials = 10_000
    c_ioc = c_step = c_arc = c_ratio = 0
    positions = [p for p, _ in pos_vals]

    for _ in range(n_trials):
        rvals = [rng.randrange(MOD) for _ in range(24)]
        if compute_ioc(rvals) >= obs_ioc:
            c_ioc += 1
        if mean_circular_step(rvals) <= obs_step:
            c_step += 1
        if min_circular_arc(rvals) <= obs_arc:
            c_arc += 1
        r_periods = min_period_conflicts(list(zip(positions, rvals)), 52)
        if max(p["match_ratio"] for p in r_periods) >= best_ratio:
            c_ratio += 1

    print(f"STD_beaufort keystream (24): {letters[:13]} | {letters[13:]}")
    print(f"Internal IoC:        {obs_ioc:.4f} (p = {c_ioc / n_trials:.5f})")
    print(f"Mean circular step:  {obs_step:.3f}  (p = {c_step / n_trials:.5f}) [random ~6.50]")
    print(f"Min circular arc:    {obs_arc}/26   (p = {c_arc / n_trials:.5f})")
    print(f"Best period ratio:   {best_ratio:.4f} (p = {c_ratio / n_trials:.5f})")
    print(f"Zero-conflict periods (L<=52): {best_zero_conflict[:5]}")
    print("\nTop 8 best-fitting periods (L=1..52):")
    for p in periods[:8]:
        print(f"  L={p['L']:2d} | conflicts={p['conflicts']:2d} / constrained={p['constrained']:2d} | ratio={p['match_ratio']:.4f}")

    out_path = Path("runs/exp18_beaufort_forensics.json")
    out_path.write_text(
        json.dumps(
            {
                "keystream_a": letters[:13],
                "keystream_b": letters[13:],
                "ioc": {"value": round(obs_ioc, 5), "p_10k": c_ioc / n_trials},
                "mean_circular_step": {"value": round(obs_step, 4), "p_10k": c_step / n_trials},
                "min_circular_arc": {"value": obs_arc, "p_10k": c_arc / n_trials},
                "best_period_ratio": {"value": best_ratio, "p_10k": c_ratio / n_trials},
                "top_periods": periods[:10],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
