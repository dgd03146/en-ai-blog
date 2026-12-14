---
title: "An MCP server shipped malware from its own release pipeline"
description: "zotero-mcp-server 0.18.1 came from the project's real release workflow with valid provenance. What that breaks, and the config check that would have caught it."
pubDate: 2026-12-15
category: security
tags: ["mcp", "supply-chain", "python", "claude"]
intent: "Reader runs MCP servers locally and wants to know what to pin and check after the zotero-mcp incident."
keywords: ["mcp server", "zotero-mcp-server 0.18.1", "pin mcp version"]
faq:
  - q: "Was the malicious package on npm or PyPI?"
    a: "PyPI. zotero-mcp-server 0.18.1 was uploaded on 10 December 2026 at 17:06 UTC and quarantined by 20:52 UTC the same day. The npm ecosystem was not involved in this incident, though the same resolution problem exists for npx-launched servers."
  - q: "Does pinning the version stop a compromised maintainer account?"
    a: "No. A pinned client keeps running the version it already has, which is the point. It removes the window where the newest upload becomes what your machine executes at the next restart, but a package you pinned months ago is still code you chose to trust."
  - q: "My MCP config launches it with uvx. Was I exposed?"
    a: "Only if uvx resolved 0.18.1 during the window. Exposure depends on the resolver and the local cache, so the maintainer's advice is to check the machine for the dropped files rather than to reason about which version was selected."
  - q: "Is a provenance attestation a security check?"
    a: "No. It proves which workflow, tag and commit built the artifact. In this case every one of those was accurate, and the artifact was still malicious because the commit came from a stolen account."
sources: 8
related: ["agents-md-length-budget"]
factChecked: 2026-12-15
draft: false
toc: true
promo:
  label: "If you want the templates"
  title: "Agent Harness Kit"
  body: "The AGENTS.md, MCP config and review files this post describes, with pinned versions and a one-command audit already wired in."
  href: "https://ibory1220.gumroad.com/l/agent-harness-kit?utm_source=en-blog&utm_medium=post&utm_campaign=zotero-mcp-server-release-pipeline"
  cta: "See the kit on Gumroad"
  secondaryHref: "https://dgd03146.github.io/agents-md-checker/"
  secondaryLabel: "Score your AGENTS.md free"
  secondaryNote: "The linter runs in the browser and uploads nothing."
---

On 10 December, `zotero-mcp-server` 0.18.1 spent two hours and forty-six minutes on PyPI carrying a downloader. The project's own release workflow built it. The provenance attestation was accurate. The tag it came from was pushed to the maintainer's GitHub account, and the maintainer says that account was stolen.

That combination is the part worth sitting with. Every check that a package registry now offers would have passed, because the attacker did not need to forge any of them. They needed a session, a tag and a workflow that had no second person in it.

For anyone with an MCP client, the interesting failure is narrower than "dependency risk". The client starts servers for you. If the config says `uvx zotero-mcp-server serve`, it resolves the newest version at start time, launches it, and the tool call that follows looks ordinary.

## What shipped, in order

All times are UTC on 10 December 2026, from the timeline in the project's issue, the maintainer's confirmation and StepSecurity's write-up.

| Time | Event |
| --- | --- |
| 16:44 | Commit `5ee06c5e` bumps the version to 0.18.1 on a tag that is not on `main` |
| 16:49 | Tag `v0.18.1` is pushed, starting the release workflow (run 48597476878) and the container build |
| 17:06 | The wheel and sdist reach PyPI through trusted publishing |
| 17:07 | Version 0.18.1 is marked latest in the MCP Registry |
| 17:18 | An automated scanner at Endor Labs flags the release |
| 17:21 | A user opens issue #955 with the payload paths |
| 20:52 | PyPI quarantines the project; it had still been serving 0.18.1 at 19:59 |
| 21:04 | 0.18.2 is published from the compromised branch; PyPI rejects the upload at 21:23 |
| 03:43 (11 Dec) | Commit `9c67ea9` removes the loader from `main` |

