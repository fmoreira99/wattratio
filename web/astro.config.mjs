import { defineConfig } from 'astro/config';

const SITE_URL = (process.env.SITE_URL || 'https://fmoreira99.github.io').replace(/\/+$/, '');
const rawBase = process.env.BASE_PATH !== undefined ? process.env.BASE_PATH : '/wattratio';
const BASE_PATH = rawBase === '/' || rawBase === '' ? '/' : '/' + rawBase.replace(/^\/+|\/+$/g, '');

export default defineConfig({
  site: SITE_URL,
  base: BASE_PATH,
  output: 'static',
  trailingSlash: 'always',
  compressHTML: true,
  build: {
    format: 'directory',
    inlineStylesheets: 'auto',
  },
});
