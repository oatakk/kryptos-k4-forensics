#!/usr/bin/env python3
"""
Kryptos K4 - Exp22: Berlin Clock (Mengenlehreuhr / Base-5) Keying & Masking
Tests Hypothesis C from the intelligence leads:
  1) Clock-State Running Mask:
     Starting at any minute t0 in 0..1439 (00:00..23:59), stepping by dt in {1, 5, 15, 60}
     per character. Derives mask m(i) from Berlin Clock lamps:
       - lamp_sum: h5 + h1 + m5 + m1
       - hm_sum:   (H + M) % 26
     Tests pure mask + Caesar (0..25) and mask + short periodic key (L=2..8).
  2) Clock-Row Block-Progressive Shift:
     Key shifts by a constant step (1..25) every B chars, where B in {4, 5, 11, 24}
     (the exact row lamp counts and total lamp count of the Berlin Clock),
     combined with periodic base key (L=2..12).

Validation:
  - Clock-state & block-shift sanity test
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
  - 20 shuffled K4 negative controls through exact same scanner
"""

import json
import random
from pathlib import Path

K4_CT = (
    "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPK"
    "WGDKZXTJCDIGKUHUAUEKCAR"
)
N = len(K4_CT)
CRIB_A = (21, "EASTNORTHEAST")
CRIB_B = (63, "BERLINCLOCK")
MOD = 26

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def precompute_clock_tables() -> tuple[list[int], list[int]]:
    lamp_sum = [0] * 1440
    hm_sum = [0] * 1440
    for t in range(1440):
        h, m = divmod(t, 60)
        lamp_sum[t] = (h // 5) + (h % 5) + (m // 5) + (m % 5)
        hm_sum[t] = (h + m) % MOD
    return lamp_sum, hm_sum


def check_periodic_holdout(
    a_pairs: list[tuple[int, int]],
    b_pairs: list[tuple[int, int]],
    L: int,
) -> tuple[bool, int, dict]:
    key_map = {}
    for pos, sh in a_pairs:
        slot = pos % L
        prev = key_map.get(slot)
        if prev is None:
            key_map[slot] = sh
        elif prev != sh:
            return False, 0, {}
    checked = 0
    for pos, sh in b_pairs:
        slot = pos % L
        prev = key_map.get(slot)
        if prev is not None:
            if prev != sh:
                return False, 0, {}
            checked += 1
    return (checked > 0), checked, key_map


def run_code_sanity_tests(lamp_sum: list[int], hm_sum: list[int]) -> bool:
    # 23:59 -> h5=4, h1=3, m5=11, m1=4 => 22 lamps
    assert lamp_sum[23 * 60 + 59] == 22
    assert lamp_sum[0] == 0
    assert hm_sum[13 * 60 + 13] == 0  # (13+13)%26 == 0
    return True


def scan_ciphertext(ct: str, lamp_sum: list[int], hm_sum: list[int]) -> tuple[list[dict], int]:
    a_pos = [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
    b_pos = [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]

    hits = []
    tested = 0

    for alph_name, alph in ALPHABETS.items():
        idx = ALPH_IDX[alph_name]
        for mode in ("vigenere", "beaufort"):
            if mode == "vigenere":
                a_raw = [(p, (idx[ct[p]] - idx[ch]) % MOD) for p, ch in a_pos]
                b_raw = [(p, (idx[ct[p]] - idx[ch]) % MOD) for p, ch in b_pos]
            else:
                a_raw = [(p, (idx[ct[p]] + idx[ch]) % MOD) for p, ch in a_pos]
                b_raw = [(p, (idx[ct[p]] + idx[ch]) % MOD) for p, ch in b_pos]

            # --- Model 1: Clock-State Running Mask + Periodic Key (L=1..8) ---
            for mask_name, table in (("lamp_sum", lamp_sum), ("hm_sum", hm_sum)):
                for dt in (1, 5, 15, 60):
                    for t0 in range(1440):
                        # Fast check on L=1 (pure clock mask + Caesar) and L=2..8
                        a_adj = [(p, (sh - table[(t0 + p * dt) % 1440]) % MOD) for p, sh in a_raw]
                        # Quick filter: check if L=1..8 can possibly hold on CRIB_A
                        for L in range(1, 9):
                            tested += 1
                            key_map = {}
                            ok = True
                            for pos, sh in a_adj:
                                slot = pos % L
                                prev = key_map.get(slot)
                                if prev is None:
                                    key_map[slot] = sh
                                elif prev != sh:
                                    ok = False
                                    break
                            if not ok:
                                continue
                            b_adj = [(p, (sh - table[(t0 + p * dt) % 1440]) % MOD) for p, sh in b_raw]
                            checked = 0
                            for pos, sh in b_adj:
                                slot = pos % L
                                prev = key_map.get(slot)
                                if prev is not None:
                                    if prev != sh:
                                        ok = False
                                        break
                                    checked += 1
                            if ok and checked > 0:
                                hits.append({
                                    "model": "berlin_clock_mask",
                                    "mask": mask_name,
                                    "dt": dt,
                                    "t0_hhmm": f"{t0 // 60:02d}:{t0 % 60:02d}",
                                    "alphabet": alph_name,
                                    "mode": mode,
                                    "key_len": L,
                                    "holdout_checked": checked,
                                    "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
                                })

            # --- Model 2: Clock-Row Block-Progressive Shift (B in 4, 5, 11, 24) ---
            for B in (4, 5, 11, 24):
                for step in range(1, MOD):
                    a_adj = [(p, (sh - (p // B) * step) % MOD) for p, sh in a_raw]
                    b_adj = [(p, (sh - (p // B) * step) % MOD) for p, sh in b_raw]
                    for L in range(2, 13):
                        tested += 1
                        ok, checked, km = check_periodic_holdout(a_adj, b_adj, L)
                        if ok:
                            hits.append({
                                "model": "berlin_clock_block_step",
                                "block_size": B,
                                "step": step,
                                "alphabet": alph_name,
                                "mode": mode,
                                "key_len": L,
                                "holdout_checked": checked,
                                "partial_key": {str(k): alph[v] for k, v in sorted(km.items())},
                            })

    return hits, tested


def main() -> None:
    lamp_sum, hm_sum = precompute_clock_tables()
    assert run_code_sanity_tests(lamp_sum, hm_sum), "Code sanity tests failed!"

    hits, tested = scan_ciphertext(K4_CT, lamp_sum, hm_sum)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars), lamp_sum, hm_sum)
        neg_hits += len(nh)

    results = {
        "code_sanity_passed": True,
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp22_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    if hits:
        print("Sample hit:", hits[0])
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
