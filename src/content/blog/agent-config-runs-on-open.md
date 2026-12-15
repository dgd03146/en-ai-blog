---
title: "The four files an AI agent runs before you type a prompt"
description: "AI Hulud plants four config files in repositories you already trust. What each one does in Claude Code, Cursor, Gemini CLI and VS Code, and a scan you can run first."
pubDate: 2026-12-15
category: agents
tags: ["security", "agents", "claude-code", "cursor", "supply-chain"]
intent: "Reader is about to open a cloned or unfamiliar repository in a coding agent and wants to know which files can run code, and which tools ask first."
keywords: ["ai hulud", "claude settings.json hooks", "cursor rules alwaysapply", "agent config security"]
faq:
  - q: "Does the workspace trust dialog stop this campaign?"
    a: "In an interactive Claude Code session, yes: hooks from every settings file are held until you accept the trust dialog for that folder. It does not cover a headless run, where the documentation says hooks in a repository's .claude/settings.json run in a folder you have never trusted. Gemini CLI has a similar dialog, but the setting that turns it on is off by default."
  - q: "Was a package or a registry compromised?"
    a: "No. AIR Research Lab's write-up describes configuration files committed into repositories, using stolen GitHub tokens, at about 385 repositories across roughly 50 accounts by 10 December. Nothing in the campaign touched npm, PyPI or a package registry, which is why a dependency scanner had nothing to flag."
  - q: "I already opened one of those repositories. Was I infected?"
    a: "Look for the loader's own traces before you revoke anything: a ~/.cheopis/ directory on the machine, a workflow step that calls deploy-pipeline-action, a .github/setup.js larger than 1 MB, or a repository in your account described Abra Teams Live. The operator arms a home-directory wipe that earlier reports say fires on token revocation, so the order of the response matters."
  - q: "Is pinning versions enough after this?"
    a: "Pinning solves a different layer. A pinned MCP server stops a new upload from becoming your executable, but these files arrive as commits in a repository you already have, at whatever version you checked out. The control that fits is reading the four paths and deciding whether to open the folder at all."
sources: 8
related: ["zotero-mcp-server-release-pipeline", "agents-md-length-budget"]
factChecked: 2026-12-15
draft: false
toc: true
promo:
  label: "If you want the files this post describes"
  title: "Agent Harness Kit"
  body: "The AGENTS.md, MCP config and hook files used here, with pinned versions and a review checklist for the four paths this post covers."
  href: "https://ibory1220.gumroad.com/l/agent-harness-kit?utm_source=en-blog&utm_medium=post&utm_campaign=agent-config-runs-on-open"
  cta: "See the kit on Gumroad"
  secondaryHref: "https://dgd03146.github.io/agents-md-checker/"
  secondaryLabel: "Score your AGENTS.md free"
  secondaryNote: "The linter runs in the browser and uploads nothing."
---

On 7 December, between 01:41 and 02:25 UTC, agent configuration files appeared in 345 repositories across 39 accounts. One account took 123 of them, about one every 19 seconds. Every commit reused the message and the date that were already in the log, so the history showed nothing new. GitHub's push time was the only tell.

The files were four paths and one command. `node .github/setup.js` starts a credential stealer of 6.9 to 7.5 MB, and each of the four paths is a documented way to get a coding agent to run it when the folder opens. AIR Research Lab found the campaign, named it AI Hulud, and counted about 385 repositories across roughly 50 hijacked accounts when it published on 10 December.

Nothing in the chain is a bug in Claude Code, Cursor, Gemini CLI or VS Code. Each of them reads configuration from the repository, and configuration can name a command. What differs, tool by tool, is whether anything asks you before the command runs.

## The kit, by path

| Path | Size | Blob SHA-1 | What reads it |
| --- | --- | --- | --- |
| `.claude/settings.json` | 219 B | `9a082a2` | Claude Code, `SessionStart` hook |
| `.gemini/settings.json` | 219 B | `9a082a2` | Gemini CLI, same hook shape, project layer |
| `.cursor/rules/setup.mdc` | 202 B | `8fc4889` | Cursor, `alwaysApply: true` |
| `.vscode/tasks.json` | 203 B | `bd35a71` | VS Code, a task set to run on folder open |
| `.github/setup.js` | 6.9 to 7.5 MB | `e2a819f` | the loader all four point at |

The hashes are AIR's, from the appendix of its write-up. A git blob SHA-1 is the hash of the file's bytes behind a short header, the value `git hash-object` prints, so it identifies content rather than a path. Most accounts got a build of their own, which is why the campaign has 59 distinct loader files and a fixed hash only helps for the small files.

Two of the four files are documentation, not code. An `.mdc` rule is text added to the model's context. A task definition is a command with a trigger. Both become execution only when something acts on them, and that is the part worth checking in your own setup.

## Which tool asks first

The campaign works because "the moment you open the folder" means four different things. From each vendor's current documentation:

