import { get } from './api';
import { toList } from '../utils/api';

export interface Empresa {
  id_empresa: string;
  nombre_legal: string;
  nombre_comercial: string;
  identificador_fiscal: string;
  email_contacto: string;
  activo: boolean;
  fecha_registro: string;
}

export async function fetchEmpresas(): Promise<Empresa[]> {
  // El endpoint /core/empresas/ devuelve respuesta paginada DRF ({count, results}).
  // `toList` soporta tanto arreglos planos como respuestas paginadas reales.
  return toList<Empresa>(await get<unknown>('/core/empresas/'));
}
