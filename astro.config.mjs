// @ts-check
import { defineConfig } from 'astro/config';
import { loadEnv } from 'vite';

/**
 * The public URL comes from PUBLIC_SITE_URL, so the same build works on a
 * preview domain and a custom one. The fallback is a reserved TLD (.example)
 * on purpose: a build without the variable must never publish wrong canonicals.
 */
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const vercelHost = process.env.VERCEL_PROJECT_PRODUCTION_URL;
  const site =
    env.PUBLIC_SITE_URL || (vercelHost ? `https://${vercelHost}` : 'https://applied-agents.example');

  return {
    site,
    trailingSlash: 'ignore',
    build: {
      inlineStylesheets: 'auto',
      format: 'directory',
    },
    integrations: [],
    markdown: {
      shikiConfig: {
        themes: { light: 'github-light', dark: 'github-dark-dimmed' },
        wrap: true,
      },
    },
    devToolbar: { enabled: false },
  };
});
