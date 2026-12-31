#!/usr/bin/env python3
"""
Kryptos K4 - Exp12: Self-Referential Running-Key Cipher using K1-K3 Corpus
Tests K1+K2+K3 plaintext and ciphertext (forward and reversed) as a non-repeating
running key for K4 across all valid offsets.

Search space:
  - Key sources: K123_PT (765 chars), K123_CT (768 chars), both forward & reversed
  - All valid 97-char sliding window offsets
  - Alphabet pairs (A_pt, A_ct): STD, KRYPTOS (4 ordered pairs)
  - Modes: vigenere, beaufort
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

CRIB_A = (21, "EASTNORTHEAST")  # 13 chars
CRIB_B = (63, "BERLINCLOCK")    # 11 chars
MOD = 26

K123_PT = (
    "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
    "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLETHEYUSEDTHEEARTHSMAGNETICFIELD"
    "XTHEINFORMATIONWASGATHEREDANDTRANSMITTEDUNDERGRUUNDTOANUNKNOWNLOCATION"
    "XDOESLANGLEYKNOWABOUTTHISTHEYSHOULDITSBURIEDOUTTHERESOMEWHEREXWHOKNOWS"
    "THEEXACTLOCATIONONLYWWTHISWASHISLASTMESSAGEXTHIRTYEIGHTDEGREESFIFTYSEVEN"
    "MINUTESSIXPOINTFIVESECONDSNORTHSEVENTYSEVENDEGREESEIGHTMINUTESFORTYFOUR"
    "SECONDSWESTIDBYROWS"
    "SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWERPART"
    "OFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPERLEFTHAND"
    "CORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEEREDINTHEHOTAIR"
    "ESCAPINGFROMTHECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLYDETAILSOFTHEROOM"
    "WITHINEMERGEDFROMTHEMISTXCANYOUSEEANYTHINGQ"
)

K123_CT = (
    "EMUFPHZLRFAXYUSDJKZLDKRNSHGNFIVJYQTQUXQBQVYUVLLTREVJYQTMKYRDMFD"
    "VFPJUDEEHZWETZYVGWHKKQETGFQJNCEGGWHKKDQMCPFQZDQMMIAGPFXHQRLGTIMVMZJANQLVKQ"
    "EDAGDVFRPJUNGEUNAQZGZLECGYUXUEENJTBJLBQCRTBJDFHRRYIZETKZEMVDUFKSJHKFWHKUWQ"
    "LSZFTIHHDDDUVHDWKBFUFPWNTDFIYCUQZEREEVLDKFEZMOQQJLTTUGSYQPFEUNLAVIDXFLGGTE"
    "ZFKZBSFDQVGOGIPUFXHHDRKFFHQNTGPUAECNUVPDJMQCLQUMUNEDFQELZZVRRGKFFVOEEXBDMV"
    "PNFQXEZLGREDNQFMPNZGLFLPMRJQYALMGNUVPDXVKP"
    "ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIACHTNREYULDSLLSLLNOHSNOSMRWXMNETPRNGATIHNRAR"
    "PESLNNELEBLPIIACAEWMTWNDITEENRAHCTENEUDRETNHAEOETFOLSEDTIWENHAEIOYTEYQHEENCT"
    "AYCREIFTBRSPAMHHEWENATAMATEGYEERLBTEEFOASFIOTUETUAEOTOARMAEERTNRTIBSEDDNIAAHT"
    "TMSTEWPIEROAGRIEWFEBAECTDDHILCEIHSITEGOEAOSDDRYDLORITRKLMLEHAGTDHARDPNEOHMGFM"
    "FEUHEECDMRIPFEIMEHNLSSTTRTVDOHW"
)

ALPHABETS = {
    "STD": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
}
ALPH_IDX = {name: {ch: i for i, ch in enumerate(a)} for name, a in ALPHABETS.items()}


def encrypt_rk(pt: str, key: str, a_pt: str, a_ct: str, mode: str) -> str:
    pt_m = ALPH_IDX[a_pt]
    ct_a = ALPHABETS[a_ct]
    out = []
    for p_ch, k_ch in zip(pt, key):
        p = pt_m[p_ch]
        k = pt_m[k_ch]
        c = (p + k) % MOD if mode == "vigenere" else (k - p) % MOD
        out.append(ct_a[c])
    return "".join(out)


def decrypt_rk(ct: str, key: str, a_pt: str, a_ct: str, mode: str) -> str:
    ct_m = ALPH_IDX[a_ct]
    pt_m = ALPH_IDX[a_pt]
    pt_a = ALPHABETS[a_pt]
    out = []
    for c_ch, k_ch in zip(ct, key):
        c = ct_m[c_ch]
        k = pt_m[k_ch]
        p = (c - k) % MOD if mode == "vigenere" else (k - c) % MOD
        out.append(pt_a[p])
    return "".join(out)


def run_code_sanity_tests() -> bool:
    sample_pt = K123_PT[:97]
    sample_key = K123_PT[100:197]
    for mode in ("vigenere", "beaufort"):
        ct = encrypt_rk(sample_pt, sample_key, "KRYPTOS", "STD", mode)
        assert decrypt_rk(ct, sample_key, "KRYPTOS", "STD", mode) == sample_pt
    return True


def scan_ciphertext(ct: str, sources: dict[str, str]) -> tuple[list[dict], dict, int]:
    crib_positions = (
        [(CRIB_A[0] + j, ch) for j, ch in enumerate(CRIB_A[1])]
        + [(CRIB_B[0] + j, ch) for j, ch in enumerate(CRIB_B[1])]
    )
    tested = 0
    exact_hits = []
    best_match = -1
    best_cfg = {}

    for src_name, src_text in sources.items():
        max_off = len(src_text) - len(ct) + 1
        for a_pt in ALPHABETS:
            pt_m = ALPH_IDX[a_pt]
            src_nums = [pt_m[ch] for ch in src_text]
            crib_p_nums = [(pos, pt_m[ch]) for pos, ch in crib_positions]

            for a_ct in ALPHABETS:
                ct_m = ALPH_IDX[a_ct]
                crib_pc = [(pos, p_num, ct_m[ct[pos]]) for pos, p_num in crib_p_nums]

                for mode in ("vigenere", "beaufort"):
                    if mode == "vigenere":
                        req_k = [(pos, (c_num - p_num) % MOD) for pos, p_num, c_num in crib_pc]
                    else:
                        req_k = [(pos, (c_num + p_num) % MOD) for pos, p_num, c_num in crib_pc]

                    for off in range(max_off):
                        tested += 1
                        matches = 0
                        for pos, rk in req_k:
                            if src_nums[off + pos] == rk:
                                matches += 1
                        if matches > best_match:
                            best_match = matches
                            best_cfg = {
                                "source": src_name,
                                "offset": off,
                                "a_pt": a_pt,
                                "a_ct": a_ct,
                                "mode": mode,
                                "matches": matches,
                            }
                        if matches == 24:
                            exact_hits.append(dict(best_cfg))

    return exact_hits, best_cfg, tested


def main() -> None:
    assert run_code_sanity_tests(), "Code sanity tests failed!"

    sources = {
        "K123_PT_fwd": K123_PT,
        "K123_PT_rev": K123_PT[::-1],
        "K123_CT_fwd": K123_CT,
        "K123_CT_rev": K123_CT[::-1],
    }

    exact_hits, best_cfg, tested = scan_ciphertext(K4_CT, sources)

    rng = random.Random(1337)
    chars = list(K4_CT)
    neg_best = []
    neg_exact = 0
    for _ in range(20):
        rng.shuffle(chars)
        eh, bc, _ = scan_ciphertext("".join(chars), sources)
        neg_exact += len(eh)
        neg_best.append(bc["matches"])

    results = {
        "code_sanity_round_trip_passed": True,
        "tested_configs": tested,
        "negative_control_20_shuffled": {
            "exact_hits": neg_exact,
            "max_partial_match": max(neg_best),
            "mean_best_partial_match": round(sum(neg_best) / len(neg_best), 3),
        },
        "best_observed": best_cfg,
        "exact_hits": exact_hits,
    }

    out_dir = Path("runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "exp12_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Code sanity (round-trip) tests: PASSED")
    print(f"Tested configs: {tested}")
    print(f"Negative control (20 shuffled): exact={neg_exact}, max_partial={max(neg_best)}/24")
    print(f"Best observed on K4: {best_cfg}")
    print(f"Exact K4 Hits (24/24): {len(exact_hits)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
