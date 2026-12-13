import { lazy } from 'react';
import { Route } from 'react-router-dom';

const AcademiaOmniPage = lazy(() => import('../pages/Academia/AcademiaOmniPage'));

export function academiaRoutes() {
  return <Route path="/academia" element={<AcademiaOmniPage />} />;
}
