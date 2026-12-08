#!/usr/bin/env node
/**
 * WattRatio IndexNow Pinger (Bing, Yandex, Seznam, Naver)
 *
 * Usage:
 *   1. Generate a hex key (32+ chars), save it to:
 *      - src/config/monetization.json -> siteMeta.indexNowKey
 *      - public/<indexNowKey>.txt containing the exact key string
 *   2. Deploy the site so https://<host><basePath>/<key>.txt is reachable.
 *   3. Run:
 *      SITE_URL=https://wattratio.com BASE_PATH=/ node scripts/ping-indexnow.mjs
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');

const configPath = path.join(rootDir, 'src', 'config', 'monetization.json');
const config = JSON.parse(fs.readFileSync(configPath, 'utf-8'));

const indexNowKey = process.env.INDEXNOW_KEY || config?.siteMeta?.indexNowKey || '';
const siteUrl = (process.env.SITE_URL || 'https://fmoreira99.github.io').replace(/\/+$/, '');
const rawBase = process.env.BASE_PATH !== undefined ? process.env.BASE_PATH : '/wattratio';
const basePath = rawBase === '/' || rawBase === '' ? '' : '/' + rawBase.replace(/^\/+|\/+$/g, '');

if (!indexNowKey) {
  console.error(
    'IndexNow key is not configured. Set siteMeta.indexNowKey in src/config/monetization.json (or pass INDEXNOW_KEY env var) and place public/<key>.txt before running.'
  );
  process.exit(1);
}

const sitemapPath = path.join(rootDir, 'dist', 'sitemap.xml');
let urlList = [];

if (fs.existsSync(sitemapPath)) {
  const xml = fs.readFileSync(sitemapPath, 'utf-8');
  const matches = [...xml.matchAll(/<loc>(.*?)<\/loc>/g)];
  urlList = [...new Set(matches.map((m) => m[1].trim()))];
} else {
  console.warn('dist/sitemap.xml not found; run "npm run build" first to collect all URLs automatically.');
  urlList = [`${siteUrl}${basePath}/en/`, `${siteUrl}${basePath}/es/`];
}

const parsed = new URL(siteUrl);
const payload = {
  host: parsed.host,
  key: indexNowKey,
  keyLocation: `${siteUrl}${basePath}/${indexNowKey}.txt`,
  urlList,
};

console.log(`Submitting ${urlList.length} URLs to IndexNow for host ${payload.host}...`);

const response = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify(payload),
});

console.log(`IndexNow response: HTTP ${response.status} ${response.statusText}`);
if (!response.ok) {
  const text = await response.text();
  console.error(text);
  process.exit(1);
}
console.log('IndexNow submission accepted.');
