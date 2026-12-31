#!/usr/bin/env python3
"""
Kryptos K4 - Exp16: Interrupted-Key Polyalphabetic (All 26 CT Trigger Letters)
Genuinely distinct from exp02 (which only tested 'W') and exp01-15:
breaks global periodicity using causal, strictly invertible CT-triggered key-pointer rules:
  - ct_reset: if CT[i] == T -> ptr = 0,       else ptr += 1
  - ct_skip:  if CT[i] == T -> ptr += 2,      else ptr += 1
  - ct_hold:  if CT[i] == T -> ptr += 0,      else ptr += 1

Search space:
  - 26 trigger letters (A..Z) x 3 rules x 4 historical alphabets x 2 modes x L=2..12
  - Total configs: 6,864
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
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


def next_ptr(ptr: int, ct_ch: str, trigger: str, rule: str) -> int:
    if ct_ch == trigger:
        if rule == "ct_reset":
            return 0
        if rule == "ct_skip":
            return ptr + 2
        if rule == "ct_hold":
            return ptr
        raise ValueError(rule)
    return ptr + 1


def encrypt_interrupted(
    pt: str, key: list[int], alph: str, mode: str, trigger: str, rule: str
) -> str:
    idx_map = {ch: i for i, ch in enumerate(alph)}
    L = len(key)
    ptr = 0
    out = []
    for ch in pt:
        p = idx_map[ch]
        k = key[ptr % L]
        c = (p + k) % MOD if mode == "vigenere" else (k - p) % MOD
        c_ch = alph[c]
        out.append(c_ch)
        ptr = next_ptr(ptr, c_ch, trigger, rule)
    return "".join(out)


def decrypt_interrupted(
    ct: str, key: list[int], alph: str, mode: str, trigger: str, rule: str
) -> str:
    idx_map = {ch: i for i, ch in enumerate(alph)}
    L = len(key)
    ptr = 0
    out = []
    for ch in ct:
        c = idx_map[ch]
        k = key[ptr % L]
        p = (c - k) % MOD if mode == "vigenere" else (k - c) % MOD
        out.append(alph[p])
        ptr = next_ptr(ptr, ch, trigger, rule)
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    key = [10, 17, 24, 15, 19, 14, 18]
    alph = ALPHABETS["KRYPTOS"]
    for rule in ("ct_reset", "ct_skip", "ct_hold"):
        for mode in ("vigenere", "beaufort"):
            ct = encrypt_interrupted(sample_pt, key, alph, mode, "E", rule)
            assert decrypt_interrupted(ct, key, alph, mode, "E", rule) == sample_pt
    return True


def compute_ptrs(ct: str, trigger: str, rule: str) -> list[int]:
    ptrs = []
    ptr = 0
    for ch in ct:
        ptrs.append(ptr)
        ptr = next_ptr(ptr, ch, trigger, rule)
    return ptrs


def scan_ciphertext(ct: str) -> tuple[list[dict], int]:
    a_pos = [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
    b_pos = [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]

    hits = []
    tested = 0

    for trigger in STD:
        for rule in ("ct_reset", "ct_skip", "ct_hold"):
            ptrs = compute_ptrs(ct, trigger, rule)
            for alph_name, alph in ALPHABETS.items():
                idx_map = ALPH_IDX[alph_name]
                for mode in ("vigenere", "beaufort"):
                    if mode == "vigenere":
                        a_raw = [(ptrs[pos], (idx_map[ct[pos]] - idx_map[ch]) % MOD) for pos, ch in a_pos]
                        b_raw = [(ptrs[pos], (idx_map[ct[pos]] - idx_map[ch]) % MOD) for pos, ch in b_pos]
                    else:
                        a_raw = [(ptrs[pos], (idx_map[ct[pos]] + idx_map[ch]) % MOD) for pos, ch in a_pos]
                        b_raw = [(ptrs[pos], (idx_map[ct[pos]] + idx_map[ch]) % MOD) for pos, ch in b_pos]

                    for L in range(2, 13):
                        tested += 1
                        key_map = {}
                        ok = True
                        for ptr_val, rsh in a_raw:
                            slot = ptr_val % L
                            prev = key_map.get(slot)
                            if prev is None:
                                key_map[slot] = rsh
                            elif prev != rsh:
                                ok = False
                                break
                        if not ok:
                            continue

                        checked = 0
                        for ptr_val, rsh in b_raw:
                            slot = ptr_val % L
                            prev = key_map.get(slot)
                            if prev is not None:
                                if prev != rsh:
                                    ok = False
                                    break
                                checked += 1

                        if ok and checked > 0:
                            hits.append({
                                "trigger": trigger,
                                "rule": rule,
                                "alphabet": alph_name,
                                "mode": mode,
                                "key_len": L,
                                "holdout_checked": checked,
                                "partial_key": {str(k): alph[v] for k, v in sorted(key_map.items())},
                            })

    return hits, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    hits, tested = scan_ciphertext(K4_CT)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        nh, _ = scan_ciphertext("".join(chars))
        neg_hits += len(nh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_20_shuffled_hits": neg_hits,
        "hits": hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp16_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): hits={neg_hits}")
    print(f"K4 Hits: {len(hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
