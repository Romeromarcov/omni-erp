import { lazy, Suspense, useMemo } from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import LoginPage from './pages/Core/Login/LoginPage';
import SignupPage from './pages/Core/Signup/SignupPage';
import AppLayout from './components/layout/AppLayout';
import ModuleGuard from './components/ModuleGuard';
import { useAuth } from './contexts/AuthContext';
import { getDriverPortalSession } from './services/portalesService';
import { ventasRoutes } from './routes/ventasRoutes';
import { finanzasRoutes } from './routes/finanzasRoutes';
import { coreRoutes } from './routes/coreRoutes';
import { configuracionRoutes } from './routes/configuracionRoutes';
import { integracionesRoutes } from './routes/integracionesRoutes';
import { inventarioRoutes } from './routes/inventarioRoutes';
import { fiscalRoutes } from './routes/fiscalRoutes';
import { cxcRoutes } from './routes/cxcRoutes';
import { cxcLubrikcaRoutes } from './routes/cxcLubrikcaRoutes';
import { crmRoutes } from './routes/crmRoutes';
import { connectRoutes } from './routes/connectRoutes';
import { servicioClienteRoutes } from './routes/servicioClienteRoutes';
import { gestionDocumentalRoutes } from './routes/gestionDocumentalRoutes';
import { proveedoresRoutes } from './routes/proveedoresRoutes';
import { gastosRoutes } from './routes/gastosRoutes';
import { despachoRoutes } from './routes/despachoRoutes';
import { flotaRoutes } from './routes/flotaRoutes';
import { manufacturaRoutes } from './routes/manufacturaRoutes';
import { costosRoutes } from './routes/costosRoutes';
import { comprasRoutes } from './routes/comprasRoutes';
import { rrhhRoutes } from './routes/rrhhRoutes';
import { controlAsistenciaRoutes } from './routes/controlAsistenciaRoutes';
import { contabilidadRoutes } from './routes/contabilidadRoutes';
import { tesoreriaRoutes } from './routes/tesoreriaRoutes';
import { escanerRoutes } from './routes/escanerRoutes';
import { saasRoutes } from './routes/saasRoutes';
import { aprobacionesRoutes } from './routes/aprobacionesRoutes';
import { notificacionesRoutes } from './routes/notificacionesRoutes';
import { bancaElectronicaRoutes } from './routes/bancaElectronicaRoutes';
import { migracionDatosRoutes } from './routes/migracionDatosRoutes';
import { agentesRoutes } from './routes/agentesRoutes';
import { activacionesRoutes } from './routes/activacionesRoutes';
import { tareasRoutes } from './routes/tareasRoutes';
import { personalizacionRoutes } from './routes/personalizacionRoutes';
import { academiaRoutes } from './routes/academiaRoutes';
import { isModuleEnabled } from './config/appProfile';

const PosPage = lazy(() => import('./pages/Ventas/POS/PosPage'));
const PortalConductorPage = lazy(() => import('./pages/Despacho/PortalConductorPage'));