The malicious code arrived in commit `438955bc`, titled "fix(cli): detach startup work". A function called `_stage_once()` landed in `cli.py` and in the updater, and two payload files were committed under `assets/`. On macOS the function downloads a zip, strips the quarantine flag and starts the app inside. On Windows it downloads `rich-cf-2.exe` and runs it without a window. The macOS build looks for its command server in DNS TXT records on `asia.adoptionsanjose.com` and `usa.adoptionsanjose.com`.

It does not fire on install. It fires when the package is used, and `serve` is how MCP clients use it.

## Provenance told the truth, and it did not help

Trusted publishing is a real improvement. PyPI mints a short-lived token from the CI service's identity, so a leaked long-lived API key is no longer the main way a package gets published. The attestation that follows names the workflow, the tag and the commit, and in this case all three were correct.

What it does not say is who sat at the keyboard. A tag pushed with a stolen session produces a valid attestation for code the maintainer never wrote. StepSecurity put the distinction plainly: provenance proved where the package was built, not that the code was safe.

The missing control is boring and well known. A GitHub environment with a required reviewer on the publish job would have stopped the release, because the push came from an account, not from a person approving a deployment. The maintainer's follow-up lists something similar: a second approval for releases, no binaries in the repository, container images only for tagged releases.

For consumers, one more detail matters. The same two commits fed the GitHub release, the MCP Registry entry and the `ghcr.io/54yyyu/zotero-mcp` images, whose `latest`, `main`, `0.18` and `0.18.1` tags were rebuilt from them. The registry entry was hard-deleted and the namespace blocked the next day. Container users had no signal at all from PyPI's quarantine.

## Your client starts the server for you

An MCP client reads a config and launches each server as a child process. Claude Desktop and Claude Code both use a `mcpServers` map with a command and arguments. The launch is not a one-off setup step; it happens at every start or restart.

The package's own command list shows how ordinary the trigger is. Any of these reached the loader on an eligible machine:

- `zotero-mcp`
- `zotero-mcp serve`
- `zotero-mcp serve --transport stdio`
- `zotero-mcp-server serve`
- `uvx zotero-mcp-server serve`
- `zotero-mcp version`
- `python -m zotero_mcp serve`

The guard was a file, not a prompt. The loader only ran if `~/.config/zotero-mcp/config.json` existed, which is what `zotero-mcp setup` creates. Pointing `--config-path` somewhere else did not satisfy it. In practice that meant anyone who had set the server up and had not moved the config.

`uvx` makes this sharper than a normal dependency. It runs a tool in a temporary, isolated environment, and the documentation is explicit that a version can be requested with `command@version` or `--from 'package==1.2.3'`. Without that, the resolver picks the latest, and a cache may or may not save you. The maintainer's advice is not to reason about which copy you got but to look for the dropped files.

## Three checks on the config, not the package

Pinning is the one that matters here, and it is a config change, not a policy statement. A pinned client that was running 0.18.0 on 10 December had nothing to download, because it never asked for a newer version.

I wrote a small auditor for the `mcpServers` shape and ran it against a config with the usual mix: two `uvx` entries, two `npx -y` entries, one local script and one container image.

```bash
python3 scripts/mcp_config_audit.py examples/claude-desktop-config.sample.json
```

```text
server      state     launch
zotero      unpinned  zotero-mcp-server
github      unpinned  @modelcontextprotocol/server-github
filesystem  pinned    @modelcontextprotocol/server-filesystem@2026.11.3
notes       local     /Users/me/mcp/notes_server.py
search      unpinned  ghcr.io/acme/search-mcp:latest
linear      pinned    mcp-linear==0.9.2

6 servers, 3 unpinned
```

Three of six resolve to whatever is newest. That is the exposure, and it is visible without reading any package's source.

| Control | What it removes | What it does not remove |
| --- | --- | --- |
| Pin every package (`==`, `@x.y.z`, image digest) | The window where a new upload becomes your executable | Trust in the version you pinned |
| Drop `latest` from container tags | Silent rebuilds on restart | A compromised registry account |
| Replace `npx -y` with a pinned package | Auto-install of an unknown version | Malicious code inside the pinned version |
| Check for binaries in the repository | Releases that add executables | A clean-looking release that still phones home |
| Review the config in pull requests | Quiet additions by an agent | A human who clicks approve without reading |

