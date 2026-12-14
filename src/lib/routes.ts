import { getCollection } from 'astro:content';
import { tagSlug } from './format';

export interface RouteEntry {
  path: string;
  lastmod?: Date;
  changefreq?: 'daily' | 'weekly' | 'monthly' | 'yearly';
  priority?: number;
}

/** Every URL in the sitemap. sitemap-index and sitemap-0 are built from this list. */
export async function getAllRoutes(): Promise<RouteEntry[]> {
  const posts = (await getCollection('blog', ({ data }) => !data.draft)).sort(
    (a, b) => b.data.pubDate.valueOf() - a.data.pubDate.valueOf()
  );

  const tags = new Set<string>();
  for (const post of posts) for (const tag of post.data.tags) tags.add(tag);

  const staticRoutes: RouteEntry[] = [
    { path: '/', changefreq: 'daily', priority: 1.0 },
    { path: '/blog/', changefreq: 'daily', priority: 0.9 },
    { path: '/tags/', changefreq: 'weekly', priority: 0.6 },
    { path: '/about/', changefreq: 'yearly', priority: 0.4 },
    { path: '/contact/', changefreq: 'yearly', priority: 0.3 },
    { path: '/privacy/', changefreq: 'yearly', priority: 0.2 },
    { path: '/editorial-policy/', changefreq: 'yearly', priority: 0.3 },
  ];

  const postRoutes: RouteEntry[] = posts.map((post) => ({
    path: `/blog/${post.id}/`,
    lastmod: post.data.updatedDate ?? post.data.pubDate,
    changefreq: 'monthly',
    priority: 0.8,
  }));

  const tagRoutes: RouteEntry[] = [...tags].map((tag) => ({
    path: `/tags/${tagSlug(tag)}/`,
    changefreq: 'weekly',
    priority: 0.5,
  }));

  return [...staticRoutes, ...postRoutes, ...tagRoutes];
}

export function toXml(routes: RouteEntry[], site: string): string {
  const base = site.replace(/\/$/, '');
  const urls = routes
    .map((route) => {
      const loc = `${base}${encodeURI(route.path)}`;
      const parts = [`    <loc>${escapeXml(loc)}</loc>`];
      if (route.lastmod) parts.push(`    <lastmod>${route.lastmod.toISOString().slice(0, 10)}</lastmod>`);
      if (route.changefreq) parts.push(`    <changefreq>${route.changefreq}</changefreq>`);
      if (route.priority !== undefined) parts.push(`    <priority>${route.priority.toFixed(1)}</priority>`);
      return `  <url>\n${parts.join('\n')}\n  </url>`;
    })
    .join('\n');

  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>
`;
}

function escapeXml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}
