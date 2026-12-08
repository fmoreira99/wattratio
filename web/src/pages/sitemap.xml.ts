import type { APIRoute } from 'astro';
import { absUrl, ROUTE_PAIRS, type PageKey } from '../config/site';

export const GET: APIRoute = () => {
  const today = new Date().toISOString().split('T')[0];
  const keys = Object.keys(ROUTE_PAIRS) as PageKey[];

  const entries: string[] = [];

  for (const key of keys) {
    const pair = ROUTE_PAIRS[key];
    const enLoc = absUrl(pair.en);
    const esLoc = absUrl(pair.es);
    const priority = pair.priority.toFixed(1);

    for (const loc of [enLoc, esLoc]) {
      entries.push(`  <url>
    <loc>${loc}</loc>
    <lastmod>${today}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>${priority}</priority>
    <xhtml:link rel="alternate" hreflang="en" href="${enLoc}" />
    <xhtml:link rel="alternate" hreflang="es" href="${esLoc}" />
    <xhtml:link rel="alternate" hreflang="x-default" href="${enLoc}" />
  </url>`);
    }
  }

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
${entries.join('\n')}
</urlset>
`;

  return new Response(xml, {
    headers: {
      'Content-Type': 'application/xml; charset=utf-8',
    },
  });
};
