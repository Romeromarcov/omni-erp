import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AppBar,
  Autocomplete,
  Avatar,
  Box,
  Chip,
  Divider,
  IconButton,
  ListItemIcon,
  Menu,
  MenuItem,
  TextField,
  Toolbar,
  Tooltip,
  Typography,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import SearchOutlined from '@mui/icons-material/SearchOutlined';
import AutoAwesomeOutlined from '@mui/icons-material/AutoAwesomeOutlined';
import QrCodeScannerOutlined from '@mui/icons-material/QrCodeScannerOutlined';
import AppsOutlined from '@mui/icons-material/AppsOutlined';
import BusinessOutlined from '@mui/icons-material/BusinessOutlined';
import AccountCircleOutlined from '@mui/icons-material/AccountCircleOutlined';
import LogoutOutlined from '@mui/icons-material/LogoutOutlined';
import SwitchAccountOutlined from '@mui/icons-material/SwitchAccountOutlined';
import SyncOutlined from '@mui/icons-material/SyncOutlined';
import CloudOffOutlined from '@mui/icons-material/CloudOffOutlined';
import WarningAmberOutlined from '@mui/icons-material/WarningAmberOutlined';
import { useTranslation } from 'react-i18next';
import { buildNavigation } from '../../config/navigation';
import { useAuth } from '../../contexts/AuthContext';
import { useAssistant } from '../../contexts/AssistantContext';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import NotificationBell from '../NotificationBell';
import LanguageSwitcher from '../LanguageSwitcher';
import { TOPBAR_HEIGHT } from './constants';

export interface TopbarSyncState {
  online: boolean;
  isOfflineSession: boolean;
  syncing: boolean;
  pendingCount: number;
  conflictCount: number;
  onSyncNow: () => void;
  onOpenConflicts: () => void;
}

interface TopbarProps {
  onMenuClick: () => void;
  sidebarWidth: number;
  isMobile: boolean;
  syncState?: TopbarSyncState;
}

interface SearchOption {
  label: string;
  group: string;
  path: string;
}

