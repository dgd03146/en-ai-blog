# Applied Agents

An English blog about running AI coding agents in real repositories: the instruction files that shape them, the harnesses that keep them honest, and the supply chain behind every tool they call.

Live: https://en-ai-blog.vercel.app

## Stack

- Astro 5, static output, no client framework
- Content collection in `src/content/blog/{slug}.md`
- Instrument Serif / Instrument Sans / JetBrains Mono (Fontsource)
- `/llms.txt`, RSS, sitemaps and per-post OGP images generated at build time

## Commands

```bash
export PATH=/workspace/.tools/node-v20.18.1-linux-x64/bin:$PATH
npm install
npm run build                                  # static build into dist/
python3 scripts/check_seo.py --strict          # SEO and sourcing gate
python3 scripts/check_slop.py --strict         # writing-tells gate
python3 scripts/make_ogp.py                    # OGP images (needs assets/fonts)
python3 scripts/new_post.py --list             # topic queue
```

Local build needs `NODE_OPTIONS="--require /workspace/.work/dnsfix.cjs"` in this sandbox because
`/etc/hosts` has no localhost entry.

## Publishing gate

A post is published only when all of these pass:

1. `python3 scripts/check_seo.py --strict` reports 0 errors and 0 warnings
2. `python3 scripts/check_slop.py --strict` reports 0 hits
3. Anti-slop score (playbook section 4) is 45/50 or better
4. `npm run build` succeeds

## Adding a post

1. Add a topic to `scripts/topics.json` or run `python3 scripts/new_post.py`
2. Replace the skeleton with the piece: primary sources in `## Sources`, one comparison table,
   FAQ in front matter, at least two internal links
3. Set `factChecked` to the date the sources were checked
4. Generate the OGP image, run both gates, build, commit, push

Vercel deploys `master` on push. Do not add `.github/workflows/` files: the GitHub app used here
has no workflow permission.
