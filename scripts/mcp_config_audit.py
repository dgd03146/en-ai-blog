#!/usr/bin/env python3
"""
List every MCP server a client config launches and whether its package is pinned.

    python3 scripts/mcp_config_audit.py config.json

Reads the Claude Desktop / Claude Code shape (`mcpServers` map with `command`
and `args`). Packages launched with `uvx` or `npx -y` and no version resolve to
whatever is newest at start time. That is the path a malicious release takes
when it becomes the default for a client that restarts.

Exit code 1 if any server is unpinned, 0 if all are pinned or local.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PINNED_PATTERNS = [
    re.compile(r"^[\w.-]+==[\w.]+"),          # pip style: pkg==1.2.3
    re.compile(r"^[\w./@-]+@\d+\.\d+\.\d+"),  # uvx style: pkg@1.2.3
    re.compile(r"^[\w./@-]+@" + r"[0-9a-f]{7,40}$"),  # git sha
]
UNPINNED_RUNNERS = {"uvx", "npx", "pnpx", "bunx"}


def classify(entry: dict) -> tuple[str, str]:
    command = str(entry.get("command", ""))
    args = [str(a) for a in entry.get("args", [])]
    runner = Path(command).name
    package = None
    for i, arg in enumerate(args):
        if arg.startswith("-"):
            continue
        if runner in UNPINNED_RUNNERS:
            package = arg
            break
        if runner.startswith("python") and i > 1:
            continue
    if runner == "docker":
        image = next((a for a in args if not a.startswith("-") and a != "run"), "")
        if not image:
            return "unpinned", "docker (no image)"
        tag = image.rsplit(":", 1)[-1] if ":" in image else "latest"
        if tag == "latest":
            return "unpinned", image
        return "pinned", image
    if runner not in UNPINNED_RUNNERS:
        if "://" in command:
            return "remote", command
        return ("local", args[0] if args else command)
    if package is None:
        return "unpinned", f"{runner} (no package argument)"
    if any(p.match(package) for p in PINNED_PATTERNS):
        return "pinned", package
    if package.endswith("@latest"):
        return "unpinned", package
    return "unpinned", package


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    config = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    servers = config.get("mcpServers", config)

    width = max((len(name) for name in servers), default=4)
    bad = 0
    print(f"{'server'.ljust(width)}  {'state':8}  launch")
    for name, entry in servers.items():
        state, detail = classify(entry)
        if state == "unpinned":
            bad += 1
        print(f"{name.ljust(width)}  {state:8}  {detail}")
    print()
    print(f"{len(servers)} servers, {bad} unpinned")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
