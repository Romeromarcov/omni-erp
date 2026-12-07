import { fetchBlob } from '../services/api';

/** Dispara la descarga en el navegador de un Blob ya autenticado. */
export function triggerBlobDownload(blob: Blob, filename: string): void {
  const objUrl = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = objUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(objUrl);
}

/** Descarga un archivo binario autenticado (PDF, XLSX, TXT) mediante Bearer token. */
export async function descargarArchivoAutenticado(endpoint: string, filename: string): Promise<void> {
  const blob = await fetchBlob(endpoint, { headers: { Accept: '*/*' } });
  triggerBlobDownload(blob, filename);
}
