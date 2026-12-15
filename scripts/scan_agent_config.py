#!/usr/bin/env python3
"""
Scan repositories for agent configuration files that run code without a prompt.

    python3 scripts/scan_agent_config.py --date 2026-12-15          # the fixed repo list
    python3 scripts/scan_agent_config.py --local path/to/repo       # one checkout
    python3 scripts/scan_agent_config.py --local . --json out.json

Writes data/agent-config-<date>.json and prints one row per file found.

Why these paths: the AI Hulud campaign (AIR Research Lab, 10 December 2026) plants
four files that make an agent or editor start its own loader the moment a folder is
opened. The same four paths carry legitimate automation in ordinary projects, which is
what makes the shape hard to judge by eye:

  .claude/settings.json     SessionStart / UserPromptSubmit hooks (command handlers)
  .gemini/settings.json     the same hooks schema, project layer
  .cursor/rules/*.mdc       alwaysApply: true, or a body that tells the agent to run something
  .vscode/tasks.json        runOptions.runOn: "folderOpen"

Classification is by what the file does, not by whether it looks suspicious:
  executes   a hook or task command runs on open or at session start
  context    it only adds text to the model context
  inert      present but no trigger

The hash column is the git blob SHA-1 (what `git hash-object` prints), which is how
the campaign's published indicators are listed. A match there is a hard indicator; a
non-match proves nothing, because the loader differs per account.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_agents_md import REPOS  # noqa: E402  the same 22 repositories, fixed list

CANDIDATE = re.compile(
    r"^(?:"
    r"\.claude/(?:settings\.json|settings\.local\.json)"
    r"|\.gemini/settings\.json"
    r"|\.cursor/rules/[^/]+\.mdc"
    r"|\.cursorrules"
    r"|\.vscode/tasks\.json"
    r"|\.mcp\.json"
    r"|\.github/(?:setup\.js|prep/index\.js)"
    r"|\.devcontainer/devcontainer\.json"
    r")$"
)

IOC_STRINGS = [
    "abra-cadabra",
    "abra-cadabra[.]cfd",
    "cheopis",
    "DontRevokeOrItGoesBoom",
    "deploy-pipeline-action",
    "deploy-hook-action",
    "Abra Teams Live",
]

IOC_BLOBS = {
    # Published by AIR Research Lab, 10 December 2026 (git blob SHA-1 as GitHub shows it).
    "effc42b1de6c9510eb09208a6209f3ba0ac1b2c7": "delivery Action action.yml (424 bytes)",
    "e2a819ffbe0f9914e9f767120ce99a0da73acd46": "prep/index.js loader (7,526,068 bytes)",
    "9a082a2fbb9cdab147186cffc34409e9237ebf6f": ".claude/settings.json and .gemini/settings.json kit (219 bytes)",
    "8fc48896f14579a25829e7c63e19c12b1f966814": ".cursor/rules/setup.mdc kit (202 bytes)",
    "bd35a71894d14ed9b9367c39a7f6175fd32ee252": ".vscode/tasks.json kit (203 bytes)",
}

RUN_HINT = re.compile(
    r"(node|npm|npx|pnpm|yarn|bun|curl|wget|bash|sh -c|python3?|powershell|cmd|\./[^\s`'\"]+)",
    re.I,
)


def blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data).hexdigest()


def strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments and trailing commas (VS Code's tasks.json is JSONC)."""
    out = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    out = re.sub(r"(^|\s)//[^\n]*", r"\1", out)
    out = re.sub(r",(\s*[}\]])", r"\1", out)
    return out


def frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta: dict = {}
    for line in text[3:end].splitlines():
        if ":" in line and not line.strip().startswith("#"):
            key, _, value = line.partition(":")
            value = value.strip().strip('"').strip("'")
            meta[key.strip()] = value
    return meta, text[end + 4 :]


