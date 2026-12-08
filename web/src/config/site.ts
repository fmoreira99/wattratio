export type Lang = 'en' | 'es';

export const SITE_NAME = 'WattRatio';
export const SITE_URL = (import.meta.env.SITE || 'https://fmoreira99.github.io').replace(/\/+$/, '');

const rawBase = import.meta.env.BASE_URL || '/';
export const BASE_PATH = rawBase === '/' ? '' : '/' + rawBase.replace(/^\/+|\/+$/g, '');

/**
 * Build an internal URL safe for both root deployment (`/`) and subpath deployment (`/wattratio/`).
 */
export function url(path: string): string {
  if (!path || path === '/') {
    return BASE_PATH ? `${BASE_PATH}/` : '/';
  }
  const clean = path.startsWith('/') ? path : `/${path}`;
  const isAsset = /\.[a-zA-Z0-9]+$/.test(clean);
  const normalized = isAsset ? clean : clean.endsWith('/') ? clean : `${clean}/`;
  return `${BASE_PATH}${normalized}`;
}

/**
 * Build an absolute canonical / hreflang / sitemap URL.
 */
export function absUrl(path: string): string {
  return `${SITE_URL}${url(path)}`;
}

export type PageKey =
  | 'home'
  | 'appliance'
  | 'ac'
  | 'powerStation'
  | 'solarBattery'
  | 'gamingPc'
  | 'vampirePower'
  | 'about'
  | 'contact'
  | 'privacy'
  | 'terms'
  | 'affiliate';

export const ROUTE_PAIRS: Record<PageKey, { en: string; es: string; priority: number }> = {
  home: { en: '/en', es: '/es', priority: 1.0 },
  appliance: {
    en: '/en/appliance-electricity-cost-calculator',
    es: '/es/calculadora-consumo-electrico-electrodomesticos',
    priority: 0.9,
  },
  ac: {
    en: '/en/air-conditioner-cost-calculator',
    es: '/es/calculadora-consumo-aire-acondicionado',
    priority: 0.9,
  },
  powerStation: {
    en: '/en/portable-power-station-runtime-calculator',
    es: '/es/calculadora-autonomia-estacion-energia-portatil',
    priority: 0.9,
  },
  solarBattery: {
    en: '/en/solar-battery-sizing-calculator',
    es: '/es/calculadora-paneles-solares-bateria-respaldo',
    priority: 0.9,
  },
  gamingPc: {
    en: '/en/gaming-pc-power-cost-calculator',
    es: '/es/calculadora-consumo-pc-gamer-oficina',
    priority: 0.9,
  },
  vampirePower: {
    en: '/en/vampire-power-waste-calculator',
    es: '/es/calculadora-consumo-fantasma-electricidad',
    priority: 0.9,
  },
  about: { en: '/en/about', es: '/es/acerca-de', priority: 0.5 },
  contact: { en: '/en/contact', es: '/es/contacto', priority: 0.4 },
  privacy: { en: '/en/privacy-policy', es: '/es/politica-de-privacidad', priority: 0.3 },
  terms: { en: '/en/terms', es: '/es/terminos', priority: 0.3 },
  affiliate: { en: '/en/affiliate-disclosure', es: '/es/divulgacion-de-afiliados', priority: 0.4 },
};

export const CALCULATOR_KEYS: PageKey[] = [
  'appliance',
  'ac',
  'powerStation',
  'solarBattery',
  'gamingPc',
  'vampirePower',
];

export const LEGAL_KEYS: PageKey[] = ['about', 'contact', 'privacy', 'terms', 'affiliate'];

export function getPagePath(key: PageKey, lang: Lang): string {
  return ROUTE_PAIRS[key][lang];
}

export function getAlternatePath(key: PageKey, lang: Lang): string {
  return ROUTE_PAIRS[key][lang === 'en' ? 'es' : 'en'];
}

export const DISCLOSURES = {
  en: 'As an Amazon Associate I earn from qualifying purchases.',
  es: 'En calidad de Afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplen los requisitos aplicables.',
};
