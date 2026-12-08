import type { APIRoute } from 'astro';
import { absUrl } from '../config/site';

export const GET: APIRoute = () => {
  const sitemapUrl = absUrl('/sitemap.xml');
  const body = `User-agent: *
Allow: /

Sitemap: ${sitemapUrl}
`;

  return new Response(body, {
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
    },
  });
};