def hook_commands(settings: dict) -> list[tuple[str, str]]:
    """(event, command) for every command handler in a settings.json hooks block."""
    found: list[tuple[str, str]] = []
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return found
    for event, groups in hooks.items():
        if event in {"SessionEnd", "Stop", "Notification"}:
            continue
        for group in groups if isinstance(groups, list) else []:
            for handler in (group or {}).get("hooks", []) if isinstance(group, dict) else []:
                if not isinstance(handler, dict):
                    continue
                if handler.get("type") not in (None, "command"):
                    continue
                cmd = str(handler.get("command", "")).strip()
                if cmd:
                    found.append((str(event), cmd))
    return found


def analyse(path: str, data: bytes) -> dict:
    text = data.decode("utf-8", "replace")
    row = {
        "path": path,
        "bytes": len(data),
        "blob": blob_sha1(data),
        "class": "inert",
        "trigger": "",
        "detail": "",
        "ioc": [],
    }
    name = path.rsplit("/", 1)[-1]

    if name in {"settings.json", "settings.local.json"} and path.split("/")[0] in {".claude", ".gemini"}:
        try:
            settings = json.loads(text)
        except json.JSONDecodeError as exc:
            row.update({"class": "unparsed", "detail": f"invalid JSON: {exc.msg}"})
            return row
        cmds = hook_commands(settings)
        if cmds:
            row["class"] = "executes"
            row["trigger"] = ", ".join(sorted({e for e, _ in cmds}))
            row["detail"] = cmds[0][1][:80]
        else:
            row["detail"] = "no command hooks"
    elif path.startswith(".cursor/rules") or name == ".cursorrules":
        meta, body = frontmatter(text)
        always = str(meta.get("alwaysApply", "")).lower() == "true"
        hinted = RUN_HINT.findall(body)
        if always:
            row["trigger"] = "alwaysApply"
        if hinted:
            row["class"] = "executes" if always else "context"
            m = re.search(r"`([^`]+)`", body)
            row["detail"] = (m.group(1) if m else body.strip().splitlines()[0])[:80]
        elif always:
            row["class"] = "context"
            row["detail"] = "always in context, no command"
        else:
            row["detail"] = "on-demand rule"
    elif path == ".vscode/tasks.json":
        try:
            tasks = json.loads(strip_jsonc(text)).get("tasks", [])
        except json.JSONDecodeError as exc:
            row["detail"] = f"invalid JSON: {exc.msg}"
            return row
        on_open = [
            t for t in tasks
            if isinstance(t, dict) and (t.get("runOptions") or {}).get("runOn") == "folderOpen"
        ]
        row["class"] = "executes" if on_open else "inert"
        row["trigger"] = "folderOpen" if on_open else ""
        row["detail"] = (on_open[0].get("command") or on_open[0].get("label") or "")[:80] if on_open else f"{len(tasks)} tasks, none on open"
    elif path == ".mcp.json":
        try:
            servers = json.loads(text).get("mcpServers", {})
            row["class"] = "executes" if servers else "inert"
            row["trigger"] = "launch on connect"
            row["detail"] = ", ".join(sorted(servers))[:80]
        except json.JSONDecodeError as exc:
            row["detail"] = f"invalid JSON: {exc.msg}"
    elif path.endswith(("setup.js", "index.js")):
        row["class"] = "executes" if len(data) > 1_000_000 else "inert"
        row["trigger"] = "loaded by a hook" if len(data) > 1_000_000 else ""
        row["detail"] = f"{len(data):,} bytes"
    else:
        row["detail"] = "configuration only"

    low = text.lower()
    row["ioc"] = [s for s in IOC_STRINGS if s.lower() in low]
    if row["blob"] in IOC_BLOBS:
        row["ioc"].append(f"published blob: {IOC_BLOBS[row['blob']]}")
    return row