export default function Topbar({ onMenuClick, sidebarWidth, isMobile, syncState }: TopbarProps) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { toggle: toggleAssistant } = useAssistant();
  const { empresaId, empresaNombre, paisCodigo, modulosActivos, esSuperusuarioOmni, isModuloActivo } = useEmpresaActiva();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const nombre = `${user?.first_name || ''} ${user?.last_name || ''}`.trim() || user?.username || 'Usuario';
  const iniciales = nombre.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  const searchOptions = useMemo<SearchOption[]>(() => {
    const opts: SearchOption[] = [];
    for (const section of buildNavigation(empresaId, {
      esSuperusuarioOmni,
      modulosActivos,
      paisCodigo,
      t,
    })) {
      if (section.path) opts.push({ label: section.label, group: 'General', path: section.path });
      for (const it of section.items || []) {
        opts.push({ label: it.label, group: section.label, path: it.path });
      }
    }
    return opts;
  }, [empresaId, esSuperusuarioOmni, modulosActivos, paisCodigo, t]);

  const handleProfile = () => {
    setAnchorEl(null);
    if (empresaId && user?.id) navigate(`/empresas/${empresaId}/usuarios/${user.id}`);
  };
  const handleSwitch = () => {
    setAnchorEl(null);
    logout();
    navigate('/login');
  };
  const handleLogout = () => {
    setAnchorEl(null);
    logout();
    navigate('/login');
  };

  return (
    <AppBar
      position="fixed"
      elevation={0}
      color="inherit"
      sx={{
        width: isMobile ? '100%' : `calc(100% - ${sidebarWidth}px)`,
        ml: isMobile ? 0 : `${sidebarWidth}px`,
        transition: (t) =>
          t.transitions.create(['width', 'margin'], {
            easing: t.transitions.easing.sharp,
            duration: t.transitions.duration.enteringScreen,
          }),
        borderBottom: '1px solid',
        borderColor: 'divider',
        bgcolor: 'background.paper',
      }}
    >
      <Toolbar sx={{ minHeight: `${TOPBAR_HEIGHT}px !important`, gap: 1 }}>
        <IconButton edge="start" onClick={onMenuClick} aria-label={t('topbar.menu', 'Menú')}>
          <MenuIcon />
        </IconButton>

        {/* Global search */}
        <Autocomplete
          options={searchOptions}
          groupBy={(o) => o.group}
          getOptionLabel={(o) => o.label}
          onChange={(_, value) => value && navigate(value.path)}
          sx={{ width: { xs: 140, sm: 280, md: 360 } }}
          size="small"
          blurOnSelect
          clearOnBlur
          renderInput={(params) => (
            <TextField
              {...params}
              placeholder={t('topbar.buscarModulo', 'Buscar módulo…')}
              variant="outlined"
              InputProps={{
                ...params.InputProps,
                startAdornment: <SearchOutlined fontSize="small" sx={{ color: 'text.secondary', mr: 0.5 }} />,
              }}
            />
          )}
        />

        <Box flexGrow={1} />

        {syncState && syncState.conflictCount > 0 && (
          <Tooltip title="Resolver conflictos de sincronización">
            <Chip
              data-testid="global-sync-conflicts-btn"
              icon={<WarningAmberOutlined />}
              label={`Conflictos (${syncState.conflictCount})`}
              color="error"
              size="small"
              onClick={syncState.onOpenConflicts}
              sx={{ cursor: 'pointer' }}
            />
          </Tooltip>
        )}

        {syncState && (
          <Tooltip
            title={
              !syncState.online || syncState.isOfflineSession
                ? 'Modo offline — operaciones pendientes se sincronizarán al reconectar'
                : syncState.syncing
                  ? 'Sincronizando cola y catálogo…'
                  : 'Sincronizar ahora (cola pendiente y catálogo)'
            }
          >
            <span>
              <Chip
                data-testid="global-sync-indicator"
                icon={!syncState.online || syncState.isOfflineSession ? <CloudOffOutlined /> : <SyncOutlined />}
                label={
                  !syncState.online || syncState.isOfflineSession
                    ? syncState.pendingCount > 0
                      ? `Offline (${syncState.pendingCount})`
                      : 'Offline'
                    : syncState.syncing
                      ? 'Sincronizando…'
                      : syncState.pendingCount > 0
                        ? `Pendiente (${syncState.pendingCount})`
                        : 'Sincronizar'
                }
                color={
                  !syncState.online || syncState.isOfflineSession
                    ? 'warning'
                    : syncState.pendingCount > 0
                      ? 'info'
                      : 'default'
                }
                variant="outlined"
                size="small"
                disabled={!syncState.online || syncState.syncing || syncState.isOfflineSession}
                onClick={syncState.onSyncNow}
                sx={{ display: { xs: 'none', sm: 'flex' } }}
              />
            </span>
          </Tooltip>
        )}

        <Chip
          icon={<BusinessOutlined />}
          label={empresaNombre}
          variant="outlined"
          size="small"
          sx={{ display: { xs: 'none', md: 'flex' }, maxWidth: 220 }}
        />

        <Tooltip title={t('topbar.aplicaciones', 'Aplicaciones')}>
          <IconButton onClick={() => navigate('/inicio')} aria-label={t('topbar.aplicaciones', 'Aplicaciones')} sx={{ display: { xs: 'none', sm: 'inline-flex' } }}>
            <AppsOutlined />
          </IconButton>
        </Tooltip>

        {isModuloActivo('escaner') && (
          <Tooltip title={t('topbar.escaner', 'Escáner')}>
            <IconButton onClick={() => navigate('/escaner')} aria-label={t('topbar.escaner', 'Escáner')}>
              <QrCodeScannerOutlined />
            </IconButton>
          </Tooltip>
        )}

        <Tooltip title={t('topbar.asistenteIa', 'Asistente IA')}>
          <IconButton color="primary" onClick={toggleAssistant} aria-label={t('topbar.asistenteIa', 'Asistente IA')}>
            <AutoAwesomeOutlined />
          </IconButton>
        </Tooltip>

        <LanguageSwitcher />

        <NotificationBell />

        <Tooltip title={nombre}>
          <IconButton onClick={(e) => setAnchorEl(e.currentTarget)} sx={{ ml: 0.5 }} aria-label="Cuenta">
            <Avatar sx={{ width: 34, height: 34, bgcolor: 'primary.main', fontSize: 14 }}>{iniciales}</Avatar>
          </IconButton>
        </Tooltip>

        <Menu
          anchorEl={anchorEl}
          open={Boolean(anchorEl)}
          onClose={() => setAnchorEl(null)}
          transformOrigin={{ horizontal: 'right', vertical: 'top' }}
          anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
          slotProps={{ paper: { sx: { mt: 1, minWidth: 220 } } }}
        >
          <Box sx={{ px: 2, py: 1 }}>
            <Typography variant="subtitle2" noWrap>{nombre}</Typography>
            <Typography variant="caption" color="text.secondary" noWrap>{user?.email}</Typography>
          </Box>
          <Divider />
          <Box sx={{ px: 2, py: 1, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1 }}>
            <Typography variant="caption" color="text.secondary">
              {t('topbar.cambiarIdioma', 'Idioma (ES / EN)')}
            </Typography>
            <LanguageSwitcher compact />
          </Box>
          <Divider />
          <MenuItem onClick={handleProfile}>
            <ListItemIcon><AccountCircleOutlined fontSize="small" /></ListItemIcon>
            {t('topbar.miPerfil', 'Mi perfil')}
          </MenuItem>
          <MenuItem onClick={handleSwitch}>
            <ListItemIcon><SwitchAccountOutlined fontSize="small" /></ListItemIcon>
            {t('topbar.cambiarEmpresa', 'Cambiar empresa/sucursal')}
          </MenuItem>
          <Divider />
          <MenuItem onClick={handleLogout} sx={{ color: 'error.main' }}>
            <ListItemIcon><LogoutOutlined fontSize="small" color="error" /></ListItemIcon>
            {t('topbar.cerrarSesion', 'Cerrar sesión')}
          </MenuItem>
        </Menu>
      </Toolbar>
    </AppBar>
  );
}
