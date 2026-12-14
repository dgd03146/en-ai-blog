/**
 * Site-wide settings. Change here once; every page reads from this file.
 * Environment variables are inlined at build time (they need the PUBLIC_ prefix).
 */
const env = import.meta.env;
/**
 * Vercel exposes the production host to the build without a protocol. Using it
 * keeps canonicals, OGP URLs and llms.txt pointing at the live domain even
 * before PUBLIC_SITE_URL is set in the project's environment.
 */
const vercelHost = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env
  ?.VERCEL_PROJECT_PRODUCTION_URL;
const fallbackUrl = vercelHost ? `https://${vercelHost}` : 'https://applied-agents.example';

export const SITE = {
  name: 'Applied Agents',
  shortName: 'Applied Agents',
  tagline: 'Field notes on AI agents that do real work',
  description:
    'Practical notes on AI coding agents: the instruction files that shape them, the harnesses that keep them honest, and the supply-chain risks that come with both.',
  url: (env.PUBLIC_SITE_URL || fallbackUrl).replace(/\/$/, ''),
  lang: 'en',
  locale: 'en_US',
  author: 'Applied Agents',
  email: env.PUBLIC_CONTACT_EMAIL || '',
  xHandle: env.PUBLIC_X_HANDLE || '',
  github: env.PUBLIC_GITHUB_URL || '',
  startYear: 2026,
} as const;

/** AdSense (no client id means no ad markup is emitted at all) */
export const ADSENSE = {
  client: env.PUBLIC_ADSENSE_CLIENT || '',
  slots: {
    top: env.PUBLIC_ADSENSE_SLOT_TOP || '',
    inArticle: env.PUBLIC_ADSENSE_SLOT_IN_ARTICLE || '',
    bottom: env.PUBLIC_ADSENSE_SLOT_BOTTOM || '',
  },
  get enabled() {
    return Boolean(this.client);
  },
} as const;

export const NAV = [
  { href: '/', label: 'Home' },
  { href: '/blog/', label: 'Notes' },
  { href: '/tags/', label: 'Topics' },
  { href: '/about/', label: 'About' },
] as const;

export const CATEGORY_LABELS: Record<string, string> = {
  agents: 'Agent practice',
  security: 'Supply chain',
  harness: 'Harness',
  tooling: 'Tooling',
  notes: 'Analysis',
};