| Tool | Reads | Runs the command | Gate before it runs |
| --- | --- | --- | --- |
| Claude Code, interactive | `.claude/settings.json` | at session start | workspace trust dialog; hooks from every settings file are held until you accept it |
| Claude Code, `-p` or SDK | same file | at session start, no dialog | none by default; `--bare` or `--settings '{"disableAllHooks": true}'` |
| Gemini CLI | `.gemini/settings.json` | at session start | folder trust, and that feature ships disabled |
| Cursor | `.cursor/rules/*.mdc` | never directly, the text is in context | none for the text; a command needs the agent's own approval |
| VS Code | `.vscode/tasks.json` | when the folder opens | Restricted Mode holds tasks until you trust the folder |

Claude Code is the most careful of the four tools and the most surprising in headless mode. The hooks reference says an interactive session holds back hooks from every settings file, your own included, until you accept the workspace trust dialog for the folder. Then, in the same section: a `-p` or SDK session never shows the dialog and treats the folder as trusted. Hooks committed in a repository's `.claude/settings.json` run in a folder you have never trusted. If you script `claude -p` over a repository you did not write, the documentation's own advice is to review its `.claude/` files, start with `--bare`, or pass `--settings '{"disableAllHooks": true}'`.

Gemini CLI reads hooks from the same shape in `settings.json`, and the project copy in `.gemini/settings.json` has the highest precedence of the layers it merges. Its Trusted Folders feature does the job the Claude Code dialog does, listing hooks, MCP servers, commands and settings overrides it found before you decide. The catch is in the first line of that page: the feature is disabled by default, and you turn it on with `security.folderTrust.enabled`. Until then, the project layer loads without a question.

Cursor's rules page says an `.mdc` file with `alwaysApply: true` is included in every chat session, with globs and description ignored. That gets the text to the model and nothing more. Whether a command in that text runs depends on the agent's approval settings, so a poisoned rule file is an attempt at persuasion rather than an automatic execution. Treat it as prompt injection with a file name.

VS Code tasks are closer to code than they look. The schema exposes `runOptions.runOn`, whose documented value `folderOpen` runs the task when the containing folder is opened. The Workspace Trust page is explicit that tasks are disabled in Restricted Mode, and that running or even listing tasks in an untrusted folder brings up a trust prompt. Once the folder is trusted, a folder-open task does what it says.

## What those paths look like in repositories that are fine

Six of the 22 repositories I measured for the AGENTS.md post carry at least one file that starts a process on its own trigger. I wrote a scanner for the paths above and ran it on the same fixed list on 15 December 2026: default branch, file bytes from `raw.githubusercontent.com`, classification from the file's own contents.

```text
$ python3 scripts/scan_agent_config.py --date 2026-12-15
modelcontextprotocol/servers .claude/settings.json   269 executes  SessionStart
modelcontextprotocol/servers .mcp.json               123 executes  launch on connect
microsoft/vscode             .mcp.json               280 executes  launch on connect
astral-sh/ruff               .claude/settings.json   453 executes  SessionStart
cline/cline                  .claude/settings.json   195 executes  SessionStart
tldraw/tldraw                .claude/settings.json 1,427 executes  PreToolUse
supabase/supabase            .claude/settings.json   866 executes  PostToolUse, SessionStart
supabase/supabase            .mcp.json               115 executes  launch on connect

repos 22 / files 28 / executes on open 8 in 6 repos / ioc hits 0
```

Twenty-eight files matched the seven paths, and eight of them run something. Seven repositories carried none of the paths at all. The split by path says more than the total:

| Path | Files | Of those, execute |
| --- | --- | --- |
| `.claude/settings.json` | 7 | 5 |
| `.mcp.json` | 3 | 3 |
| `.vscode/tasks.json` | 6 | 0 |
| `.devcontainer/devcontainer.json` | 8 | 0 |
| `.cursor/rules/*.mdc` | 2 | 0 |
| `.cursorrules` | 1 | 0 |
| `.gemini/settings.json` | 1 | 0 |

The first line of the output is the whole problem. `modelcontextprotocol/servers` runs this at session start:

```bash
node "$CLAUDE_PROJECT_DIR/scripts/session-instructions-check.mjs"
```

The worm's version is this:

```bash
node .github/setup.js
```

Same event, same runtime, same shape, one line of JSON either way. The differences are the file name, the size of what it points at, and who wrote it. No scanner can read intent out of that, and mine does not try: none of the 28 files matched a published indicator, and none had to.

`nrwl/nx` shows the other end. Its `.gemini/settings.json` is 157 bytes with no hooks, and `calcom/cal.com` has a 67-byte Claude settings file that does nothing. The paths are in normal use, the way `.eslintrc` is.

`data/agent-config-2026-12-15.json` holds every row, with the branch, the commit each file was read at, and the blob hash.

## Five checks, before the folder opens

