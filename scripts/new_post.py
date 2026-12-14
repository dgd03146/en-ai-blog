#!/usr/bin/env python3
"""
Scaffold the next English post from the topic queue.

    python3 scripts/new_post.py              # take the next queued topic
    python3 scripts/new_post.py --list       # show the queue
    python3 scripts/new_post.py --slug foo   # scaffold a specific queued slug

The script only writes structure and front matter. The draft body is a set of
headings and the questions the post must answer; the writing and every number
are added by the run, from primary sources.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "scripts" / "topics.json"
CONTENT = ROOT / "src" / "content" / "blog"

GUMROAD = "https://ibory1220.gumroad.com/l/agent-harness-kit"

SKELETON = """## What happened

## Why this reaches your repository

## How to check your own setup

```bash
# commands that produce the evidence in this section
```

## What the fix looks like

## What still is not covered

## Sources

1. [Title](https://example.com)
2. [Title](https://example.com)
3. [Title](https://example.com)
"""


def load() -> dict:
    return json.loads(TOPICS.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--slug")
    parser.add_argument("--date", help="YYYY-MM-DD, defaults to today in UTC")
    args = parser.parse_args()

    data = load()
    topics = data.get("topics", [])

    if args.list:
        for topic in topics:
            print(f"[{topic.get('status','queued'):9}] {topic['slug']}: {topic['title']}")
        return 0

    if args.slug:
        topic = next((t for t in topics if t["slug"] == args.slug), None)
        if not topic:
            print(f"No queued topic with slug {args.slug}")
            return 1
    else:
        topic = next((t for t in topics if t.get("status", "queued") == "queued"), None)
        if not topic:
            print("Queue is empty. Add a topic to scripts/topics.json first.")
            return 1

    slug = topic["slug"]
    target = CONTENT / f"{slug}.md"
    if target.exists():
        print(f"Already exists: {target.relative_to(ROOT)}")
        return 1

    date = args.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    promo_href = f"{GUMROAD}?utm_source=en-blog&utm_medium=post&utm_campaign={slug}"

    front = f"""---
title: "{topic['title']}"
description: "{topic['description']}"
pubDate: {date}
category: {topic.get('category', 'notes')}
tags: [{', '.join(topic.get('tags', []))}]
intent: "{topic.get('intent', '')}"
keywords: [{', '.join(topic.get('keywords', []))}]
faq: []
sources: 0
related: []
factChecked: {date}
draft: true
toc: true
promo:
  label: "If you want the templates"
  title: "Agent Harness Kit"
  body: "The AGENTS.md and harness files this post describes, with the checks already wired in."
  href: "{promo_href}"
  cta: "See the kit on Gumroad"
---

{SKELETON}"""

    target.write_text(front, encoding="utf-8")
    print(f"Wrote {target.relative_to(ROOT)}")
    print("Next: write the body from primary sources, then")
    print(f"  python3 scripts/make_ogp.py --only {slug}")
    print(f"  python3 scripts/check_seo.py --strict && python3 scripts/check_slop.py --strict")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
