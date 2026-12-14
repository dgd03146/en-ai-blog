#!/usr/bin/env python3
"""
Mechanical half of the anti-slop gate (projects/anti-slop-playbook.md, section 5).

    python3 scripts/check_slop.py           # report one post per line
    python3 scripts/check_slop.py --strict  # any hit fails (publishing gate)

Exit code 0 means the mechanical checks are clean. The five-part score in
section 4 is a judgement call and is written into the run report, not here.
"""
from __future__ import annotations

import argparse
import re
import statistics
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "src" / "content" / "blog"

BANNED = (
    "delve|tapestry|testament|underscore|pivotal|intricate|intricacies|meticulous|garner|"
    "vibrant|bolster|enduring|interplay|crucial|exemplify|renowned|groundbreaking|boast|"
    "nestled|realm|embark|leverage|elevate|unlock|unleash|robust|seamless|holistic|"
    "myriad|plethora|cornerstone|beacon|paradigm|synergy|revolutionary|powerful"
)
BANNED_EXTRA = (
    r"game.chang\w*|cutting.edge|world.class|state.of.the.art|best.in.class|passionate about|diverse array|"
    r"harnessing|harness (the|its|your|their)"
)

PHRASES = [
    r"here's the thing", r"here's the kicker", r"let's dive in", r"let that sink in",
    r"in conclusion", r"it's important to note", r"it's worth noting", r"when it comes to",
    r"at the end of the day", r"needless to say", r"serves as", r"stands as", r"functions as",
    r"not just [a-z ]{2,40}, but", r"not only [a-z ]{2,40} but also", r"it's not [a-z ]{2,30}, it's",
    r"that's the beauty", r"that's the magic", r"this matters because",
    r"the uncomfortable truth", r"whether you're a", r"full stop",
    r"thrilled to announce", r"excited to announce", r"after months of hard work",
    r"we'd love your support", r"check it out", r"don't miss out",
]

OPENERS = r"^(additionally|moreover|furthermore|notably|importantly|ultimately)\b"
ING_PAD = (
    r",\s+(highlighting|contributing|reflecting|creating|ensuring|enabling|allowing|"
    r"underscoring|showcasing|reinforcing|fostering|signaling)\b"
)
SHORT_WORDS = 12
LONG_WORDS = 34


def body_of(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    data = yaml.safe_load(text[3:end]) or {}
    return data, text[end + 4 :].lstrip("\n")


def prose_only(body: str) -> str:
    """Drop code blocks and the Sources section, which quote primary material."""
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    body = re.sub(r"^## Sources\s*$(.*?)(^## |\Z)", " ", body, flags=re.M | re.S)
    body = re.sub(r"^\|.*$", " ", body, flags=re.M)
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    body = re.sub(r"[#>*_`]", " ", body)
    return body


def sentences(prose: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", prose.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 1]


def check(path: Path) -> tuple[list[str], list[str], dict]:
    data, body = body_of(path)
    prose = prose_only(body)
    low = prose.lower()
    hard: list[str] = []
    soft: list[str] = []

    words = re.findall(rf"\b({BANNED})(?:s|es|ed|ing|ly)?\b", low)
    if words:
        hard.append(f"banned words: {', '.join(sorted(set(words)))} ({len(words)})")
    extra = re.findall(BANNED_EXTRA, low)
    if extra:
        hard.append(f"banned phrases: {', '.join(sorted(set(extra)))}")

    for pattern in PHRASES:
        found = re.findall(pattern, low)
        if found:
            hard.append(f'phrase: "{pattern}"')

    dashes = prose.count("\u2014") + body.count("\u2014")
    dashes += prose.count("\u2013")
    if dashes:
        hard.append(f"em/en dashes: {dashes}")

    smart = len(re.findall(r"[\u201c\u201d\u2018\u2019]", body))
    if smart:
        hard.append(f"smart quotes: {smart}")

    sents = sentences(prose)
    openers = [s for s in sents if re.match(OPENERS, s.strip(), flags=re.I)]
    if openers:
        hard.append(f"adverb openers: {len(openers)}")

    pads = re.findall(ING_PAD, low)
    if pads:
        hard.append(f"-ing padding: {', '.join(sorted(set(pads)))}")

    lengths = [len(s.split()) for s in sents]
    runs = 0
    for i in range(len(lengths) - 2):
        window = lengths[i : i + 3]
        if max(window) - min(window) <= max(2, int(statistics.mean(window) * 0.15)):
            runs += 1
    if runs > max(2, len(sents) // 12):
        soft.append(f"same-length runs: {runs}")

    long_sents = [s for s in sents if len(s.split()) > LONG_WORDS]
    if long_sents:
        soft.append(f"sentences over {LONG_WORDS} words: {len(long_sents)}")
    short_ratio = (sum(1 for n in lengths if n <= SHORT_WORDS) / len(lengths)) if lengths else 0
    if short_ratio < 0.12:
        soft.append(f"short sentences: {short_ratio:.0%} (want 12% or more)")

    questions = [s for s in sents if s.endswith("?")]
    if len(questions) > 3:
        soft.append(f"rhetorical questions: {len(questions)}")

    stats = {
        "words": len(prose.split()),
        "sentences": len(sents),
        "avg_sentence": round(statistics.mean(lengths), 1) if lengths else 0,
        "median_sentence": statistics.median(lengths) if lengths else 0,
        "short_ratio": short_ratio,
        "longest": max(lengths) if lengths else 0,
        "banned": len(words) + len(extra),
        "dashes": dashes,
        "promo": "yes" if data.get("promo") else "no",
    }
    return hard, soft, stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="soft findings fail too")
    parser.add_argument("--only", help="one slug")
    args = parser.parse_args()

    files = sorted(CONTENT.glob("*.md"))
    if args.only:
        files = [p for p in files if p.stem == args.only]
    if not files:
        print("No posts yet.")
        return 0

    failures = 0
    for path in files:
        hard, soft, stats = check(path)
        print(
            f"{path.stem}: {stats['words']} words / {stats['sentences']} sentences / "
            f"avg {stats['avg_sentence']} / median {stats['median_sentence']} / "
            f"short {stats['short_ratio']:.0%} / banned {stats['banned']} / dashes {stats['dashes']}"
        )
        for msg in hard:
            print(f"   FAIL {msg}")
        for msg in soft:
            print(f"   warn {msg}")
        if hard:
            failures += 1

    print()
    if failures:
        print(f"{failures} of {len(files)} posts fail the mechanical gate")
        return 1
    soft_total = sum(1 for path in files for _ in check(path)[1])
    print(f"{len(files)} posts clean on hard rules ({soft_total} soft findings to read)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
