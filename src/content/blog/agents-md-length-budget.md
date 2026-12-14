---
title: "What 23 AGENTS.md files in public repos actually contain"
description: "22 repositories, 23 files, a median of 2,199 tokens. Prohibitions outnumber instructions six to one, and a quarter of the files never say how to run a test."
pubDate: 2026-12-15
category: notes
tags: ["agents-md", "codex", "measurement", "writing"]
intent: "Reader wants to know whether their AGENTS.md is normal, too long, or missing the parts an agent needs."
keywords: ["agents.md length", "agents.md examples", "agents.md token budget"]
faq:
  - q: "How long should an AGENTS.md be?"
    a: "In this sample the median is 136 lines and 2,199 tokens. Codex stops reading at 32 KiB by default, which is about 7,500 tokens at the density these files show, so a file under 150 lines fits with room to spare."
  - q: "Do I need a code block in AGENTS.md?"
    a: "No, but eight of the 23 files here have none, and five never name a test command. A file that only states preferences leaves the agent to guess how to verify its work."
  - q: "Does a nested AGENTS.md replace the root one?"
    a: "For Codex, the files are concatenated from the root down to the working directory, and the closer file appears later, so it wins on conflict. Codex reads at most one file per directory and stops at the byte cap."
  - q: "Is a bigger file worse?"
    a: "Not by itself. Length costs context and attention, and the longest file here passes the default cap. The risk is duplication and procedures that belong in docs, which the agent may follow twice or not at all."
sources: 6
related: ["zotero-mcp-server-release-pipeline"]
factChecked: 2026-12-15
draft: false
toc: true
promo:
  label: "If you want the templates"
  title: "Agent Harness Kit"
  body: "The AGENTS.md layout this post argues for, with the verification commands and the twelve checks already filled in, plus the config files it refers to."
  href: "https://ibory1220.gumroad.com/l/agent-harness-kit?utm_source=en-blog&utm_medium=post&utm_campaign=agents-md-length-budget"
  cta: "See the kit on Gumroad"
---

The median AGENTS.md in this sample is 136 lines, 1,317 words and 2,199 tokens. The largest is 849 lines and 13,770 tokens, and its single longest section runs to 1,882 words. The smallest is seven lines, and it is a pointer rather than a rule set.

The more useful number is the ratio. Across the 23 files, "never" and "do not" appear 297 times, and "must" 48 times. Instruction files are written mostly as lists of things not to do.

That is not a moral failing. Prohibitions are memorable, and a bad action is easier to name than a good procedure. But an agent needs the second thing more: the command that tells it whether the change worked.

## What was measured

I fixed a list of 22 public repositories. On 15 December 2026 I fetched each root `AGENTS.md` and `.github/AGENTS.md` from the default branch and measured it with a script kept in the repository that publishes this post. Token counts use the `o200k_base` tokenizer, which is one tokenizer among several; another one will land within a few percent, and the ranking will not move.

The list is biased on purpose. These are repositories with a lot of contributors and a public reputation for engineering discipline, which makes them the best case for the format, not the average case.

| Repository | Stars | Lines | Tokens | Test named | Lint named |
| --- | --- | --- | --- | --- | --- |
| sst/opencode | 233,070 | 232 | 4,487 | yes | yes |
| microsoft/vscode | 195,594 | 7 | 96 | no | no |
| vercel/next.js | 144,024 | 535 | 7,334 | yes | yes |
| vercel/next.js (.github) | 144,024 | 78 | 765 | no | no |
| browser-use/browser-use | 123,471 | 50 | 796 | yes | yes |
| supabase/supabase | 115,975 | 72 | 1,403 | yes | yes |
| All-Hands-AI/OpenHands | 95,550 | 136 | 2,318 | yes | yes |
| astral-sh/uv | 93,235 | 55 | 934 | yes | no |
| modelcontextprotocol/servers | 92,866 | 849 | 13,770 | yes | yes |
| storybookjs/storybook | 91,947 | 51 | 875 | no | yes |
| sveltejs/svelte | 90,170 | 53 | 1,022 | yes | yes |
| cline/cline | 72,253 | 34 | 1,446 | yes | no |
| withastro/astro | 64,605 | 173 | 2,264 | yes | yes |
| block/goose | 57,669 | 132 | 1,431 | yes | yes |
| astral-sh/ruff | 51,907 | 248 | 4,478 | yes | yes |
| tldraw/tldraw | 51,858 | 228 | 3,176 | yes | yes |
| calcom/cal.com | 50,838 | 244 | 2,199 | yes | yes |
| TanStack/query | 50,724 | 78 | 823 | no | no |
| pnpm/pnpm | 37,266 | 414 | 6,719 | yes | yes |
| charmbracelet/crush | 29,693 | 249 | 2,795 | yes | no |
| nrwl/nx | 29,497 | 243 | 2,206 | yes | yes |
| biomejs/biome | 26,377 | 87 | 1,123 | no | no |
| oxc-project/oxc | 23,854 | 344 | 3,612 | yes | yes |

Star counts were read from the GitHub API on the same day. The full numbers, including byte sizes, code blocks, duplicate lines and per-file counts of "must", "never" and "do not", are in `data/agents-md-2026-12-15.json` in the same repository, and `scripts/measure_agents_md.py` regenerates them.

