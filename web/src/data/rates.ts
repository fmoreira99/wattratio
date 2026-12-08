export interface RatePreset {
  id: string;
  labelEn: string;
  labelEs: string;
  shortEn: string;
  shortEs: string;
  rate: number;
  symbol: string;
  currency: string;
  decimals: number;
  flag: string;
}

export const RATE_PRESETS: RatePreset[] = [
  {
    id: 'us-avg',
    labelEn: 'US Avg ($0.18)',
    labelEs: 'EE. UU. Prom. ($0.18)',
    shortEn: 'US Avg',
    shortEs: 'EE. UU.',
    rate: 0.18,
    symbol: '$',
    currency: 'USD',
    decimals: 2,
    flag: 'US',
  },
  {
    id: 'us-ca',
    labelEn: 'California ($0.32)',
    labelEs: 'California ($0.32)',
    shortEn: 'California',
    shortEs: 'California',
    rate: 0.32,
    symbol: '$',
    currency: 'USD',
    decimals: 2,
    flag: 'CA',
  },
  {
    id: 'uk',
    labelEn: 'UK (£0.26)',
    labelEs: 'Reino Unido (£0.26)',
    shortEn: 'UK',
    shortEs: 'UK',
    rate: 0.26,
    symbol: '£',
    currency: 'GBP',
    decimals: 2,
    flag: 'UK',
  },
  {
    id: 'es',
    labelEn: 'Spain (€0.25)',
    labelEs: 'España (€0.25)',
    shortEn: 'Spain',
    shortEs: 'España',
    rate: 0.25,
    symbol: '€',
    currency: 'EUR',
    decimals: 2,
    flag: 'ES',
  },
  {
    id: 'mx-basic',
    labelEn: 'Mexico Basic ($2.10 MXN)',
    labelEs: 'México Básico ($2.10 MXN)',
    shortEn: 'MX Basic',
    shortEs: 'MX Básico',
    rate: 2.1,
    symbol: 'MX$',
    currency: 'MXN',
    decimals: 2,
    flag: 'MX',
  },
  {
    id: 'mx-dac',
    labelEn: 'Mexico DAC ($6.50 MXN)',
    labelEs: 'México DAC ($6.50 MXN)',
    shortEn: 'MX DAC',
    shortEs: 'MX DAC',
    rate: 6.5,
    symbol: 'MX$',
    currency: 'MXN',
    decimals: 2,
    flag: 'MX',
  },
  {
    id: 'co',
    labelEn: 'Colombia ($900 COP)',
    labelEs: 'Colombia ($900 COP)',
    shortEn: 'Colombia',
    shortEs: 'Colombia',
    rate: 900,
    symbol: 'COP $',
    currency: 'COP',
    decimals: 0,
    flag: 'CO',
  },
];
