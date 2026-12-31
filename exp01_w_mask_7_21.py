#!/usr/bin/env python3
"""Bounded crib experiment: W-neighbour and periodic masks.

This is a falsification experiment, not a solver.  It only tests direct
position-preserving Vigenere/Beaufort-style shifts after deleting a declared
mask.  Results are written as JSON for independent review.
"""
from __future__ import annotations
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "barney-k4" / "data"
OUT = ROOT / "runs" / "exp01_results.json"
ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
K4 = "".join(Path(DATA / "split.txt").read_text().splitlines()[3].split()).upper()
assert len(K4) == 97, len(K4)
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]  # zero-based starts

def val(c): return ABC.index(c)
def decrypt(c, key, mode):
    # key is a list of shifts; Vigenere and Beaufort variants.
    if mode == "vig": return ABC[(val(c) - key) % 26]
    return ABC[(key - val(c)) % 26]

def mask_indices(kind, period=None):
    if kind == "w":
        return {i for i, c in enumerate(K4) if c == "W"}
    if kind == "w-neighbors":
        s = {i for i, c in enumerate(K4) if c == "W"}
        return {j for i in s for j in (i-1, i, i+1) if 0 <= j < len(K4)}
    return {i for i in range(len(K4)) if i % period == 0}

def effective(pos, deleted):
    return pos - sum(i < pos for i in deleted)

def fit_and_score(text, deleted, mode, period):
    kept = "".join(c for i, c in enumerate(text) if i not in deleted)
    # A deleted crib character invalidates this mask.
    mapped = []
    for start, plain in CRIBS:
        if any(i in deleted for i in range(start, start + len(plain))):
            return None
        mapped.append((effective(start, deleted), plain))
    for train_i, hold_i in ((0, 1), (1, 0)):
        tstart, tplain = mapped[train_i]
        hstart, hplain = mapped[hold_i]
        for seg in (1, 2, 3, 4, 5, 6, 7):
            shifts = {}
            ok = True
            for j, p in enumerate(tplain):
                k = j % seg
                c = kept[tstart + j]
                x = (val(c) + val(p)) % 26 if mode == "beaufort" else (val(c) - val(p)) % 26
                if k in shifts and shifts[k] != x: ok = False
                shifts[k] = x
            if not ok: continue
            hits = sum(decrypt(kept[hstart+j], shifts[j % seg], mode) == p
                       for j, p in enumerate(hplain) if j % seg in shifts)
            yield {"train": CRIBS[train_i][1], "holdout": CRIBS[hold_i][1],
                   "segment_period": seg, "hits": hits, "holdout_len": len(hplain),
                   "mask_size": len(deleted), "mode": mode, "mask_period": period}

def main():
    masks = [("w", None), ("w-neighbors", None)] + [("periodic", p) for p in range(5, 13)]
    rows = []
    rejected = []
    for kind, p in masks:
        deleted = mask_indices(kind, p)
        bad = [plain for start, plain in CRIBS if any(i in deleted for i in range(start, start + len(plain)))]
        if bad:
            rejected.append({"mask": kind, "period": p, "reason": "deletes_known_crib", "cribs": bad})
            continue
        for mode in ("vig", "beaufort"):
            got = fit_and_score(K4, deleted, mode, p)
            if got: rows.extend(got)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"experiment": "exp01", "cipher_len": len(K4),
                               "cribs": CRIBS, "rows": rows,
                               "rejected": rejected,
                               "note": "Synthetic round-trip belongs in unit tests; these rows are K4 falsification scores."}, indent=2))
    print(f"wrote {OUT} ({len(rows)} rows)")

if __name__ == "__main__": main()
