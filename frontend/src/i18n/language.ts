import i18n from 'i18next';

export type AppLanguage = 'es' | 'en';

export function normalizeLanguage(raw: string | null | undefined): AppLanguage {
  const base = String(raw ?? '').trim().toLowerCase().split(/[-_]/)[0];
  return base === 'en' ? 'en' : 'es';
}

export function getActiveLanguage(): AppLanguage {
  if (i18n.isInitialized && i18n.language) {
    return normalizeLanguage(i18n.language);
  }
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      return normalizeLanguage(window.localStorage.getItem('lang'));
    }
  } catch {
    /* ignore storage errors */
  }
  return 'es';
}

export function syncDocumentLanguage(lang: AppLanguage): void {
  if (typeof document !== 'undefined' && document.documentElement) {
    document.documentElement.lang = lang;
  }
}

export interface I18nLike {
  isInitialized?: boolean;
  language?: string;
  changeLanguage: (lng: string) => Promise<unknown>;
}

export function setAppLanguage(lang: AppLanguage, targetI18n?: I18nLike): AppLanguage {
  const normalized = normalizeLanguage(lang);
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.setItem('lang', normalized);
    }
  } catch {
    /* ignore storage errors */
  }
  syncDocumentLanguage(normalized);
  if (targetI18n && targetI18n.language !== normalized) {
    void targetI18n.changeLanguage(normalized);
  } else if (i18n.isInitialized && i18n.language !== normalized) {
    void i18n.changeLanguage(normalized);
  }
  return normalized;
}
