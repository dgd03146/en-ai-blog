import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

/**
 * The notes collection. The front matter mirrors what scripts/new_post.py
 * writes, so a post can be scaffolded and then edited by hand.
 */
const blog = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
  schema: z.object({
    title: z.string().max(90),
    description: z.string().min(40).max(200),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    category: z.string().default('notes'),
    tags: z.array(z.string()).default([]),
    /** What the reader is looking for (internal note, not rendered) */
    intent: z.string().optional(),
    /** Primary keyword, then secondary ones (internal note) */
    keywords: z.array(z.string()).default([]),
    /** Rendered as FAQPage structured data */
    faq: z
      .array(z.object({ q: z.string(), a: z.string() }))
      .default([]),
    /** Sources section is written in the body; this is the count we promise */
    sources: z.number().int().min(0).default(0),
    /** Related post ids for the "keep reading" block */
    related: z.array(z.string()).default([]),
    /**
     * The single paid link a post may carry, rendered once at the end of the
     * body. Kept in front matter so the link attributes and the disclosure
     * line are never typed by hand inside the prose.
     */
    promo: z
      .object({
        label: z.string().default('If you want the templates'),
        title: z.string(),
        body: z.string(),
        href: z.string().url(),
        cta: z.string(),
        note: z.string().optional(),
        secondaryHref: z.string().url().optional(),
        secondaryLabel: z.string().optional(),
        secondaryNote: z.string().optional(),
      })
      .optional(),
    /** Date the facts were checked against primary sources */
    factChecked: z.coerce.date().optional(),
    draft: z.boolean().default(false),
    toc: z.boolean().default(true),
  }),
});

export const collections = { blog };
