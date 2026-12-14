import type { APIRoute } from 'astro';
import { SITE } from '../consts';

export const GET: APIRoute = ({ site }) => {
  const base = (site?.href ?? SITE.url).replace(/\/$/, '');
  return new Response(`Google AdSense is not configured for this site.\nContact: ${base}/contact/\n`, {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  });
};
