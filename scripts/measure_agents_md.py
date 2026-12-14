#!/usr/bin/env python3
"""
Measure AGENTS.md across a fixed list of public repositories.

    GITHUB_TOKEN is not needed: the public API allows 60 unauthenticated requests an
hour and this list needs about twenty.

    python3 scripts/measure_agents_md.py --date 2026-12-15

Writes data/agents-md-<date>.json (per-file numbers and the aggregate) and prints
a Markdown table. The repository list is fixed on purpose: a post should be able
to state exactly which files it looked at, on which day, at which commit.

Metrics per file:
- lines, words, bytes
- H2 and H3 count
- fenced code blocks, Markdown tables, bullet lines
- counts of must / never / always / do not
- whether the file names a test, lint, build or typecheck command
- duplicate non-empty lines of 40 characters or more
- the longest section in words
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"

REPOS = [
    "modelcontextprotocol/servers",
    "block/goose",
    "microsoft/vscode",
    "vercel/next.js",
    "withastro/astro",
    "sveltejs/svelte",
    "TanStack/query",
    "biomejs/biome",
    "oxc-project/oxc",
    "astral-sh/uv",
    "astral-sh/ruff",
    "pnpm/pnpm",
    "storybookjs/storybook",
    "nrwl/nx",
    "cline/cline",
    "All-Hands-AI/OpenHands",
    "charmbracelet/crush",
    "sst/opencode",
    "browser-use/browser-use",
    "tldraw/tldraw",
    "supabase/supabase",
    "calcom/cal.com",
]

PATHS = ["AGENTS.md", ".github/AGENTS.md"]

COMMAND_PATTERNS = {
    "test": r"\b(npm|pnpm|yarn|bun|uv|cargo|go|pytest|vitest|jest|make|just|gradle|mvn)\b[^\n]{0,40}\b(test|check|spec)\b",
    "lint": r"\b(npm|pnpm|yarn|bun|ruff|eslint|biome|clippy|cargo|make)\b[^\n]{0,30}\b(lint|fmt|format)\b",
    "build": r"\b(npm|pnpm|yarn|bun|cargo|go|make|nx)\b[^\n]{0,30}\bbuild\b",
    "typecheck": r"\b(tsc|typecheck|type-check|mypy|pyright)\b",
}


def api(url: str) -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "applied-agents-measure"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as resp:
        return json.load(resp)


def raw(repo: str, branch: str, path: str) -> str | None:
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{path}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "applied-agents-measure"}), timeout=30) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None


def longest_section(text: str) -> int:
    parts = re.split(r"^## ", text, flags=re.M)
    return max((len(p.split()) for p in parts), default=0)


def count_tokens(text: str) -> int | None:
    """o200k_base token count when tiktoken is installed, otherwise None."""
    try:
        import tiktoken

        return len(tiktoken.get_encoding("o200k_base").encode(text))
    except Exception:
        return None


def measure(repo: str, branch: str, path: str, text: str, stars: int) -> dict:
    lines = text.splitlines()
    words = text.split()
    duplicate_lines = [
        line.strip()
        for line, count in __import__("collections").Counter(
            line.strip() for line in lines if len(line.strip()) >= 40
        ).items()
        if count > 1
    ]
    commands = {name: bool(re.search(pattern, text, flags=re.I)) for name, pattern in COMMAND_PATTERNS.items()}
    return {
        "repo": repo,
        "path": path,
        "branch": branch,
        "stars": stars,
        "bytes": len(text.encode("utf-8")),
        "lines": len(lines),
        "words": len(words),
        "tokens_o200k": count_tokens(text),
        "h2": len(re.findall(r"^## ", text, flags=re.M)),
        "h3": len(re.findall(r"^### ", text, flags=re.M)),
        "code_blocks": len(re.findall(r"^```", text, flags=re.M)) // 2,
        "tables": len(re.findall(r"^\| *---", text, flags=re.M)),
        "bullets": len(re.findall(r"^\s*[-*] ", text, flags=re.M)),
        "must": len(re.findall(r"\bmust\b", text, flags=re.I)),
        "never": len(re.findall(r"\bnever\b", text, flags=re.I)),
        "always": len(re.findall(r"\balways\b", text, flags=re.I)),
        "do_not": len(re.findall(r"\b(do not|don't)\b", text, flags=re.I)),
        "commands": commands,
        "duplicate_lines": len(duplicate_lines),
        "longest_section_words": longest_section(text),
    }


def summarize(rows: list[dict]) -> dict:
    def dist(key: str) -> dict:
        values = [r[key] for r in rows]
        return {
            "min": min(values),
            "median": statistics.median(values),
            "mean": round(statistics.mean(values), 1),
            "max": max(values),
        }

    named = {name: sum(1 for r in rows if r["commands"][name]) for name in COMMAND_PATTERNS}
    return {
        "files": len(rows),
        "repos": len({r["repo"] for r in rows}),
        "lines": dist("lines"),
        "words": dist("words"),
        "h2": dist("h2"),
        "code_blocks": dist("code_blocks"),
        "duplicate_files": sum(1 for r in rows if r["duplicate_lines"] > 0),
        "mentions": {
            "must": sum(r["must"] for r in rows),
            "never": sum(r["never"] for r in rows),
            "always": sum(r["always"] for r in rows),
            "do_not": sum(r["do_not"] for r in rows),
        },
        "files_naming_command": named,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    args = parser.parse_args()

    rows: list[dict] = []
    missing: list[str] = []
    for repo in REPOS:
        try:
            meta = api(f"https://api.github.com/repos/{repo}")
        except Exception as exc:  # rate limits, renamed repos
            missing.append(f"{repo} (metadata: {exc})")
            continue
        branch = meta["default_branch"]
        stars = meta["stargazers_count"]
        found = False
        for path in PATHS:
            text = raw(repo, branch, path)
            if text:
                rows.append(measure(repo, branch, path, text, stars))
                found = True
        if not found:
            missing.append(f"{repo} (no AGENTS.md)")

    summary = summarize(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "collected_at": args.date,
        "method": "Root AGENTS.md and .github/AGENTS.md fetched from each repository's default branch; metrics computed by scripts/measure_agents_md.py.",
        "summary": summary,
        "files": sorted(rows, key=lambda r: -r["stars"]),
        "missing": missing,
    }
    out = OUT_DIR / f"agents-md-{args.date}.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"{'repository':38} {'stars':>7} {'lines':>6} {'words':>6} {'h2':>4} {'code':>5} {'test':>5} {'lint':>5}")
    for row in sorted(rows, key=lambda r: -r["stars"]):
        print(
            f"{row['repo']:38} {row['stars']:>7} {row['lines']:>6} {row['words']:>6} "
            f"{row['h2']:>4} {row['code_blocks']:>5} {str(row['commands']['test']):>5} {str(row['commands']['lint']):>5}"
        )
    print()
    print(json.dumps(summary, indent=2))
    if missing:
        print("\nmissing:")
        for item in missing:
            print(f"  {item}")
    print(f"\nwrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
