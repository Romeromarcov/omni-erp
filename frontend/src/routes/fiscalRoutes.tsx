 
import { lazy } from 'react';
import { Route } from 'react-router-dom';

const ConfiguracionFiscalPage = lazy(() => import('../pages/Fiscal/ConfiguracionFiscalPage'));
const LibroVentasPage = lazy(() => import('../pages/Fiscal/LibroVentasPage'));
const LibroComprasPage = lazy(() => import('../pages/Fiscal/LibroComprasPage'));
const LibroInventarioArt177Page = lazy(() => import('../pages/Fiscal/LibroInventarioArt177Page'));
const RetencionesPage = lazy(() => import('../pages/Fiscal/RetencionesPage'));
const PeriodosFiscalesPage = lazy(() => import('../pages/Fiscal/PeriodosFiscalesPage'));
const ImprentaDigitalPage = lazy(() => import('../pages/Fiscal/ImprentaDigitalPage'));
const PagosParafiscalesPage = lazy(() => import('../pages/Fiscal/PagosParafiscalesPage'));

export function fiscalRoutes() {
  return (
    <>
      <Route path="/configuracion/fiscal" element={<ConfiguracionFiscalPage />} />
      <Route path="/fiscal/libro-ventas" element={<LibroVentasPage />} />
      <Route path="/fiscal/libro-compras" element={<LibroComprasPage />} />
      <Route path="/fiscal/libro-inventario-art177" element={<LibroInventarioArt177Page />} />
      <Route path="/fiscal/retenciones" element={<RetencionesPage />} />
      <Route path="/fiscal/periodos" element={<PeriodosFiscalesPage />} />
      <Route path="/fiscal/imprenta-digital" element={<ImprentaDigitalPage />} />
      <Route path="/fiscal/pagos-parafiscales" element={<PagosParafiscalesPage />} />
    </>
  );
}
