import React from 'react';
import { ToggleButton, ToggleButtonGroup, Tooltip } from '@mui/material';
import TranslateIcon from '@mui/icons-material/Translate';
import { useTranslation } from 'react-i18next';
import { setAppLanguage, type AppLanguage } from '../i18n/language';

interface LanguageSwitcherProps {
  compact?: boolean;
}

export const LanguageSwitcher: React.FC<LanguageSwitcherProps> = ({ compact = true }) => {
  const { i18n, t } = useTranslation();
  const currentLang: AppLanguage = i18n.language?.toLowerCase().startsWith('en') ? 'en' : 'es';

  const handleChange = (_event: React.MouseEvent<HTMLElement>, nextLang: AppLanguage | null) => {
    if (!nextLang || nextLang === currentLang) return;
    setAppLanguage(nextLang, i18n);
  };

  return (
    <Tooltip title={t('topbar.cambiarIdioma', 'Idioma / Language')}>
      <ToggleButtonGroup
        value={currentLang}
        exclusive
        size="small"
        onChange={handleChange}
        aria-label={t('topbar.cambiarIdioma', 'Selector de idioma')}
        data-testid="language-switcher"
        sx={{
          bgcolor: 'rgba(15, 23, 42, 0.04)',
          borderRadius: 1.5,
          '& .MuiToggleButton-root': {
            px: compact ? 0.9 : 1.25,
            py: 0.35,
            fontSize: '0.72rem',
            fontWeight: 700,
            lineHeight: 1.2,
            borderColor: 'divider',
          },
        }}
      >
        <ToggleButton value="es" aria-label="Español" data-testid="lang-option-es">
          {!compact && <TranslateIcon sx={{ fontSize: 14, mr: 0.5 }} />}
          ES
        </ToggleButton>
        <ToggleButton value="en" aria-label="English" data-testid="lang-option-en">
          EN
        </ToggleButton>
      </ToggleButtonGroup>
    </Tooltip>
  );
};

export default LanguageSwitcher;
