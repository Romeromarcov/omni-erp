import { lazy } from 'react';
import { Route } from 'react-router-dom';

const PersonalizacionPage = lazy(() => import('../pages/Personalizacion/PersonalizacionPage'));
const ReportesDinamicosPage = lazy(
  () => import('../pages/Personalizacion/ReportesDinamicosPage'),
);

export function personalizacionRoutes() {
  return (
    <>
      <Route path="/personalizacion" element={<PersonalizacionPage />} />
      <Route path="/personalizacion/reportes" element={<ReportesDinamicosPage />} />
      <Route path="/reportes-dinamicos" element={<ReportesDinamicosPage />} />
    </>
  );
}