export default function AuthenticatedApp() {
  const { token, isLoading, isOfflineSession } = useAuth();
  const isAuthenticated = Boolean(token || isOfflineSession);
  const location = useLocation();
  const qrQueryToken = useMemo(() => {
    try {
      return new URLSearchParams(location.search).get('qr')?.trim() ?? '';
    } catch {
      return '';
    }
  }, [location.search]);
  const permitirPortalConductorSinJwt =
    !isAuthenticated && (Boolean(qrQueryToken) || Boolean(getDriverPortalSession()));

  // While rehydrating the session from the refresh cookie, avoid flashing the
  // login page (which would otherwise win the route race for a logged-in user).
  if (isLoading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh' }}>
        Cargando…
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/" element={<LoginPage />} />

      {/* Acceso ligero del chofer vía código QR (?qr=...) o sesión efímera activa sin exigir JWT administrativo. */}
      {permitirPortalConductorSinJwt && (
        <Route
          path="/despacho/portal-conductor"
          element={
            <Suspense fallback={<div>Cargando…</div>}>
              <PortalConductorPage initialQrToken={qrQueryToken} forceQrLoginIfUnauthenticated />
            </Suspense>
          }
        />
      )}

      {/* POS de mostrador (sub-fase 1.G): pantalla completa, sin AppLayout. */}
      {isAuthenticated && isModuleEnabled('ventas') && (
        <Route
          path="/pos"
          element={
            <ModuleGuard modulo="ventas" nombreModulo="Ventas y POS">
              <Suspense fallback={<div>Cargando…</div>}>
                <PosPage />
              </Suspense>
            </ModuleGuard>
          }
        />
      )}

      {isAuthenticated && (
        <Route element={<AppLayout />}>
          {coreRoutes()}
          {configuracionRoutes()}
          {integracionesRoutes()}
          {saasRoutes()}
          {notificacionesRoutes()}

          {isModuleEnabled('ventas') ? (
            <Route element={<ModuleGuard modulo="ventas" nombreModulo="Ventas y POS" />}>
              {ventasRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="finanzas" nombreModulo="Finanzas y Cajas" />}>
            {finanzasRoutes()}
          </Route>
          {isModuleEnabled('inventario') ? (
            <Route element={<ModuleGuard modulo="inventario" nombreModulo="Inventario y Almacenes" />}>
              {inventarioRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('fiscal') ? (
            <Route element={<ModuleGuard modulo="fiscal" nombreModulo="Fiscal y SENIAT" />}>
              {fiscalRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="cobranza" nombreModulo="Cobranza (CxC)" />}>
            {cxcRoutes()}
          </Route>
          {isModuleEnabled('cxc-lubrikca') ? (
            <Route element={<ModuleGuard modulo="cxc-lubrikca" nombreModulo="CxC Lubrikca" />}>
              {cxcLubrikcaRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="crm" nombreModulo="CRM" />}>
            {crmRoutes()}
          </Route>
          {isModuleEnabled('connect') ? (
            <Route element={<ModuleGuard modulo="connect" nombreModulo="Omni Connect" />}>
              {connectRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="servicio-cliente" nombreModulo="Servicio al Cliente" />}>
            {servicioClienteRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="gestion-documental" nombreModulo="Gestión Documental" />}>
            {gestionDocumentalRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="proveedores" nombreModulo="Proveedores" />}>
            {proveedoresRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="gastos" nombreModulo="Gastos" />}>
            {gastosRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="despacho" nombreModulo="Logística y Despacho" />}>
            {despachoRoutes()}
          </Route>
          {isModuleEnabled('flota') ? (
            <Route element={<ModuleGuard modulo="flota" nombreModulo="Flota Patrimonial" />}>
              {flotaRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('manufactura') ? (
            <Route element={<ModuleGuard modulo="manufactura" nombreModulo="Manufactura" />}>
              {manufacturaRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="costos" nombreModulo="Costos" />}>
            {costosRoutes()}
          </Route>
          {isModuleEnabled('compras') ? (
            <Route element={<ModuleGuard modulo="compras" nombreModulo="Compras y CxP" />}>
              {comprasRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('rrhh') ? (
            <Route element={<ModuleGuard modulo="rrhh" nombreModulo="RRHH y Nómina" />}>
              {rrhhRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="control-asistencia" nombreModulo="Control de Asistencia" />}>
            {controlAsistenciaRoutes()}
          </Route>
          {isModuleEnabled('contabilidad') ? (
            <Route element={<ModuleGuard modulo="contabilidad" nombreModulo="Contabilidad Dual" />}>
              {contabilidadRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('tesoreria') ? (
            <Route element={<ModuleGuard modulo="tesoreria" nombreModulo="Tesorería" />}>
              {tesoreriaRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('escaner') ? (
            <Route element={<ModuleGuard modulo="escaner" nombreModulo="Escáner QR/Códigos" />}>
              {escanerRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="gestion-aprobaciones" nombreModulo="Aprobaciones" />}>
            {aprobacionesRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="banca-electronica" nombreModulo="Banca Electrónica VE" />}>
            {bancaElectronicaRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="migracion-datos" nombreModulo="Migración de Datos" />}>
            {migracionDatosRoutes()}
          </Route>
          <Route element={<ModuleGuard modulo="agentes" nombreModulo="Agentes IA" />}>
            {agentesRoutes()}
          </Route>
          {isModuleEnabled('activaciones') ? (
            <Route element={<ModuleGuard modulo="activaciones" nombreModulo="Activaciones y Bots" />}>
              {activacionesRoutes()}
            </Route>
          ) : null}
          {isModuleEnabled('tareas') ? (
            <Route element={<ModuleGuard modulo="tareas" nombreModulo="Tareas y Proyectos" />}>
              {tareasRoutes()}
            </Route>
          ) : null}
          <Route element={<ModuleGuard modulo="personalizacion" nombreModulo="Personalización" />}>
            {personalizacionRoutes()}
          </Route>
          {isModuleEnabled('academia') ? (
            <Route element={<ModuleGuard modulo="academia" nombreModulo="Academia Omni 360" />}>
              {academiaRoutes()}
            </Route>
          ) : null}
        </Route>
      )}

      <Route path="*" element={<Navigate to="/login" />} />
    </Routes>
  );
}
