#!/usr/bin/env python3
"""
SEO and quality gate for the English posts.

    python3 scripts/check_seo.py           # report
    python3 scripts/check_seo.py --strict  # warnings fail too (the publishing gate)

Exit code 0 means publishable. It looks at:
- title and description length (how they truncate in search)
- heading structure (at least three H2, no H1 in the body)
- body length, comparison table, FAQ count
- primary keyword present in title or description and in the body
- internal links and `related` ids that point at nothing
- duplicate titles
- Open Graph image presence
- three or more distinct primary sources in the Sources section
- writing tells: banned words, em dashes, smart quotes, stock phrases, placeholders
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "src" / "content" / "blog"
PUBLIC = ROOT / "public"

BANNED = [
    "delve", "tapestry", "testament", "underscore", "pivotal", "intricate", "intricacies",
    "meticulous", "garner", "vibrant", "bolster", "enduring", "interplay", "crucial",
    "exemplify", "renowned", "groundbreaking", "boast", "nestled", "realm", "embark",
    "leverage", "elevate", "unlock", "unleash", "harness", "robust", "seamless",
    "holistic", "myriad", "plethora", "cornerstone", "beacon", "game-changer",
    "paradigm", "synergy", "cutting-edge", "world-class", "state-of-the-art",
    "best-in-class", "revolutionary", "powerful", "passionate about", "diverse array",
    "landscape of", "in today's world",
]
BANNED_PHRASES = [
    "here's the thing", "here's the kicker", "let's dive in", "let that sink in",
    "in conclusion", "it's important to note", "it's worth noting", "when it comes to",
    "at the end of the day", "needless to say", "serves as", "stands as", "functions as",
    "not just ", "not only ", "that's the beauty", "that's the magic", "full stop",
    "this matters because", "the uncomfortable truth", "whether you're a",
    "thrilled to announce", "excited to announce", "after months of hard work",
    "we'd love your support", "we couldn't have done it", "check it out",
    "don't miss out", "did you know",
]
AI_PHRASES = [
    "in this article", "in this post, we", "let's take a look", "let's explore",
    "we'll cover", "in summary", "to sum up", "the future looks bright",
]

PLACEHOLDERS = ["(example)", "todo", "fixme", "lorem ipsum", "xxx", "placeholder text"]

RED, YELLOW, GREEN, DIM, RESET = "\033[31m", "\033[33m", "\033[32m", "\033[2m", "\033[0m"


def parse(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError("no front matter")
    end = text.find("\n---", 3)
    if end == -1:
        raise ValueError("front matter is not closed")
    data = yaml.safe_load(text[3:end]) or {}
    body = text[end + 4 :].lstrip("\n")
    return data, body


def strip_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def words(text: str) -> int:
    plain = re.sub(r"```.*?```", " ", text, flags=re.S)
    plain = re.sub(r"[#>*_`|]", " ", plain)
    return len(plain.split())


class Result:
    def __init__(self, slug: str) -> None:
        self.slug = slug
        self.errors: list[str] = []
        self.warns: list[str] = []
        self.infos: list[str] = []
        self.stats: dict = {}

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warns.append(msg)

    def info(self, msg: str) -> None:
        self.infos.append(msg)


def check_post(path: Path, slugs: set[str], titles: dict[str, str]) -> Result:
    res = Result(path.stem)
    try:
        data, body = parse(path)
    except ValueError as exc:
        res.error(str(exc))
        return res

    title = str(data.get("title", ""))
    desc = str(data.get("description", ""))
    tags = data.get("tags") or []
    keywords = data.get("keywords") or []
    faq = data.get("faq") or []
    related = data.get("related") or []
    draft = bool(data.get("draft", False))
    body_plain = strip_code(body)
    word_count = words(body)
    sources_declared = int(data.get("sources") or 0)

    res.stats = {
        "title": len(title),
        "desc": len(desc),
        "words": word_count,
        "h2": len(re.findall(r"^## ", body, flags=re.M)),
        "h3": len(re.findall(r"^### ", body, flags=re.M)),
        "tables": len(re.findall(r"^\| *---", body, flags=re.M)),
        "faq": len(faq),
        "sources": sources_declared,
        "draft": draft,
    }

    # --- title
    if not title:
        res.error("title is empty")
    else:
        if len(title) > 65:
            res.warn(f"title is {len(title)} chars (keep under 65)")
        if len(title) < 25:
            res.warn(f"title is short ({len(title)} chars)")
        if title.endswith("."):
            res.warn("title ends with a full stop")
        if re.search(r"\b(A|An|The)\b", title) and ":" not in title and "-" not in title:
            res.info("title has no colon or dash; check it reads as a sentence")
    if title in titles:
        res.error(f"duplicate title: {titles[title]}")

    # --- description
    if not desc:
        res.error("description is empty")
    elif not 70 <= len(desc) <= 165:
        res.warn(f"description is {len(desc)} chars (aim for 70 to 165)")

    # --- structure
    h2 = res.stats["h2"]
    if h2 < 3:
        res.error(f"only {h2} H2 headings (three or more)")
    if re.search(r"^# ", body_plain, flags=re.M):
        res.error("body contains an H1; the title lives in front matter")
    if re.search(r"^##### ", body_plain, flags=re.M):
        res.warn("H5 used; stay at H2 to H4")

    # --- length
    if word_count < 900:
        res.warn(f"body is {word_count} words (aim for 1,200 or more)")
    if word_count > 3200:
        res.warn(f"body is {word_count} words (tighten before publishing)")

    # --- shape
    if not res.stats["tables"]:
        res.warn("no Markdown comparison table")
    if len(faq) < 2:
        res.warn(f"{len(faq)} FAQ entries (two or more)")
    for item in faq:
        q = str(item.get("q", ""))
        a = str(item.get("a", ""))
        if not q.endswith("?"):
            res.warn(f"FAQ question does not end with ?: {q[:40]}")
        if len(a) < 60:
            res.warn(f"FAQ answer is thin ({len(a)} chars): {q[:40]}")

    # --- tags and keywords
    if not tags:
        res.error("tags are empty")
    elif len(tags) > 6:
        res.warn(f"{len(tags)} tags (six at most)")
    if not keywords:
        res.warn("keywords are empty (internal note for search intent)")
    else:
        primary = str(keywords[0])
        tokens = [t for t in re.split(r"[\s/]+", primary) if t]
        if tokens:
            in_title = [t for t in tokens if t.lower() in title.lower()]
            in_desc = [t for t in tokens if t.lower() in desc.lower()]
            if not in_title and not in_desc:
                res.warn(f'primary keyword "{primary}" is in neither title nor description')
            missing = [t for t in tokens if t.lower() not in body_plain.lower()]
            if len(missing) == len(tokens):
                res.warn(f'primary keyword "{primary}" never appears in the body')
            elif missing:
                res.info(f"words from the primary keyword not in the body: {', '.join(missing)}")

    # --- internal links
    for link in re.findall(r"\]\((/blog/[^)#?]+)", body):
        slug = link.strip("/").split("/")[-1]
        if slug not in slugs:
            res.error(f"internal link points nowhere: {link}")
    internal = re.findall(r"\]\((/blog/[^)]+)\)", body)
    if len(internal) < 2:
        res.warn(f"{len(internal)} internal links (two or more)")

    for rid in related:
        if rid not in slugs:
            res.error(f"related id points nowhere: {rid}")

    # --- sources
    sources_section = re.search(r"^## Sources\s*$(.*?)(^## |\Z)", body, flags=re.M | re.S)
    if not sources_section:
        res.error("no `## Sources` section")
    else:
        links = re.findall(r"\]\((https?://[^)]+)\)", sources_section.group(1))
        hosts = {urlparse(link).netloc.replace("www.", "") for link in links}
        res.stats["source_links"] = len(links)
        res.stats["source_hosts"] = len(hosts)
        if len(links) < 3:
            res.warn(f"{len(links)} source links (three or more)")
        if len(hosts) < 3:
            res.warn(f"sources come from {len(hosts)} hosts (aim for three)")
        if sources_declared and sources_declared != len(links):
            res.warn(f"front matter says {sources_declared} sources, section lists {len(links)}")

    # --- OGP
    if not (PUBLIC / "og" / f"{path.stem}.png").exists():
        res.warn("no Open Graph image (python3 scripts/make_ogp.py)")

    # --- writing tells
    low = body_plain.lower()
    hits = sorted({w for w in BANNED if re.search(rf"\b{re.escape(w)}\b", low)})
    phrase_hits = sorted({p for p in BANNED_PHRASES if p in low})
    if len(hits) + len(phrase_hits) >= 3:
        res.error(f"writing tells ({len(hits) + len(phrase_hits)}): {', '.join(hits + phrase_hits)}")
    elif hits or phrase_hits:
        res.warn(f"writing tells ({len(hits) + len(phrase_hits)}): {', '.join(hits + phrase_hits)}")
    for phrase in AI_PHRASES:
        if phrase in low:
            res.warn(f'stock phrase: "{phrase}"')

    if "\u2014" in body or "\u2013" in body:
        res.error("em or en dash in the body (use commas, colons or brackets)")
    if re.search(r"[\u201c\u201d\u2018\u2019]", body):
        res.error("smart quotes in the body (use straight quotes)")

    for token in PLACEHOLDERS:
        if token in low:
            res.error(f'placeholder left in the body: "{token}"')

    # --- promo
    promo = data.get("promo") or {}
    if promo:
        href = str(promo.get("href", ""))
        if href.count("utm_campaign=") != 1:
            res.warn("promo link has no single utm_campaign")
        note = str(promo.get("note", "")).lower()
        # An absent note falls back to the KitBox default, which discloses the link.
        if note and "affiliate" not in note and "commission" not in note:
            res.warn("promo note does not disclose the commercial relationship")

    if draft:
        res.info("draft: true (not published)")

    return res


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="warnings fail too")
    parser.add_argument("--quiet", action="store_true", help="show failures only")
    args = parser.parse_args()

    files = sorted(CONTENT.glob("*.md"))
    if not files:
        print("No posts yet.")
        return 0

    slugs = {p.stem for p in files}
    titles: dict[str, str] = {}
    for path in files:
        try:
            data, _ = parse(path)
        except ValueError:
            continue
        title = str(data.get("title", ""))
        if title:
            titles.setdefault(title, path.stem)

    results = [check_post(p, slugs, {k: v for k, v in titles.items() if v != p.stem}) for p in files]

    total_errors = total_warns = 0
    for res in results:
        status, color = "OK", GREEN
        if res.errors:
            status, color = "FAIL", RED
        elif res.warns:
            status, color = "WARN", YELLOW

        s = res.stats
        if not args.quiet or res.errors or res.warns:
            print(f"{color}[{status}]{RESET} {res.slug}  "
                  f"{DIM}title {s.get('title','-')} / desc {s.get('desc','-')} / "
                  f"{s.get('words','-')} words / H2 {s.get('h2','-')} / FAQ {s.get('faq','-')} / "
                  f"sources {s.get('source_hosts','-')} hosts{RESET}")
            for msg in res.errors:
                print(f"   {RED}x{RESET} {msg}")
            for msg in res.warns:
                print(f"   {YELLOW}!{RESET} {msg}")
            if not args.quiet:
                for msg in res.infos:
                    print(f"   {DIM}. {msg}{RESET}")

        total_errors += len(res.errors)
        total_warns += len(res.warns)

    print()
    print(f"posts {len(files)} / errors {total_errors} / warnings {total_warns}")

    if total_errors:
        return 1
    if args.strict and total_warns:
        print("--strict: warnings fail the gate")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
