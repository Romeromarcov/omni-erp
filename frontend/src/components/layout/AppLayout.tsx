import { Suspense, useEffect, useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Alert, Box, CircularProgress, Drawer, Toolbar, useMediaQuery, useTheme } from '@mui/material';
import { AssistantProvider } from '../../contexts/AssistantContext';
import AssistantDrawer from '../assistant/AssistantDrawer';
import Topbar from './Topbar';
import Sidebar from './Sidebar';
import AppBreadcrumbs from './AppBreadcrumbs';
import MobileBottomNav from './MobileBottomNav';
import OfflineBanner from './OfflineBanner';
import SyncConflictDialog from '../sync/SyncConflictDialog';
import { useGlobalSync } from '../../hooks/useGlobalSync';
import { SUBSCRIPTION_REQUIRED_EVENT, resetSubscriptionWarningGuard } from '../../services/api';
import { DRAWER_WIDTH, MOBILE_NAV_HEIGHT, RAIL_WIDTH, TOPBAR_HEIGHT } from './constants';

function PageLoader() {
  return (
    <Box display="flex" justifyContent="center" alignItems="center" minHeight="50vh">
      <CircularProgress />
    </Box>
  );
}

export default function AppLayout() {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [collapsed, setCollapsed] = useState(localStorage.getItem('sidebar_collapsed') === '1');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [subscriptionWarning, setSubscriptionWarning] = useState(false);
  const globalSync = useGlobalSync();

  useEffect(() => {
    const handler = () => setSubscriptionWarning(true);
    window.addEventListener(SUBSCRIPTION_REQUIRED_EVENT, handler);
    return () => window.removeEventListener(SUBSCRIPTION_REQUIRED_EVENT, handler);
  }, []);

  const sidebarWidth = collapsed ? RAIL_WIDTH : DRAWER_WIDTH;

  const handleMenuClick = () => {
    if (isMobile) {
      setMobileOpen((o) => !o);
    } else {
      setCollapsed((c) => {
        localStorage.setItem('sidebar_collapsed', c ? '0' : '1');
        return !c;
      });
    }
  };

  return (
    <AssistantProvider>
      <Box sx={{ display: 'flex', minHeight: '100vh', bgcolor: 'background.default' }}>
        <Topbar
          onMenuClick={handleMenuClick}
          sidebarWidth={sidebarWidth}
          isMobile={isMobile}
          syncState={{
            online: globalSync.online,
            isOfflineSession: globalSync.isOfflineSession,
            syncing: globalSync.syncing,
            pendingCount: globalSync.pendingCount,
            conflictCount: globalSync.conflictCount,
            onSyncNow: () => {
              void globalSync.syncNow();
            },
            onOpenConflicts: globalSync.openDialog,
          }}
        />

        {/* Sidebar permanente (desktop) */}
        <Drawer
          variant="permanent"
          sx={{
            display: { xs: 'none', md: 'block' },
            width: sidebarWidth,
            flexShrink: 0,
            '& .MuiDrawer-paper': {
              width: sidebarWidth,
              boxSizing: 'border-box',
              borderRight: '1px solid',
              borderColor: 'divider',
              overflowX: 'hidden',
              transition: theme.transitions.create('width', {
                easing: theme.transitions.easing.sharp,
                duration: theme.transitions.duration.enteringScreen,
              }),
            },
          }}
          open
        >
          <Sidebar collapsed={collapsed} />
        </Drawer>

        {/* Sidebar temporal (mobile) */}
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            display: { xs: 'block', md: 'none' },
            '& .MuiDrawer-paper': { width: DRAWER_WIDTH, boxSizing: 'border-box' },
          }}
        >
          <Sidebar collapsed={false} onNavigate={() => setMobileOpen(false)} />
        </Drawer>

        {/* Contenido principal */}
        <Box component="main" sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
          <Toolbar sx={{ minHeight: `${TOPBAR_HEIGHT}px !important` }} />
          <OfflineBanner onOpenConflicts={globalSync.openDialog} />
          {subscriptionWarning && (
            <Alert
              severity="warning"
              onClose={() => {
                setSubscriptionWarning(false);
                resetSubscriptionWarningGuard();
              }}
              sx={{ borderRadius: 0 }}
            >
              Tu suscripción está vencida o alcanzó el límite de su plan. Contacta al administrador o renueva tu plan para continuar operando sin restricciones.
            </Alert>
          )}
          <Box
            sx={{
              px: { xs: 2, md: 3 },
              py: 1.25,
              borderBottom: '1px solid',
              borderColor: 'divider',
              bgcolor: 'background.paper',
            }}
          >
            <AppBreadcrumbs />
          </Box>
          <Box
            sx={{
              flexGrow: 1,
              // Espacio para la barra inferior en móvil (incluye safe-area).
              pb: { xs: `calc(${MOBILE_NAV_HEIGHT}px + env(safe-area-inset-bottom))`, md: 0 },
            }}
          >
            <Suspense fallback={<PageLoader />}>
              <Outlet />
            </Suspense>
          </Box>
        </Box>

        <AssistantDrawer />
        <MobileBottomNav onMore={() => setMobileOpen(true)} />
        <SyncConflictDialog
          open={globalSync.dialogOpen}
          conflicts={globalSync.optimisticConflicts}
          outboxConflicts={globalSync.outboxConflicts}
          retryingKey={globalSync.retryingKey}
          errorMessage={globalSync.dialogError}
          onClose={globalSync.closeDialog}
          onRetryWithServerCursor={globalSync.handleRetryOptimistic}
          onAcceptServerVersion={globalSync.handleAcceptServer}
          onRetryOutboxItem={globalSync.handleRetryOutbox}
          onDiscardOutboxItem={globalSync.handleDiscardOutbox}
        />
      </Box>
    </AssistantProvider>
  );
}
