"""Test the checker on the labelled pairs and compare it with basic spelling matching.

    python evaluate.py                 results on the "build" half
    python evaluate.py --split test    results on the held-back half
    python evaluate.py --errors        also list the mistakes
"""

import argparse
import csv
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from arabic_name_matcher import THRESHOLD, compare

DATA = Path(__file__).parent / "data" / "name_pairs.csv"


def load(path=DATA):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["label"] in ("same", "different")]


def spelling_score(a, b):
    """The simple method: how similar are the letters?"""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def measure(rows, scores, threshold):
    tp = fp = fn = tn = 0
    for r, s in zip(rows, scores):
        same, flagged = r["label"] == "same", s >= threshold
        tp += same and flagged
        fn += same and not flagged
        fp += (not same) and flagged
        tn += (not same) and not flagged
    return tp, fn, fp, tn


def best_spelling_threshold(rows):
    """Give the simple method its best chance: pick its threshold on the build half."""
    scores = [spelling_score(r["name_a"], r["name_b"]) for r in rows]

    def correct(t):
        tp, _, _, tn = measure(rows, scores, t)
        return tp + tn
    return max((t / 100 for t in range(30, 100)), key=correct)


def line(name, counts):
    tp, fn, fp, tn = counts
    return (f"{name:<22} found {tp}/{tp + fn} same-name pairs, "
            f"wrongly flagged {fp}/{fp + tn}, "
            f"correct {(tp + tn) / (tp + fn + fp + tn):.0%}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=("build", "test"), default="build")
    p.add_argument("--errors", action="store_true")
    args = p.parse_args()

    everything = load()
    build = [r for r in everything if r["split"] == "build"]
    rows = [r for r in everything if r["split"] == args.split]
    checked = sum(r["checked"] == "yes" for r in rows)
    print(f"{args.split} half: {len(rows)} pairs, {checked} checked by a person\n")

    simple_t = best_spelling_threshold(build)
    simple = [spelling_score(r["name_a"], r["name_b"]) for r in rows]
    ours = [compare(r["name_a"], r["name_b"]).score for r in rows]
    latin = [i for i, r in enumerate(rows) if r["category"] != "arabic_script"
             and r["name_a"].isascii() and r["name_b"].isascii()]

    print("All pairs")
    print(" ", line("Basic spelling", measure(rows, simple, simple_t)))
    print(" ", line("This checker", measure(rows, ours, THRESHOLD)))
    sub = [rows[i] for i in latin]
    print("Latin letters only (basic spelling cannot compare Arabic script)")
    print(" ", line("Basic spelling", measure(sub, [simple[i] for i in latin], simple_t)))
    print(" ", line("This checker", measure(sub, [ours[i] for i in latin], THRESHOLD)))

    groups = defaultdict(lambda: [0, 0])
    for r, s in zip(rows, ours):
        g = groups[(r["label"], r["category"])]
        g[0] += (s >= THRESHOLD) == (r["label"] == "same")
        g[1] += 1
    print("\nThis checker by group")
    for (label, cat), (ok, n) in sorted(groups.items()):
        print(f"  {label:<10} {cat:<22} {ok}/{n}")

    if args.errors:
        print("\nMistakes")
        for r, s in zip(rows, ours):
            if (s >= THRESHOLD) != (r["label"] == "same"):
                print(f"  {r['id']} {r['name_a']} / {r['name_b']}: {s:.3f}, labelled {r['label']}")


if __name__ == "__main__":
    main()
