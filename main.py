#!/usr/bin/env python3
"""Consistency audit for the character-lock video formula.

The formula has to survive a 1,000-character cap while covering six
jobs: a lock sheet with identity anchors, a per-shot prompt template
with a negative prompt, continuity rules (seed, reference frames,
adapter weight), one steady voice with lip-sync, sound levels, and
QC with a drift fix.  This validator checks that every numbered
step is present in order, that the concrete defaults a creator can
copy verbatim (seed 42, adapter 0.8, rate 0.95, -14 LUFS) survived
the squeeze, and writes the formula to /output/entry.txt.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY = HERE / "entry.txt"
OUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
CAP = 1000
STEPS = ("1) LOCK SHEET", "2) EVERY SHOT", "3) CONTINUITY",
         "4) VOICE", "5) SOUND", "6) QC")
ANCHORS = ("teal bob", "amber eyes", "red scarf always on her left",
           "head:body 1:3", "#0E7C86")
DEFAULTS = ("seed 42", "0.8", "pitch +2", "rate 0.95", "-38dB",
            "1080x1920", "-14 LUFS", "24fps")
VAGUE = ("high quality", "beautiful", "amazing", "etc.", "as needed",
         "somehow", "just prompt")


def read_entry() -> str:
    raw = ENTRY.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise SystemExit("BOM detected; lock sheets start clean")
    if raw.endswith((b"\n", b"\r")):
        raise SystemExit("no trailing newline; every character is budgeted")
    return raw.decode("utf-8")


def audit(text: str) -> list[str]:
    problems = []
    if "\n" in text or "\r" in text:
        problems.append("one block of text; the gate counts characters, not lines")
    if not 1 <= len(text) <= CAP:
        problems.append(f"{len(text)} chars, cap is {CAP}")
    for step in STEPS:
        if step not in text:
            problems.append(f"missing step: {step}")
    positions = [text.index(s) for s in STEPS if s in text]
    if positions != sorted(positions):
        problems.append("steps must run lock sheet -> shot -> continuity -> voice -> sound -> QC")
    for anchor in ANCHORS:
        if anchor not in text:
            problems.append(f"identity anchor dropped: {anchor}")
    for default in DEFAULTS:
        if default not in text:
            problems.append(f"copyable default dropped: {default}")
    if "negative" not in text or "extra fingers" not in text:
        problems.append("the negative prompt guards the hands; keep it")
    if "lip-sync" not in text:
        problems.append("voice without lip-sync is a dubbed cartoon")
    for word in VAGUE:
        if word in text.lower():
            problems.append(f"vague filler banned: {word}")
    if "Drift fix" not in text:
        problems.append("a formula without a drift fix fails on shot three")
    if text.count("[") != text.count("]") or text.count("[") < 2:
        problems.append("the shot template needs its [action] and [place] slots")
    if len(text) < 900:
        problems.append("under 900 chars means a default was squeezed out")
    return problems


def main() -> int:
    text = read_entry()
    problems = audit(text)
    if problems:
        raise SystemExit("entry rejected: " + "; ".join(problems))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "entry.txt").write_text(text, encoding="utf-8")
    if (OUT / "entry.txt").read_bytes() != ENTRY.read_bytes():
        raise SystemExit("round-trip check failed: output bytes differ")
    print(f"OK: {len(text)} chars, character locked -> {OUT / 'entry.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