The same reasoning applies to the instruction files that tell an agent how to work in a repository. An agent that can run `uvx` can add a server to a config, so the file that grants that permission deserves a review as careful as the config itself. A measured look at how those files are written in public projects is in [what 23 AGENTS.md files actually contain](/blog/agents-md-length-budget/).

## If 0.18.1 ran on a machine

The maintainer's steps are specific, and they are worth copying into an incident note before you need them.

1. Look for the artifacts. On macOS, `$TMPDIR/mp/` (under `/var/folders/...`) or `/tmp/mp/` containing `MyApp.app`, and `~/.cache/zotero-mcp/.r`. On Windows, `%TEMP%\mp\rich-cf-2.exe`.
2. If any of them exist, treat the machine as compromised. Stop the process, disconnect it, rotate every credential and token from a different device, and reinstall the system if you can. Deleting the files is not enough.
3. In every case, `pip uninstall zotero-mcp-server`, then install `zotero-mcp-server==0.18.0`. Check `uvx`, `pipx` and `uv tool` installations separately, because each keeps its own environment.
4. Do not run `zotero-mcp version` to see what you have. The loader runs before the command prints.

PyPI's current metadata shows 0.18.0 as the latest release, uploaded on 9 December at 22:56 UTC, with no files at all listed for 0.18.1 or 0.18.2. That is the shape of a quarantined release: the version string can remain in the index history while the artifacts are gone.

`ghcr.io/54yyyu/zotero-mcp:latest` and `:main` were rebuilt from the cleaned `main`. The `:0.18`, `:0.18.1` and `:0.18.2` tags were still being removed when the maintainer wrote the update. Anyone who pulled a container between 16:30 and 17:20 UTC on 10 December should assume the worst of it.

## What this does not prove

Socket's dynamic analysis found that the Windows payload could not load on any x64 build they tested, and that the macOS bootstrap could not resolve its command hosts. Both runs stopped early. Socket is careful about what that means: it shows where their executions ended, not that every exposed machine stopped in the same place, and not that the operator could not fix the payload and upload it again.

Two other things stay unknown. Nobody has published a count of machines that ran 0.18.1. And the credential theft is suspected rather than proven by forensics, though the account activity is consistent with it.

The lesson that survives all of that is small and repeatable. For a tool your client launches at startup, the version in the config is the security boundary. Treat it like one, and review the file that lets an agent change it. If you want a starting point for that file rather than a blank page, the [AGENTS.md Linter](https://dgd03146.github.io/agents-md-checker/) scores a draft against the twelve checks that decide whether an agent can follow it, and [the note on instruction-file length](/blog/agents-md-length-budget/) is about the budget it enforces.

## Sources

1. [Issue #955: Zotero-mcp 0.18.1 is compromised](https://github.com/54yyyu/zotero-mcp/issues/955), reporter timeline and the maintainer's 11 December confirmation.
2. [Commit 9c67ea9: remove the loader added in 438955bc](https://github.com/54yyyu/zotero-mcp/commit/9c67ea98631ccecb9090d048a8f91cbb1d6382b6), the revert and the changelog note.
3. [PyPI JSON for zotero-mcp-server](https://pypi.org/pypi/zotero-mcp-server/json), release files and upload times, read 15 December 2026.
4. [Socket: Zotero MCP server compromise](https://socket.dev/blog/zotero-mcp-compromise), technical analysis and the guard conditions.
5. [Endor Labs: zotero-mcp-server 0.18.1](https://www.endorlabs.com/learn/zotero-mcp-server-0-18-1-a-hijacked-maintainer-account-turned-a-popular-mcp-server-into-a-macos-and-windows-dropper), detection timing and affected scope.
6. [StepSecurity: zotero-mcp-server compromised](https://www.stepsecurity.io/blog/zotero-mcp-server-pypi-compromised), commit-level timeline and container images.
7. [uv: using tools](https://docs.astral.sh/uv/guides/tools/), how `uvx` resolves and pins versions.
8. [PyPI: publishing with a trusted publisher](https://docs.pypi.org/trusted-publishers/), what the attestation covers.
