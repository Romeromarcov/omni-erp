import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import es from './locales/es.json';
import en from './locales/en.json';
import { normalizeLanguage, syncDocumentLanguage } from './language';

const initialLng = normalizeLanguage(
  typeof window !== 'undefined' ? window.localStorage.getItem('lang') : 'es',
);

i18n.use(initReactI18next).init({
  resources: {
    es: { translation: es },
    en: { translation: en },
  },
  lng: initialLng,
  fallbackLng: 'es',
  interpolation: { escapeValue: false },
});

syncDocumentLanguage(initialLng);
i18n.on('languageChanged', (lng) => {
  syncDocumentLanguage(normalizeLanguage(lng));
});

export default i18n;