## The middle is modest, the tail is not

Four files run past 300 lines: the MCP servers repository at 849, next.js at 535, pnpm at 414 and oxc at 344. Five sit under 55 lines. Apart from the seven-line pointer file, the floor is around 50 lines, and the right tail keeps going. That matches how people write these files: the first version is a page, and every incident adds a paragraph.

The 849-line file is the one to study, because it is the one that hits a hard limit. Codex concatenates the instruction chain and stops adding files once the combined size reaches `project_doc_max_bytes`, which defaults to 32 KiB. At the density of this sample, 32 KiB is about 7,500 tokens. The MCP servers file is 57,952 bytes and 13,770 tokens, so a default Codex install cannot read it in full: the chain stops at 32 KiB, and anything past that point is a rule the agent never sees. Which rules land past it depends on the order they were written.

That is a quiet failure mode: the file looks comprehensive in review, and the agent silently receives a prefix. Anyone maintaining a file past a few hundred lines should raise the limit deliberately or split the content into nested files that sit closer to the code they govern.

## The missing half: commands

Eight of the 23 files contain no fenced code block. Five never name a test command, seven never name a lint command, and 15 name both. Those 15 are the ones an agent can actually verify against.

The gap matters because of how these files are used. The AGENTS.md project calls the file a README for agents and says an agent will run the checks you list and fix failures before finishing. Codex's own documentation recommends putting build and test commands in it. A file that describes style preferences but never says `pnpm test` hands the agent a task with no finish line.

Two files show the split cleanly. `astral-sh/uv` is 55 lines with no H2 headings and no code block, and it still names the test command; the file reads like a note passed between colleagues. `biomejs/biome` is 87 lines with ten headings and no code block, and names neither test nor lint. The structured file is the easier one to read and the less useful one to execute.

Structure is not a substitute for a command. Two files have no H2 at all, and the shortest, the seven-line VS Code file, is honest about its job: it points at other documents instead of restating them. That is a legitimate design, and it is different from a 200-line file with no way to check the work.

## Prohibitions outnumber instructions six to one

Totals across the sample: 122 "never", 175 "do not" or "don't", 50 "always", and 48 "must". Seven files use "must" more than "never", but none leans on it: the widest margin is six mentions against two, in the OpenHands file.

There is a good reason for the imbalance. A rule that names a forbidden action is testable in review: either the diff touches `dist/` or it does not. "Be careful with migrations" is not. The strongest files in the sample pair the prohibition with the safe path. That is also the pattern OpenAI recommends for code review rules: name the behaviour to flag, then the exception that makes it acceptable.

The weaker pattern is a prohibition with no scope. "Never commit secrets" in a 500-line file gives the agent no way to tell whether writing a `.env.example` counts. A path or a threshold fixes it: never write to `.env`, always add new variables to `.env.example`.

## A budget that fits

Length alone does not decide whether a file works, so the numbers suggest a shape rather than a word count.

Keep the root file near 150 lines. Median here is 136, and 150 lines lands around 2,400 tokens, well inside Codex's default cap and small enough to reread on every task. Put procedures that run once per quarter in `docs/`, and let the root file point at them by path. Use nested files for subprojects, since both the AGENTS.md project and Codex document the nearest file as the one that applies, and Codex reads at most one file per directory.

An instruction file grants less power than the MCP config beside it. [The zotero-mcp-server incident](/blog/zotero-mcp-server-release-pipeline/) is what an unpinned entry in that config cost.

Duplicate content is the other cost. Four files in the sample repeat a line of 40 characters or more, which is usually a section that was copied during a merge. It is harmless once and corrosive over a year, because the two copies drift and the agent has no way to know which one is current. A single source of truth with the other files linking to it is the version that survives.

## Check the file you have

The free [AGENTS.md Linter](https://dgd03146.github.io/agents-md-checker/) scores a pasted file out of 100 across 12 checks. Four of them map to the gaps above: runnable verification commands, forbidden actions named explicitly, the context budget, and disagreement between `AGENTS.md` and `CLAUDE.md`. It runs in the browser and uploads nothing.

The measurement in this post is reproducible with two commands:

```bash
python3 scripts/measure_agents_md.py --date 2026-12-15
python3 scripts/mcp_config_audit.py examples/claude-desktop-config.sample.json
```

The second one is from the note on [how an MCP server shipped malware from its own release pipeline](/blog/zotero-mcp-server-release-pipeline/). Both files are small on purpose: a check you can run in a few seconds is a check that survives a busy week. That is also the argument for keeping the instructions short enough to read in the same few seconds.

## Sources

1. [AGENTS.md](https://agents.md/), the format description, the 60,000-project figure, the nested-file precedence rule and the 88-file example.
2. [Custom instructions with AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), Codex discovery order, `project_doc_max_bytes` default of 32 KiB and the merge rule.
3. [Codex base instructions, AGENTS.md spec](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md), how scoped files apply to touched files.
4. [GitHub REST API: repositories](https://docs.github.com/en/rest/repos/repos), source of the default branch and star counts.
5. [tiktoken](https://github.com/openai/tiktoken), the `o200k_base` tokenizer used for the counts.
6. [The dataset and script](https://github.com/dgd03146/en-ai-blog/tree/main/data), `agents-md-2026-12-15.json` and `scripts/measure_agents_md.py`.
