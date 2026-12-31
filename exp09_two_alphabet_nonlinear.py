#!/usr/bin/env python3
"""
Kryptos K4 - Exp09: Two-Alphabet Transformation + Bounded Nonlinear Masking
Genuinely distinct from exp01-08: separates PT/CT alphabets (A_pt, A_ct) and
replaces pure periodic/linear shifts with two bounded nonlinear mechanisms:
  A) nl_quad:      shift(i) = (a*i^2 + b*i + c) mod 26, a=1..25, b=0..25, c=0..25
  B) nl_ct_switch: shift(i) = (key[i % L] + pred(CT[i-1]) * delta) mod 26,
                   pred in {parity, half, vowel}, L=1..6, delta=1..25

Alphabets (6 historical -> 36 ordered pairs):
  STD, KRYPTOS, PALIMPSEST, ABSCISSA, SANBORN, SCHEIDT
Modes: vigenere, beaufort
Validation:
  - Code sanity check (round-trip bijection test; NOT cryptographic proof)
  - Strict EASTNORTHEAST -> BERLINCLOCK holdout
  - Shuffled K4 negative control (20 trials through the exact same scanner)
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
VOWELS = set("AEIOU")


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
    "SANBORN": build_alphabet("SANBORN"),
    "SCHEIDT": build_alphabet("SCHEIDT"),
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def ct_predicate(ct_ch: str, ct_idx_map: dict[str, int], pred_name: str) -> int:
    if pred_name == "parity":
        return ct_idx_map[ct_ch] % 2
    if pred_name == "half":
        return 1 if ct_idx_map[ct_ch] >= 13 else 0
    if pred_name == "vowel":
        return 1 if ct_ch in VOWELS else 0
    raise ValueError(pred_name)


def encrypt_quad(pt: str, a_pt: str, a_ct: str, mode: str, a: int, b: int, c: int) -> str:
    out = []
    for i, ch in enumerate(pt):
        p = a_pt.index(ch)
        sh = (a * i * i + b * i + c) % MOD
        c_idx = (p + sh) % MOD if mode == "vigenere" else (sh - p) % MOD
        out.append(a_ct[c_idx])
    return "".join(out)


def decrypt_quad(ct: str, a_pt: str, a_ct: str, mode: str, a: int, b: int, c: int) -> str:
    out = []
    for i, ch in enumerate(ct):
        c_idx = a_ct.index(ch)
        sh = (a * i * i + b * i + c) % MOD
        p = (c_idx - sh) % MOD if mode == "vigenere" else (sh - c_idx) % MOD
        out.append(a_pt[p])
    return "".join(out)


def encrypt_ct_switch(
    pt: str, a_pt: str, a_ct: str, mode: str, key: list[int], pred_name: str, delta: int
) -> str:
    ct_idx_map = {ch: i for i, ch in enumerate(a_ct)}
    out = []
    L = len(key)
    for i, ch in enumerate(pt):
        p = a_pt.index(ch)
        st = 0 if i == 0 else ct_predicate(out[i - 1], ct_idx_map, pred_name)
        sh = (key[i % L] + st * delta) % MOD
        c_idx = (p + sh) % MOD if mode == "vigenere" else (sh - p) % MOD
        out.append(a_ct[c_idx])
    return "".join(out)


def decrypt_ct_switch(
    ct: str, a_pt: str, a_ct: str, mode: str, key: list[int], pred_name: str, delta: int
) -> str:
    ct_idx_map = {ch: i for i, ch in enumerate(a_ct)}
    out = []
    L = len(key)
    for i, ch in enumerate(ct):
        c_idx = a_ct.index(ch)
        st = 0 if i == 0 else ct_predicate(ct[i - 1], ct_idx_map, pred_name)
        sh = (key[i % L] + st * delta) % MOD
        p = (c_idx - sh) % MOD if mode == "vigenere" else (sh - c_idx) % MOD
        out.append(a_pt[p])
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = (
        "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
        "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIB"
    )[:97]
    a_pt = ALPHABETS["KRYPTOS"]
    a_ct = ALPHABETS["ABSCISSA"]

    for mode in ("vigenere", "beaufort"):
        ct_q = encrypt_quad(sample_pt, a_pt, a_ct, mode, 7, 13, 5)
        assert decrypt_quad(ct_q, a_pt, a_ct, mode, 7, 13, 5) == sample_pt

        for pred in ("parity", "half", "vowel"):
            ct_s = encrypt_ct_switch(sample_pt, a_pt, a_ct, mode, [3, 14, 15, 9], pred, 11)
            assert decrypt_ct_switch(ct_s, a_pt, a_ct, mode, [3, 14, 15, 9], pred, 11) == sample_pt
    return True


def scan_ciphertext(ct: str) -> tuple[list[dict], list[dict], int, int]:
    """Runs both nl_quad and nl_ct_switch on a 97-char ciphertext."""
    quad_hits = []
    switch_hits = []
    quad_effective_configs = 0
    switch_configs = 0

    a_start, a_txt = CRIB_A
    b_start, b_txt = CRIB_B
    a_pos = [a_start + j for j in range(len(a_txt))]
    b_pos = [b_start + j for j in range(len(b_txt))]
    a_pos_sq = [(p * p) % MOD for p in a_pos]
    b_pos_sq = [(p * p) % MOD for p in b_pos]

    for pt_name in ALPHABETS:
        pt_map = ALPH_IDX[pt_name]
        a_p_idx = [pt_map[ch] for ch in a_txt]
        b_p_idx = [pt_map[ch] for ch in b_txt]

        for ct_name in ALPHABETS:
            ct_map = ALPH_IDX[ct_name]
            a_c_idx = [ct_map[ct[p]] for p in a_pos]
            b_c_idx = [ct_map[ct[p]] for p in b_pos]

            # Precompute predicate states for nl_ct_switch
            pred_states_a = {
                pred: [ct_predicate(ct[p - 1], ct_map, pred) for p in a_pos]
                for pred in ("parity", "half", "vowel")
            }
            pred_states_b = {
                pred: [ct_predicate(ct[p - 1], ct_map, pred) for p in b_pos]
                for pred in ("parity", "half", "vowel")
            }

            for mode in ("vigenere", "beaufort"):
                if mode == "vigenere":
                    a_raw = [(c - p) % MOD for c, p in zip(a_c_idx, a_p_idx)]
                    b_raw = [(c - p) % MOD for c, p in zip(b_c_idx, b_p_idx)]
                else:
                    a_raw = [(c + p) % MOD for c, p in zip(a_c_idx, a_p_idx)]
                    b_raw = [(c + p) % MOD for c, p in zip(b_c_idx, b_p_idx)]

                # --- Sub-family A: nl_quad (analytical c from CRIB_A[0], exact equiv to c=0..25) ---
                p0, p0_sq, r0 = a_pos[0], a_pos_sq[0], a_raw[0]
                for a in range(1, MOD):
                    for b in range(MOD):
                        quad_effective_configs += MOD
                        c = (r0 - a * p0_sq - b * p0) % MOD
                        ok = True
                        for j in range(1, len(a_pos)):
                            if (a * a_pos_sq[j] + b * a_pos[j] + c) % MOD != a_raw[j]:
                                ok = False
                                break
                        if not ok:
                            continue
                        # Holdout on CRIB_B
                        for j in range(len(b_pos)):
                            if (a * b_pos_sq[j] + b * b_pos[j] + c) % MOD != b_raw[j]:
                                ok = False
                                break
                        if ok:
                            quad_hits.append({
                                "a_pt": pt_name,
                                "a_ct": ct_name,
                                "mode": mode,
                                "a": a,
                                "b": b,
                                "c": c,
                            })

                # --- Sub-family B: nl_ct_switch ---
                for pred in ("parity", "half", "vowel"):
                    st_a = pred_states_a[pred]
                    st_b = pred_states_b[pred]
                    for L in range(1, 7):
                        for delta in range(1, MOD):
                            switch_configs += 1
                            key_map = {}
                            ok = True
                            for j, pos in enumerate(a_pos):
                                slot = pos % L
                                bk = (a_raw[j] - st_a[j] * delta) % MOD
                                prev = key_map.get(slot)
                                if prev is None:
                                    key_map[slot] = bk
                                elif prev != bk:
                                    ok = False
                                    break
                            if not ok:
                                continue
                            checked = 0
                            for j, pos in enumerate(b_pos):
                                slot = pos % L
                                prev = key_map.get(slot)
                                if prev is not None:
                                    bk = (b_raw[j] - st_b[j] * delta) % MOD
                                    if prev != bk:
                                        ok = False
                                        break
                                    checked += 1
                            if ok and checked > 0:
                                switch_hits.append({
                                    "a_pt": pt_name,
                                    "a_ct": ct_name,
                                    "mode": mode,
                                    "pred": pred,
                                    "key_len": L,
                                    "delta": delta,
                                    "holdout_checked": checked,
                                    "partial_key": {str(k): v for k, v in sorted(key_map.items())},
                                })

    return quad_hits, switch_hits, quad_effective_configs, switch_configs


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    quad_hits, switch_hits, quad_cfgs, switch_cfgs = scan_ciphertext(K4_CT)

    # Shuffled negative control (20 trials)
    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_quad_hits = 0
    neg_switch_hits = 0
    for _ in range(20):
        rng.shuffle(chars)
        qh, sh, _, _ = scan_ciphertext("".join(chars))
        neg_quad_hits += len(qh)
        neg_switch_hits += len(sh)

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": {
            "nl_quad_effective": quad_cfgs,
            "nl_ct_switch": switch_cfgs,
            "total": quad_cfgs + switch_cfgs,
        },
        "negative_control_20_shuffled": {
            "nl_quad_hits": neg_quad_hits,
            "nl_ct_switch_hits": neg_switch_hits,
        },
        "nl_quad_hits": quad_hits,
        "nl_ct_switch_hits": switch_hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp09_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: nl_quad={quad_cfgs}, nl_ct_switch={switch_cfgs}, total={quad_cfgs + switch_cfgs}")
    print(f"Negative control (20 shuffled): nl_quad_hits={neg_quad_hits}, nl_ct_switch_hits={neg_switch_hits}")
    print(f"K4 Hits: nl_quad={len(quad_hits)}, nl_ct_switch={len(switch_hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()

