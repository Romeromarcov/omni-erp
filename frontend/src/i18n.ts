import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

// Traducciones legacy (facturas, notasVenta, pagos, pedidos, products…) y las
// completas por módulo (compras, tesoreria, manufactura, nomina, ventas…).
// Se fusionan para que TODAS las claves usadas por las páginas resuelvan; las
// completas (`./i18n/locales`) tienen prioridad sobre las legacy (`./locales`).
import esLegacy from './locales/es.json';
import esModulos from './i18n/locales/es.json';
import enModulos from './i18n/locales/en.json';

import { normalizeLanguage, syncDocumentLanguage } from './i18n/language';

const es = { ...esLegacy, ...esModulos };
const en = { ...enModulos };
const initialLng = normalizeLanguage(
  typeof window !== 'undefined' ? window.localStorage.getItem('lang') : 'es',
);

i18n
  .use(initReactI18next)
  .init({
    resources: {
      es: {
        translation: es,
      },
      en: {
        translation: en,
      },
    },
    lng: initialLng,
    fallbackLng: 'es',
    interpolation: {
      escapeValue: false, // React already does XSS escaping
    },
  });

syncDocumentLanguage(initialLng);
i18n.on('languageChanged', (lng) => {
  syncDocumentLanguage(normalizeLanguage(lng));
});

export default i18n;
