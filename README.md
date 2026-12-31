# Kryptos K4 — Systematic Cryptanalysis & Elimination Archive

Last updated: 2026-12-31

A reproducible, negative-control-validated elimination archive for **Kryptos K4** (97 characters), built around strict `EASTNORTHEAST` (21–33) → `BERLINCLOCK` (63–73) holdout testing, round-trip bijection sanity checks, and shuffled-ciphertext negative controls.

## Ciphertext & Known Cribs

```text
OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR
```

- **Length:** 97 characters (prime)
- **Crib A (21–33):** `EASTNORTHEAST`
- **Crib B (63–73):** `BERLINCLOCK`
- **Total Experiments Logged:** 22
- **Verified Hits:** `0` (zero false positives across all shuffled negative controls)

## Experiment Ledger

| ID | Status | Script | Summary |
|---|---|---|---|
| **exp01** | `eliminated` | `exp01_w_mask_7_21.py` | W-neighbour and periodic masks either delete known crib positions or produce no consistent short-period Vigenere/Beaufort holdout candidate. |
| **exp02** | `eliminated` | `exp02_w_segment_boundary.py` | Key-pointer reset, progressive segment shift, and segment-internal transposition plus global substitution produced no crib-consistent candidates. |
| **exp03** | `eliminated` | `exp03_fractionated_trifid.py` | Constrained 3x3x3 Trifid with five historical keyword cubes, two pad placements, eleven periods, bounded transpositions, and both layer orders produced no candidate above the shuffled-control ceiling. |
| **exp04** | `eliminated` | `exp04_null_rect_trans_sub.py` | Boundary/null trimming (97, 96, and 92 character forms) combined with bounded columnar, reverse, and snake transpositions and two substitution-layer orders produced no crib-consistent holdout candidate. |
| **exp05** | `eliminated` | `exp05_autokey_trans.py` | Plaintext-autokey and ciphertext-autokey with primer lengths 1–12, bounded transpositions, null trims, both alphabets and Vigenere/Beaufort modes produced no crib-consistent candidate. |
| **exp06** | `eliminated` | `exp06_k3_double_rotation_sub.py` | K3-inspired double 90-degree rotation compositions over exact 96/92-character rectangles, combined with bounded periodic substitution, produced no crib-consistent candidate. |
| **exp07** | `eliminated` | `exp07_progressive_key_trans.py` | Linear and block-progressive key shifts with step 1–25, bounded transpositions, null trims, both alphabets, and Vigenere/Beaufort produced no crib-consistent holdout candidate. |
| **exp08** | `eliminated` | `exp08_keyed_columnar_sub.py` | Keyed columnar transposition with exhaustive width-5 and width-6 permutations plus seven historical keyword orders at widths 7–11, combined with bounded periodic substitution, produced no crib-consistent candidate. |
| **exp09** | `eliminated` | `exp09_two_alphabet_nonlinear.py` | Two-alphabet nonlinear masking produced no K4 crib hits: neither the bounded quadratic index mask nor CT-feedback state switching survived the exact scan. |
| **exp10** | `eliminated` | `exp10_digraphic_feistel_mod26.py` | Fixed-parameter 2-step mod-26 digraphic Feistel/shear mixing over STD/KRYPTOS alphabet pairs (even and odd pair alignments) produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp11** | `eliminated` | `exp11_physical_grid_31col.py` | Actual 31-column physical sculpture grid (right_aligned and left_aligned) with 36 bounded column, diagonal, and progressive row-shift routes plus L=1..12 STD/KRYPTOS Vigenere/Beaufort produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp12** | `eliminated` | `exp12_self_running_key.py` | Self-referential running-key using K1-K3 plaintext and ciphertext (forward/reversed) across STD/KRYPTOS pairs produced 0 exact hits; best partial match (6/24) was below the 20-shuffled negative control ceiling (8/24). |
| **exp13** | `eliminated` | `exp13_gromark_stream.py` | 5-digit Gromark (lagged-Fibonacci mod-10) stream cipher across all 100,000 primers, 26 base offsets, and 6 historical alphabet pairs produced 0 hits on K4; max cribs in a mod-10 arc (16/24) was below the 20-shuffled control ceiling (19/24). |
| **exp14** | `eliminated` | `exp14_chaocipher_dynamic.py` | Standard Byrne Chaocipher across 4 historical base alphabets (16 ordered pairs) and all 26x26 starting rotations produced 0 exact hits on K4; best partial match (4/24) was below the 10-shuffled control ceiling (6/24). |
| **exp15** | `eliminated` | `exp15_two_rotor_stepping.py` | Reflectorless 2-rotor mechanical stepping machine across 4 historical rotor wirings (16 ordered pairs), all 26x26 initial positions, and all 26 notch positions produced 0 hits on K4 and 0 hits across 10 shuffled controls. |
| **exp16** | `eliminated` | `exp16_interrupted_key_all_triggers.py` | Causal CT-triggered interrupted-key polyalphabetic cipher (ct_reset, ct_skip, ct_hold) across all 26 trigger letters, 4 historical alphabets, and L=2..12 produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp17** | `eliminated` | `exp17_mod26_linear_recurrence.py` | Mod-26 1-tap LCG and 2-tap linear recurrence keystream across 4 historical alphabets (16 ordered pairs) and all (a, b, c) parameters produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp18** | `forensic_note` | `exp18_beaufort_keystream_forensics.py` | Targeted forensics on the 24-char STD_beaufort keystream (JLJODEGKUKKKL \| OCGGBGOKTRU). Zero conflict-free periods for L<=52 (best ratio p=0.4329). Elevated internal IoC (0.0797, p=0.0042) and small circular step (4.545, p=0.0081) are driven by the KKK/G clustering and subject to post-hoc selection bias. |
| **exp19** | `eliminated` | `exp19_outer_route_transposition.py` | Outer geometric/route transpositions (rail fence 2..15 and 7 grid routes for widths 3..25, both directions, 324 unique permutations) paired with inner STD/KRYPTOS Vigenere/Beaufort (L=2..12) produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp20** | `eliminated` | `exp20_bifid_masking.py` | 25+1 passthrough Bifid (omit J/W/X/Q/Z, P=2..30) and inner 5x5 Bifid + outer Vigenere/Beaufort (Caesar 0..25 + 9 historical keywords) produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp21** | `eliminated` | `exp21_w_null_and_segmentation.py` | W-stripped 92-char (4x23 / 23x4) direct & geometric route transpositions + polyalphabetic (L=2..15) and W-delimited segment offset models produced 0 hits on K4 and 0 hits across 20 shuffled controls. |
| **exp22** | `eliminated` | `exp22_berlin_clock_keying.py` | Berlin Clock (Mengenlehreuhr) clock-state running masks (lamp_sum & hm_sum across all 1440 start minutes, dt in {1,5,15,60}, L=1..8) and block-progressive shifts (B in {4,5,11,24}, step 1..25, L=2..12) produced 0 hits on K4 and 0 hits across 20 shuffled controls. |

## Key Forensic Notes

- **STD Beaufort Crib Shift Clustering (`exp18`):** The 24-character `STD_beaufort` shift sequence (`JLJODEGKUKKKL | OCGGBGOKTRU`) shows elevated internal IoC (`0.0797`) and small circular steps (`4.545`), driven by `KKK` and `G` clustering. However, zero conflict-free periods exist for `L <= 52` (`p = 0.4329`), and multiple-testing corrections across all 4 alphabet/mode tables place individual metrics near chance.
- **Intelligence-Led Hypotheses (`exp19–exp22`):** Outer geometric route transpositions (324 permutations), 25+1 passthrough & two-layer Bifid masking, `W`-stripped 92-character (`4x23`) / segment-offset models, and Berlin Clock (`Mengenlehreuhr`) running-mask & block-progressive keying all yielded `0` hits.

## Repository Structure

- `exp*.py` / `forensic_*.py` — Standalone, reproducible Python 3 scripts (standard library only).
- `runs/` — Raw JSON output artifacts for each experiment.
- `sources_ledger.json` — Machine-readable index of all experiments and parameters.

## Reproducing Any Experiment

```bash
python3 exp22_berlin_clock_keying.py
```
