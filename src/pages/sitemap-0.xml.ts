import type { APIRoute } from 'astro';
import { getAllRoutes, toXml } from '../lib/routes';
import { SITE } from '../consts';

export const prerender = true;

export const GET: APIRoute = async ({ site }) => {
  const routes = await getAllRoutes();
  const base = (site?.href ?? SITE.url).replace(/\/$/, '');
  return new Response(toXml(routes, base), {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });
};
