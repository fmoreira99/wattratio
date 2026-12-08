import type { Lang, PageKey } from '../config/site';

export type LegalKey = Extract<PageKey, 'about' | 'contact' | 'privacy' | 'terms' | 'affiliate'>;

export interface LegalSection {
  heading: string;
  paragraphs: string[];
  bullets?: string[];
}

export interface LegalPageContent {
  title: string;
  metaTitle: string;
  metaDescription: string;
  updated: string;
  intro: string;
  sections: LegalSection[];
}

export const LEGAL_PAGES: Record<Lang, Record<LegalKey, LegalPageContent>> = {
  en: {
    about: {
      title: 'About WattRatio',
      metaTitle: 'About WattRatio — Real-World Energy & Electricity Calculators',
      metaDescription:
        'Learn how WattRatio models real inverter efficiency, compressor duty cycles, PSU conversion loss, and regional tariffs to deliver honest electricity estimates.',
      updated: 'Updated December 2026',
      intro:
        'WattRatio Energy Lab is an independent bilingual engineering toolkit designed to replace oversimplified "Watts × Hours" electricity estimators with transparent, real-world math.',
      sections: [
        {
          heading: 'Why We Built WattRatio',
          paragraphs: [
            'Most online power calculators treat every appliance like a flat resistive light bulb. They ignore AC inverter conversion loss (85%) and idle self-consumption (15–25W) on portable power stations, overlook compressor duty cycles in air conditioners and refrigerators, omit 80+ PSU wall-draw overhead on gaming PCs, and assume every visitor pays a single US utility rate.',
            'WattRatio fixes those blind spots. Every calculator in our suite runs 100% locally in your browser with instant updates, transparent engineering formulas, and one-click regional rate presets covering the United States, California, the United Kingdom, Spain, Mexico (CFE Basic and DAC), and Colombia—plus full custom currency support.',
          ],
        },
        {
          heading: 'Editorial & Engineering Methodology',
          paragraphs: [
            'Our default presets are grounded in measured residential utility data, ENERGY STAR appliance benchmarks, IEEE power-factor ranges, manufacturer LiFePO4/AGM depth-of-discharge curves, and 80 Plus PSU efficiency certifications.',
          ],
          bullets: [
            'Transparent formulas printed directly beneath every calculator so you can verify every assumption.',
            'No gated paywalls, no account registration, and zero server-side tracking of your utility inputs.',
            'Full English and Spanish parity built for households across North America, Europe, and Latin America.',
          ],
        },
        {
          heading: 'How WattRatio Stays Free',
          paragraphs: [
            'To keep our calculators completely free and fast without pop-ups or paywalls, WattRatio participates in the Amazon Services LLC Associates Program and may display clearly separated advertising slots. Affiliate links never increase the price you pay and never dictate our engineering formulas.',
          ],
        },
      ],
    },
    contact: {
      title: 'Contact WattRatio',
      metaTitle: 'Contact WattRatio — Questions, Corrections & Feedback',
      metaDescription:
        'Get in touch with the WattRatio team for formula suggestions, regional electricity tariff updates, bug reports, or partnership inquiries.',
      updated: 'Updated December 2026',
      intro:
        'Spotted a regional electricity rate update, want to suggest a new power calculator, or have a question about our methodology? We welcome technical feedback and reader suggestions.',
      sections: [
        {
          heading: 'Direct Email Contact',
          paragraphs: [
            'For general inquiries, formula feedback, corrections, or compliance notices, email us directly at contact@wattratio.com. We review messages regularly and prioritize bug reports and tariff accuracy updates.',
          ],
        },
        {
          heading: 'What to Include for Faster Help',
          paragraphs: [
            'If you are reporting an unexpected calculation result or proposing a new preset, sharing a few quick details helps us verify and improve the tool faster:',
          ],
          bullets: [
            'The calculator URL and language version (English or Spanish).',
            'The input values you entered (Watts, BTU, Wh, rate, or region preset).',
            'Any measured watt-meter readings or official utility tariff link if suggesting a regional preset update.',
          ],
        },
        {
          heading: 'Scope of Support',
          paragraphs: [
            'Please note that WattRatio provides educational planning estimates and cannot provide licensed electrical contracting, solar permitting, or custom NEC/IEC wiring inspection advice. Always consult a qualified electrician before modifying home breaker panels or installing high-voltage solar battery banks.',
          ],
        },
      ],
    },
    privacy: {
      title: 'Privacy Policy',
      metaTitle: 'Privacy Policy | WattRatio',
      metaDescription:
        'Read WattRatio’s privacy policy covering client-side calculators, analytics, advertising cookies (AdSense/Adsterra), Amazon affiliate links, and GDPR/CCPA user rights.',
      updated: 'Effective December 2026',
      intro:
        'Your privacy matters. WattRatio is built as a fast static web application where every calculator computation happens directly inside your browser without transmitting your numbers to a backend database.',
      sections: [
        {
          heading: '1. Information We Collect',
          paragraphs: [
            'We do not require user accounts, logins, or personal forms to use any WattRatio calculator. Values you type into our tools (wattage, hours, local rates) remain in your browser session. We may store your preferred Amazon storefront region (US/UK/ES/MX) in browser localStorage strictly to improve usability.',
            'When enabled, privacy-conscious traffic analytics (such as Google Analytics 4) may collect anonymized aggregate metrics including page views, approximate country, device type, and referring domain so we can maintain site performance and fix broken pages.',
          ],
        },
        {
          heading: '2. Advertising & Third-Party Cookies',
          paragraphs: [
            'WattRatio may display non-intrusive advertisements served by third-party ad networks including Google AdSense or Adsterra. Third-party vendors, including Google, use cookies to serve ads based on a user’s prior visits to this website or other websites.',
            'Google’s use of advertising cookies enables it and its partners to serve ads to you based on your visit to WattRatio and/or other sites on the Internet. You may opt out of personalized advertising by visiting Google Ads Settings (https://adssettings.google.com) or AboutAds (https://www.aboutads.info/choices/).',
          ],
        },
        {
          heading: '3. Amazon Affiliate Links',
          paragraphs: [
            'Pages on WattRatio contain outbound links to Amazon storefronts (amazon.com, amazon.co.uk, amazon.es, amazon.com.mx). When you click an Amazon link, Amazon may place cookies on your browser in accordance with Amazon’s own Privacy Notice to attribute qualifying purchases. WattRatio never receives your personal name, address, or payment information from Amazon.',
          ],
        },
        {
          heading: '4. Your Rights (GDPR & CCPA)',
          paragraphs: [
            'Visitors from the European Economic Area (EEA), the United Kingdom, and California have the right to control cookies via browser settings, opt out of personalized advertising, and request information about or deletion of any personal communication sent to us via email. To submit a privacy request, contact contact@wattratio.com.',
          ],
        },
      ],
    },
    terms: {
      title: 'Terms of Use',
      metaTitle: 'Terms of Use & Engineering Disclaimer | WattRatio',
      metaDescription:
        'Review WattRatio’s terms of use, educational estimation disclaimer, electrical safety notice, and intellectual property terms.',
      updated: 'Effective December 2026',
      intro:
        'By accessing or using WattRatio, you agree to these Terms of Use. If you do not agree with any part of these terms, please discontinue using the site.',
      sections: [
        {
          heading: '1. Educational Estimates Only',
          paragraphs: [
            'All calculators, formulas, guides, and equipment sizing recommendations on WattRatio are provided strictly for informational and educational planning purposes. Actual electricity bills, battery runtime, and solar harvest vary based on utility surcharges, seasonal weather, ambient temperature, inverter health, cable gauge, and appliance age.',
          ],
        },
        {
          heading: '2. Electrical & Solar Safety Disclaimer',
          paragraphs: [
            'WattRatio does not provide licensed electrical engineering, building code compliance, or installation services. Working with mains AC electricity (120V/240V) or high-current DC battery banks carries serious shock and fire risks. Always follow manufacturer manuals, local electrical codes (NEC/IEC/REBT/NOM), and consult a licensed electrician.',
          ],
        },
        {
          heading: '3. External Links & Pricing',
          paragraphs: [
            'WattRatio links to third-party merchants such as Amazon for user convenience. We do not sell hardware directly, do not guarantee third-party stock or pricing, and deliberately avoid displaying hardcoded prices so you always verify current availability and cost directly on the retailer’s site.',
          ],
        },
        {
          heading: '4. Limitation of Liability',
          paragraphs: [
            'WattRatio is provided "as is" without warranties of any kind. Under no circumstances shall WattRatio or its contributors be liable for indirect, incidental, or consequential damages resulting from purchasing decisions, utility bills, or system sizing made using our free calculators.',
          ],
        },
      ],
    },
    affiliate: {
      title: 'Affiliate Disclosure',
      metaTitle: 'FTC & Amazon Associates Affiliate Disclosure | WattRatio',
      metaDescription:
        'Transparent FTC and Amazon Associates affiliate disclosure explaining how WattRatio earns commissions on qualifying purchases at zero extra cost to readers.',
      updated: 'Updated December 2026',
      intro:
        'Transparency is core to WattRatio. In accordance with U.S. Federal Trade Commission (FTC) guidelines and Amazon Associates Program requirements, this page explains how we monetize our free calculators.',
      sections: [
        {
          heading: 'Amazon Associates Program Statement',
          paragraphs: [
            'As an Amazon Associate I earn from qualifying purchases.',
            'WattRatio participates in the Amazon Services LLC Associates Program and international Amazon affiliate programs (Amazon.com, Amazon.co.uk, Amazon.es, and Amazon.com.mx), affiliate advertising programs designed to provide a means for sites to earn advertising fees by advertising and linking to Amazon properties.',
          ],
        },
        {
          heading: 'How Our Gear Recommendations Work',
          paragraphs: [
            'Each calculator includes a clearly labeled "Recommended Energy Gear" section linking to relevant evergreen product categories (such as plug-in watt meters, smart power strips, LiFePO4 portable power stations, MPPT charge controllers, and Pure Sine Wave UPS backups).',
          ],
          bullets: [
            'Clicking an affiliate link never adds any cost to your purchase—the price you pay on Amazon is identical.',
            'All affiliate links are explicitly marked with rel="sponsored noopener noreferrer".',
            'We never publish fabricated prices, invented discount percentages, or scraped product ratings—click through to check live pricing and verified reviews directly on Amazon.',
          ],
        },
        {
          heading: 'Editorial Independence',
          paragraphs: [
            'Affiliate commissions never alter our calculator formulas, efficiency factors, or educational advice. For example, our Vampire Power calculator openly explains why unplugging 0.2W modern phone chargers barely saves pennies and excludes always-on Wi-Fi routers from Smart Power Strip payback math so you only buy gear when the ROI makes sense.',
          ],
        },
      ],
    },
  },
  es: {
    about: {
      title: 'Acerca de WattRatio',
      metaTitle: 'Acerca de WattRatio — Calculadoras Eléctricas de Precisión Real',
      metaDescription:
        'Conoce cómo WattRatio modela eficiencia real de inversores, ciclos de compresor, fuentes 80+ y tarifas locales para ofrecer estimaciones eléctricas honestas.',
      updated: 'Actualizado en diciembre de 2026',
      intro:
        'WattRatio Energy Lab es una suite independiente y bilingüe creada para sustituir las calculadoras simplistas de "Vatios × Horas" por cálculos transparentes basados en el comportamiento real de los equipos.',
      sections: [
        {
          heading: 'Por Qué Creamos WattRatio',
          paragraphs: [
            'La mayoría de las calculadoras de electricidad tratan cualquier aparato como una bombilla resistiva constante. Ignoran la pérdida del inversor AC (85%) y el autoconsumo (15–25W) en estaciones portátiles, omiten los ciclos del compresor en aires acondicionados y neveras, olvidan la pérdida de conversión en fuentes 80+ de PC y asumen una única tarifa eléctrica.',
            'WattRatio corrige esos vacíos. Todas nuestras herramientas se ejecutan al 100% en tu navegador con cálculos en tiempo real, fórmulas visibles y tarifas regionales precargadas para España, México (CFE Básica y DAC), Colombia, Estados Unidos, California y Reino Unido, además de moneda personalizada.',
          ],
        },
        {
          heading: 'Metodología Técnica',
          paragraphs: [
            'Nuestros valores predeterminados se basan en mediciones reales de consumo residencial, estándares ENERGY STAR, rangos IEEE de factor de potencia, curvas de profundidad de descarga LiFePO4/AGM y certificaciones 80 Plus.',
          ],
          bullets: [
            'Fórmulas claras publicadas debajo de cada herramienta para que puedas auditar cada supuesto.',
            'Sin registros obligatorios, sin muros de pago y sin envío de tus datos de consumo a servidores externos.',
            'Paridad completa en español e inglés diseñada para hogares de España, Latinoamérica y Norteamérica.',
          ],
        },
        {
          heading: 'Cómo Mantenemos WattRatio Gratuito',
          paragraphs: [
            'Para mantener el sitio rápido y gratuito sin ventanas invasivas, WattRatio participa en el Programa de Afiliados de Amazon y puede mostrar espacios publicitarios claramente separados. Los enlaces de afiliado jamás encarecen tu compra ni condicionan nuestras fórmulas.',
          ],
        },
      ],
    },
    contact: {
      title: 'Contacto',
      metaTitle: 'Contacto | WattRatio',
      metaDescription:
        'Ponte en contacto con el equipo de WattRatio para sugerencias de calculadoras, actualizaciones de tarifas eléctricas, reportes de errores o consultas legales.',
      updated: 'Actualizado en diciembre de 2026',
      intro:
        '¿Has detectado un cambio en tarifas eléctricas de tu país, quieres proponer una nueva calculadora o tienes una consulta técnica? Agradecemos cualquier comentario constructivo.',
      sections: [
        {
          heading: 'Correo Electrónico Directo',
          paragraphs: [
            'Para consultas generales, sugerencias sobre fórmulas, correcciones técnicas o avisos de privacidad y cumplimiento, escríbenos a contact@wattratio.com. Revisamos los mensajes con regularidad y priorizamos mejoras de precisión.',
          ],
        },
        {
          heading: 'Información Útil al Escribirnos',
          paragraphs: [
            'Si reportas un resultado inesperado o propones un nuevo preset de tarifa o electrodoméstico, incluir estos datos agiliza nuestra verificación:',
          ],
          bullets: [
            'La URL de la calculadora y el idioma (español o inglés).',
            'Los valores introducidos (vatios, BTU, Wh, tarifa o región).',
            'Lecturas medidas con vatímetro o enlace oficial de la compañía eléctrica si sugieres actualizar una tarifa.',
          ],
        },
        {
          heading: 'Alcance del Soporte',
          paragraphs: [
            'WattRatio ofrece herramientas educativas de estimación y no presta servicios de instalación eléctrica autorizada ni legalización solar. Consulta siempre con un electricista cualificado antes de modificar cuadros eléctricos o instalar bancos de baterías de alta corriente.',
          ],
        },
      ],
    },
    privacy: {
      title: 'Política de Privacidad',
      metaTitle: 'Política de Privacidad | WattRatio',
      metaDescription:
        'Consulta la política de privacidad de WattRatio sobre cálculos locales en el navegador, analítica, cookies publicitarias (AdSense/Adsterra), enlaces de Amazon y derechos RGPD.',
      updated: 'Vigente desde diciembre de 2026',
      intro:
        'Respetamos tu privacidad. WattRatio funciona como un sitio web estático donde todos los cálculos se realizan localmente en tu navegador sin almacenar tus consumos en bases de datos externas.',
      sections: [
        {
          heading: '1. Datos que Recopilamos',
          paragraphs: [
            'No exigimos registro, inicio de sesión ni formularios personales para usar nuestras calculadoras. Los valores introducidos permanecen en tu sesión local. Podemos guardar tu tienda de Amazon preferida (ES/MX/US/UK) en el almacenamiento local (localStorage) únicamente para recordar tu selección.',
            'Cuando está habilitada, la analítica agregada (como Google Analytics 4) puede registrar métricas anónimas de visitas, país aproximado, tipo de dispositivo y página de origen para mejorar el rendimiento y detectar enlaces rotos.',
          ],
        },
        {
          heading: '2. Publicidad y Cookies de Terceros',
          paragraphs: [
            'WattRatio puede mostrar anuncios no intrusivos servidos por redes publicitarias de terceros como Google AdSense o Adsterra. Proveedores externos, incluido Google, utilizan cookies para mostrar anuncios en función de visitas previas del usuario a este u otros sitios web.',
            'El uso de cookies publicitarias permite a Google y sus socios mostrar anuncios basados en tu navegación. Puedes desactivar la publicidad personalizada en la Configuración de anuncios de Google (https://adssettings.google.com) o en YourOnlineChoices (https://www.youronlinechoices.eu/).',
          ],
        },
        {
          heading: '3. Enlaces de Afiliados de Amazon',
          paragraphs: [
            'Las páginas de WattRatio incluyen enlaces hacia tiendas de Amazon (amazon.es, amazon.com.mx, amazon.com, amazon.co.uk). Al hacer clic, Amazon puede instalar cookies según su propio Aviso de Privacidad para atribuir compras que cumplan los requisitos. WattRatio nunca recibe tu nombre, dirección ni datos bancarios.',
          ],
        },
        {
          heading: '4. Tus Derechos (RGPD y Normativa Aplicable)',
          paragraphs: [
            'Si resides en el Espacio Económico Europeo, Reino Unido o jurisdicciones con protección equivalente, puedes gestionar o bloquear cookies desde tu navegador, rechazar publicidad personalizada y solicitar acceso o eliminación de cualquier correo que nos hayas enviado escribiendo a contact@wattratio.com.',
          ],
        },
      ],
    },
    terms: {
      title: 'Términos de Uso',
      metaTitle: 'Términos de Uso y Aviso Técnico | WattRatio',
      metaDescription:
        'Consulta los términos de uso de WattRatio, el descargo sobre estimaciones energéticas, seguridad eléctrica y enlaces externos.',
      updated: 'Vigente desde diciembre de 2026',
      intro:
        'Al acceder y utilizar WattRatio aceptas estos Términos de Uso. Si no estás de acuerdo con alguna disposición, te rogamos no utilizar el sitio.',
      sections: [
        {
          heading: '1. Estimaciones Informativas y Educativas',
          paragraphs: [
            'Todas las calculadoras, fórmulas, guías y recomendaciones de dimensionamiento en WattRatio se ofrecen exclusivamente con fines informativos y educativos. Tu factura eléctrica real, autonomía de batería o producción solar pueden variar por impuestos, tramos tarifarios, temperatura ambiente, desgaste del inversor, sección de cableado y antigüedad del equipo.',
          ],
        },
        {
          heading: '2. Aviso de Seguridad Eléctrica y Solar',
          paragraphs: [
            'WattRatio no ofrece asesoría de ingeniería eléctrica certificada ni reemplaza la normativa vigente (REBT, NOM, RETIE, NEC/IEC). Manipular corriente alterna (120V/230V) o bancos de baterías DC de alta potencia conlleva riesgos de descarga e incendio. Consulta siempre a un profesional electricista autorizado.',
          ],
        },
        {
          heading: '3. Enlaces Externos y Precios',
          paragraphs: [
            'WattRatio enlaza a comercios externos como Amazon por comodidad para el usuario. No vendemos productos directamente ni garantizamos disponibilidad o precios; por transparencia, nunca mostramos precios fijos inventados para que verifiques el precio actualizado directamente en la tienda.',
          ],
        },
        {
          heading: '4. Limitación de Responsabilidad',
          paragraphs: [
            'El sitio se proporciona "tal cual" sin garantías expresas ni implícitas. En ningún caso WattRatio será responsable de daños directos o indirectos derivados de compras de equipos, facturas eléctricas o decisiones de dimensionamiento basadas en nuestras herramientas gratuitas.',
          ],
        },
      ],
    },
    affiliate: {
      title: 'Divulgación de Afiliados',
      metaTitle: 'Divulgación de Afiliados de Amazon y Transparencia | WattRatio',
      metaDescription:
        'Declaración transparente del Programa de Afiliados de Amazon en WattRatio: cómo funcionan nuestros enlaces patrocinados sin costo adicional para el usuario.',
      updated: 'Actualizado en diciembre de 2026',
      intro:
        'La transparencia es un principio fundamental de WattRatio. De acuerdo con las políticas del Programa de Afiliados de Amazon y las normas de divulgación comercial, aquí explicamos cómo se financia este sitio.',
      sections: [
        {
          heading: 'Declaración del Programa de Afiliados de Amazon',
          paragraphs: [
            'En calidad de Afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplen los requisitos aplicables.',
            'WattRatio participa en el Programa de Afiliados de Amazon EU, Amazon México y Amazon Services LLC (amazon.es, amazon.com.mx, amazon.com y amazon.co.uk), programas diseñados para ofrecer a los sitios web un modo de obtener comisiones por publicidad mediante enlaces hacia Amazon.',
          ],
        },
        {
          heading: 'Cómo Funcionan Nuestras Recomendaciones de Equipamiento',
          paragraphs: [
            'Cada calculadora incluye una sección claramente identificada de equipamiento útil relacionado (como vatímetros digitales, regletas inteligentes, estaciones portátiles LiFePO4, reguladores MPPT o SAI de onda sinusoidal pura).',
          ],
          bullets: [
            'Usar nuestros enlaces jamás añade ningún recargo: el precio que pagas en Amazon es exactamente el mismo.',
            'Todos los enlaces afiliados llevan los atributos rel="sponsored noopener noreferrer".',
            'Nunca mostramos precios falsos, descuentos inventados ni valoraciones copiadas: pulsa el botón para ver el precio y reseñas actuales directamente en Amazon.',
          ],
        },
        {
          heading: 'Independencia Editorial',
          paragraphs: [
            'Las comisiones de afiliación nunca alteran nuestras fórmulas ni consejos. Por ejemplo, nuestra calculadora de Consumo Fantasma explica claramente que desenchufar cargadores modernos de 0,2W ahorra apenas céntimos y excluye el router Wi-Fi del cálculo de retorno para que solo compres una regleta inteligente cuando realmente se amortice.',
          ],
        },
      ],
    },
  },
};
