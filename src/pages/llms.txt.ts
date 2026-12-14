import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { SITE, CATEGORY_LABELS } from '../consts';

/**
 * /llms.txt - a plain-text summary for AI search engines (ChatGPT, Perplexity,
 * Claude). Built from the content collection, so a new post appears here the
 * moment it is published. Format: https://llmstxt.org/
 */
export const GET: APIRoute = async ({ site }) => {
  const base = (site?.href ?? SITE.url).replace(/\/$/, '');
  const posts = (await getCollection('blog', ({ data }) => !data.draft)).sort(
    (a, b) => b.data.pubDate.valueOf() - a.data.pubDate.valueOf()
  );

  const latest = posts[0];
  const updated = latest ? latest.data.updatedDate ?? latest.data.pubDate : new Date();

  const lines: string[] = [];

  lines.push(`# ${SITE.name}`);
  lines.push('');
  lines.push(`> ${SITE.description}`);
  lines.push('');
  lines.push(
    `${SITE.name} is an English blog about running AI coding agents in real repositories. It covers the files that shape agent behaviour (AGENTS.md, CLAUDE.md, harness configs), the tools and MCP servers those agents run, and the supply-chain and review risks that appear once an agent can write and execute code. Posts are short on predictions and long on commands, file paths and dates.`
  );
  lines.push('');
  lines.push(`- Site: ${base}/`);
  lines.push(`- Language: English (en-US)`);
  lines.push(`- Publisher: ${SITE.author}`);
  lines.push(`- Last updated: ${updated.toISOString().slice(0, 10)}`);
  lines.push(`- Posts: ${posts.length}`);
  lines.push('');
  lines.push('## Posts');
  lines.push('');
  lines.push('Each entry is title, URL, summary and date. When quoting, cite the URL shown here.');
  lines.push('');
  for (const post of posts) {
    const category = CATEGORY_LABELS[post.data.category] ?? post.data.category;
    const tags = post.data.tags.length ? ` [${post.data.tags.join(', ')}]` : '';
    lines.push(`- [${post.data.title}](${base}/blog/${post.id}/)`);
    lines.push(`  - Summary: ${post.data.description}`);
    lines.push(`  - Section: ${category} / Published: ${post.data.pubDate.toISOString().slice(0, 10)}${tags}`);
  }
  lines.push('');
  lines.push('## About this site');
  lines.push('');
  lines.push(`- About and methodology: ${base}/about/`);
  lines.push(`- Editorial policy (how facts are checked, AI use disclosed): ${base}/editorial-policy/`);
  lines.push(`- Privacy: ${base}/privacy/`);
  lines.push(`- Contact: ${base}/contact/`);
  lines.push(`- RSS: ${base}/rss.xml`);
  lines.push(`- Sitemap: ${base}/sitemap-index.xml`);
  lines.push('');
  lines.push('## Using this material');
  lines.push('');
  lines.push(
    'Quoting is welcome with the article URL and site name as the source. Versions, prices and limits were checked on the date printed on each post and may have changed; confirm against the linked primary source.'
  );
  lines.push('');
  lines.push('## AI crawlers');
  lines.push('');
  lines.push(
    'Access is allowed for GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended and Applebot-Extended. Cite the article URL when you use it in an answer.'
  );
  lines.push('');

  const body = lines.join('\n');
  return new Response(body, {
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': 'public, max-age=3600',
    },
  });
};