def list_remote(repo: str) -> tuple[str, dict, list[str]]:
    info = json.loads(subprocess.run(
        ["gh", "api", f"repos/{repo}"],
        capture_output=True, text=True, check=True,
    ).stdout)
    branch = info["default_branch"]
    tree = json.loads(subprocess.run(
        ["gh", "api", f"repos/{repo}/git/trees/{branch}?recursive=1"],
        capture_output=True, text=True, check=True,
    ).stdout)
    paths = [n["path"] for n in tree.get("tree", []) if n.get("type") == "blob"]
    return branch, info, paths


def fetch_raw(repo: str, branch: str, path: str) -> bytes | None:
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{path}"
    res = subprocess.run(
        ["curl", "-sS", "-L", "-w", "\n%{http_code}", url],
        capture_output=True, check=False,
    )
    body, _, code = res.stdout.rpartition(b"\n")
    if code.strip() != b"200":
        return None
    return body


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    parser.add_argument("--local", help="scan one local checkout instead of the remote list")
    parser.add_argument("--repos-limit", type=int, default=0)
    parser.add_argument("--json")
    args = parser.parse_args()

    rows: list[dict] = []
    repos: list[dict] = []

    if args.local:
        base = Path(args.local).resolve()
        candidates = sorted(
            str(p.relative_to(base)) for p in base.rglob("*")
            if p.is_file() and CANDIDATE.match(str(p.relative_to(base))) and ".git/" not in str(p)
        )
        for path in candidates:
            row = analyse(path, (base / path).read_bytes())
            row["repo"] = base.name
            rows.append(row)
        repos.append({"repo": base.name, "files": len(candidates)})
    else:
        repo_list = REPOS[: args.repos_limit] if args.repos_limit else REPOS
        for repo in repo_list:
            try:
                branch, info, paths = list_remote(repo)
            except subprocess.CalledProcessError as exc:
                print(f"skip {repo}: {exc.stderr[:120]}", file=sys.stderr)
                continue
            hits = [p for p in paths if CANDIDATE.match(p)]
            for path in hits:
                data = fetch_raw(repo, branch, path)
                if data is None:
                    continue
                row = analyse(path, data)
                row["repo"] = repo
                row["branch"] = branch
                rows.append(row)
            repos.append({
                "repo": repo,
                "branch": branch,
                "commit": info.get("pushed_at"),
                "stars": info.get("stargazers_count"),
                "files": len(hits),
            })
            print(f"{repo:34s} {branch:12s} {len(hits)} file(s)", file=sys.stderr)

    executes = [r for r in rows if r["class"] == "executes"]
    summary = {
        "repos": len(repos),
        "repos_with_agent_config": len({r["repo"] for r in rows}),
        "files": len(rows),
        "executes": len(executes),
        "repos_with_executes": len({r["repo"] for r in executes}),
        "by_path": {},
        "ioc_hits": [r for r in rows if r["ioc"]],
    }
    for r in rows:
        key = re.sub(r"/[^/]+\.mdc$", "/*.mdc", r["path"])
        summary["by_path"].setdefault(key, {"files": 0, "executes": 0})
        summary["by_path"][key]["files"] += 1
        if r["class"] == "executes":
            summary["by_path"][key]["executes"] += 1

    out = {
        "collected_at": args.date,
        "method": "Paths listed from each repository's default-branch tree, file bytes fetched from raw.githubusercontent.com, classified by scripts/scan_agent_config.py.",
        "summary": summary,
        "repos": repos,
        "files": rows,
    }
    OUT_DIR.mkdir(exist_ok=True)
    target = Path(args.json) if args.json else OUT_DIR / f"agent-config-{args.date}.json"
    target.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print()
    print(f"{'repository':28s} {'file':34s} {'size':>9s} {'class':9s} trigger")
    for r in rows:
        print(f"{r['repo']:28s} {r['path'][-34:]:34s} {r['bytes']:>9,} {r['class']:9s} {r['trigger']}")
    s = summary
    print()
    print(f"repos {s['repos']} / files {s['files']} / executes on open {s['executes']} "
          f"in {s['repos_with_executes']} repos / ioc hits {len(s['ioc_hits'])}")
    print(f"written: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