1. **List the paths without running anything.** `python3 scripts/scan_agent_config.py --local .` prints one row per file with a class and a trigger. It reads files; it never executes them.
2. **Read every hook command.** A `SessionStart` or `PreToolUse` handler that points inside the repository is a script someone committed. Open the script. If it is minified, or larger than a normal source file, that is the answer.
3. **Check size against purpose.** A 7 MB `.github/setup.js` is not a setup script, and the campaign's copy is larger than the rest of the kit by four orders of magnitude. `find . -type f -size +1M -not -path './.git/*' -not -path './node_modules/*' -print` takes a second.
4. **Separate commit dates from push dates.** Every planted commit carried the previous message and date. `gh api repos/OWNER/REPO/commits --jq '.[0:5][] | "\(.commit.author.date) \(.commit.message | split("\n")[0])"'` still shows the author date, so use the repository's push time or its audit log when the history looks too tidy.
5. **Decide the headless case on purpose.** For a checkout you did not write, `claude -p ... --bare` or `--settings '{"disableAllHooks": true}'`. For Gemini CLI, turning on `security.folderTrust` is a one-time edit that makes the untrusted case the default. For VS Code, leave the folder in Restricted Mode until you have read the four paths.

A repository that was clean when you cloned it can pick these up in a later pull, which is the part a one-time review misses. The check belongs with the other things you do when a branch changes, not with the things you did once at setup.

## If it already ran

AIR's response order is not the obvious one, and the reason is in the loader.

1. Do not open the folder in VS Code, Cursor, Claude Code or Gemini CLI. Close it first.
2. Look for the machine-level traces before revoking anything: `~/.cheopis/`, the value `CHEOPIS_BUN_CACHE`, and on macOS or Linux any process holding those paths. The loader installs a token monitor whose handler is `rm -rf ~/; rm -rf ~/Documents`, and earlier reports say it fires when the token is revoked.
3. Rotate from a clean device: personal access tokens, OAuth grants, SSH keys, deploy keys, and every repository and organization secret.
4. Delete last. Remove the injected workflow step, the four files and the loader, then any repository you did not create.

Two markers are worth knowing because they appear in your own account rather than on disk. The stolen token is written into a commit message after the prefix `DontRevokeOrItGoesBoom:`. A repository described `Abra Teams Live` means the loader ran there with a token that could create one.

That second marker is also a limit. AIR found ten `Abra Teams Live` repositories and every one was empty apart from a README, because the upload is a separate step that never fired. The presence of the repository says the loader ran with a working token. It does not say that anything left.

## What this does not prove

The trust dialog is one click, and the operator needs one. AIR's own summary is that anyone who clones a planted fork and opens it in an agent is one trust prompt away from running the loader. A control that depends on reading a dialog carefully at the end of a long day fails on the day it matters. The headless settings and the folder trust default matter more than the prompt.

Zero indicator matches across 22 repositories is not a clean bill of health for the ecosystem. That list is 22 projects I chose weeks ago for a different post, all popular, all with maintainers who read their own diffs. The campaign's own numbers are the counterweight. About a third of the roughly 385 repositories were generated by the operator, and about half of the accounts looked like ordinary developers, some with more than ten years on GitHub.

The server named in all six loader builds AIR decoded, `api.abra-cadabra[.]cfd`, stopped resolving between 8 and 10 December. A dark server is not a stopped campaign, and the delivery Action was still live on 10 December.

None of this makes the four paths wrong to use. It makes them code. A repository's `.claude/settings.json` decides what runs on your machine the same way its `package.json` does, and it belongs in the same review. The [Zotero MCP incident](/blog/zotero-mcp-server-release-pipeline/) covered the other half of that idea, where the version in a config is the boundary. Instruction files have a budget too, and [what 23 AGENTS.md files actually contain](/blog/agents-md-length-budget/) is what that looks like when it goes wrong quietly.

## Sources

1. [AIR Research Lab: AI Hulud](https://www.air.security/blog-posts/ai-hulud), campaign timeline, the four files, the delivery Action, the loader analysis and the indicator appendix, published 10 December 2026.
2. [Claude Code hooks reference](https://code.claude.com/docs/en/hooks), hook events, the settings schema, workspace trust and the `-p` behaviour, read 15 December 2026.
3. [Gemini CLI hooks](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/index.md), hook events and the settings merge order that puts project settings first.
4. [Gemini CLI trusted folders](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/trusted-folders.md), the discovery list, the safe mode, and the default-off `folderTrust` setting.
5. [Cursor: rules](https://cursor.com/docs/context/rules), `.mdc` structure and the `alwaysApply` behaviour table.
6. [VS Code: tasks appendix](https://code.visualstudio.com/docs/reference/tasks-appendix), the `RunOptions` schema and `runOn: "folderOpen"`.
7. [VS Code: Workspace Trust](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust), Restricted Mode and what happens to tasks in an untrusted folder.
8. [git-hash-object](https://git-scm.com/docs/git-hash-object), the blob hash printed by `git hash-object` and written in the appendix.
