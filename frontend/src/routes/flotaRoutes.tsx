import { lazy } from 'react';
import { Route } from 'react-router-dom';

const FlotaPage = lazy(() => import('../pages/Flota/FlotaPage'));

export function flotaRoutes() {
  return <Route path="/flota" element={<FlotaPage />} />;
}
