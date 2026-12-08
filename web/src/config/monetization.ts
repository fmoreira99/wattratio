import rawConfig from './monetization.json';

export type AmazonRegion = 'us' | 'uk' | 'es' | 'mx';
export type AdProvider = 'none' | 'adsterra' | 'adsense';
export type AdPosition = 'top' | 'mid' | 'bottom';

export interface MonetizationConfig {
  amazonTags: {
    configured: boolean;
    us: string;
    uk: string;
    es: string;
    mx: string;
  };
  adNetwork: {
    provider: AdProvider;
    adsterraBannerScript: string;
    adsenseClientId: string;
    slotIds: Record<AdPosition, string>;
  };
  siteMeta: {
    ga4Id: string;
    gscVerification: string;
    bingVerification: string;
    indexNowKey: string;
  };
}

export const monetization = rawConfig as MonetizationConfig;

export const AMAZON_DOMAINS: Record<AmazonRegion, { domain: string; labelEn: string; labelEs: string }> = {
  us: { domain: 'amazon.com', labelEn: 'Amazon US (.com)', labelEs: 'Amazon EE. UU. (.com)' },
  uk: { domain: 'amazon.co.uk', labelEn: 'Amazon UK (.co.uk)', labelEs: 'Amazon Reino Unido (.co.uk)' },
  es: { domain: 'amazon.es', labelEn: 'Amazon Spain (.es)', labelEs: 'Amazon España (.es)' },
  mx: { domain: 'amazon.com.mx', labelEn: 'Amazon Mexico (.com.mx)', labelEs: 'Amazon México (.com.mx)' },
};

/**
 * Generates a compliant, evergreen Amazon search URL for the selected storefront.
 * Updating tags in src/config/monetization.json updates every link sitewide.
 */
export function buildAmazonSearchUrl(region: AmazonRegion, query: string): string {
  const { domain } = AMAZON_DOMAINS[region];
  const tag = monetization.amazonTags[region];
  const params = new URLSearchParams({ k: query });
  if (tag) {
    params.set('tag', tag);
  }
  return `https://www.${domain}/s?${params.toString()}`;
}

export function isAdSlotActive(position: AdPosition): boolean {
  const { provider, adsterraBannerScript, adsenseClientId, slotIds } = monetization.adNetwork;
  if (provider === 'adsense') {
    return Boolean(adsenseClientId && slotIds[position]);
  }
  if (provider === 'adsterra') {
    return Boolean(adsterraBannerScript || slotIds[position]);
  }
  return false;
}
