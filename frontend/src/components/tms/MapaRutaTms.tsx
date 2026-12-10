/**
 * Mapa Interactivo TMS (Leaflet + teselas OpenStreetMap + polilínea vial + marcadores numerados).
 *
 * Colorea cada parada según estado (`PENDIENTE`/`EN_CAMINO`, `ENTREGADA`/`ENTREGADO`,
 * `ENTREGA_PARCIAL`, `RECHAZADA`/`FALLIDO`) y muestra la posición GPS actual del vehículo.
 */
import { useEffect, useMemo, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Box, Chip, Paper, Stack, Typography } from '@mui/material';

export interface MarcadorParadaMapaTms {
  id_parada: string;
  secuencia: number;
  estado: string;
  etiqueta: string;
  direccion?: string;
  empaque?: string;
  latitud: number | string | null;
  longitud: number | string | null;
}

export interface PosicionVehiculoMapaTms {
  placa: string;
  estado?: string;
  latitud: number | string | null;
  longitud: number | string | null;
}

export interface MapaRutaTmsProps {
  titulo?: string;
  origen?: { latitud: number | string | null; longitud: number | string | null; nombre?: string } | null;
  paradas: MarcadorParadaMapaTms[];
  vehiculo?: PosicionVehiculoMapaTms | null;
  polilinea?: Array<[number, number]>;
  fuentePolilinea?: string;
  altura?: number;
}

function parseCoord(val: number | string | null | undefined): number | null {
  if (val === null || val === undefined || val === '') return null;
  const n = typeof val === 'number' ? val : Number(val);
  return Number.isFinite(n) ? n : null;
}

function colorPorEstadoParada(estado: string): string {
  const norm = estado.trim().toUpperCase();
  switch (norm) {
    case 'ENTREGADA':
    case 'ENTREGADO':
      return '#16a34a';
    case 'ENTREGA_PARCIAL':
      return '#ea580c';
    case 'RECHAZADA':
    case 'FALLIDO':
    case 'DEVUELTO':
      return '#dc2626';
    case 'EN_CAMINO':
      return '#2563eb';
    case 'PENDIENTE':
    default:
      return '#475569';
  }
}

function escapeHtml(raw: string): string {
  return raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export default function MapaRutaTms({
  titulo = 'Mapa Interactivo de Ruta TMS',
  origen = null,
  paradas,
  vehiculo = null,
  polilinea,
  fuentePolilinea,
  altura = 280,
}: MapaRutaTmsProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const paradasValidas = useMemo(
    () =>
      paradas
        .map((p) => ({
          ...p,
          lat: parseCoord(p.latitud),
          lng: parseCoord(p.longitud),
        }))
        .filter((p): p is MarcadorParadaMapaTms & { lat: number; lng: number } => p.lat !== null && p.lng !== null),
    [paradas],
  );

  const origenCoords = useMemo(() => {
    const lat = parseCoord(origen?.latitud);
    const lng = parseCoord(origen?.longitud);
    return lat !== null && lng !== null ? ([lat, lng] as [number, number]) : null;
  }, [origen?.latitud, origen?.longitud]);

  const vehiculoCoords = useMemo(() => {
    const lat = parseCoord(vehiculo?.latitud);
    const lng = parseCoord(vehiculo?.longitud);
    return lat !== null && lng !== null ? ([lat, lng] as [number, number]) : null;
  }, [vehiculo?.latitud, vehiculo?.longitud]);

  const trazoCoords = useMemo<Array<[number, number]>>(() => {
    if (polilinea && polilinea.length >= 2) {
      return polilinea;
    }
    const pts: Array<[number, number]> = [];
    if (origenCoords) pts.push(origenCoords);
    for (const p of paradasValidas) {
      pts.push([p.lat, p.lng]);
    }
    return pts;
  }, [polilinea, origenCoords, paradasValidas]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return undefined;

    let mapa: L.Map | null = null;
    try {
      mapa = L.map(el, {
        center: origenCoords ?? vehiculoCoords ?? (paradasValidas[0] ? [paradasValidas[0].lat, paradasValidas[0].lng] : [10.4806, -66.9036]),
        zoom: 12,
        preferCanvas: false,
      });
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap',
      }).addTo(mapa);
      const group = L.layerGroup().addTo(mapa);
      mapRef.current = mapa;
      layerGroupRef.current = group;
    } catch {
      mapRef.current = null;
      layerGroupRef.current = null;
    }

    return () => {
      try {
        mapa?.remove();
      } catch {
        /* jsdom cleanup safe */
      }
      mapRef.current = null;
      layerGroupRef.current = null;
    };
    // Solo monta/desmonta la instancia base del mapa una vez
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const mapa = mapRef.current;
    const group = layerGroupRef.current;
    if (!mapa || !group) return;

    try {
      group.clearLayers();
      const boundsPts: Array<[number, number]> = [];

      if (origenCoords) {
        boundsPts.push(origenCoords);
        const iconOrigen = L.divIcon({
          className: 'omni-tms-origin-icon',
          html: '<div style="background:#0f172a;color:#fff;border-radius:50%;width:26px;height:26px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;border:2px solid #fff;">CD</div>',
          iconSize: [26, 26],
          iconAnchor: [13, 13],
        });
        L.marker(origenCoords, { icon: iconOrigen })
          .bindPopup(`<strong>${escapeHtml(origen?.nombre || 'Almacén Origen')}</strong>`)
          .addTo(group);
      }

      for (const p of paradasValidas) {
        const pt: [number, number] = [p.lat, p.lng];
        boundsPts.push(pt);
        const bg = colorPorEstadoParada(p.estado);
        const iconParada = L.divIcon({
          className: 'omni-tms-stop-icon',
          html: `<div style="background:${bg};color:#fff;border-radius:50%;width:28px;height:28px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,0.35);">${Number(p.secuencia)}</div>`,
          iconSize: [28, 28],
          iconAnchor: [14, 14],
        });
        const popupHtml = [
          `<strong>#${Number(p.secuencia)} · ${escapeHtml(p.etiqueta)}</strong>`,
          `<div>Estado: ${escapeHtml(p.estado)}</div>`,
          p.empaque ? `<div>Empaque: ${escapeHtml(p.empaque)}</div>` : '',
          p.direccion ? `<div>${escapeHtml(p.direccion)}</div>` : '',
        ]
          .filter(Boolean)
          .join('');
        L.marker(pt, { icon: iconParada }).bindPopup(popupHtml).addTo(group);
      }

      if (vehiculoCoords && vehiculo) {
        boundsPts.push(vehiculoCoords);
        const iconVeh = L.divIcon({
          className: 'omni-tms-vehicle-icon',
          html: `<div style="background:#7c3aed;color:#fff;border-radius:12px;padding:2px 6px;font-weight:700;font-size:11px;border:2px solid #fff;white-space:nowrap;">🚚 ${escapeHtml(vehiculo.placa)}</div>`,
          iconSize: [72, 24],
          iconAnchor: [36, 12],
        });
        L.marker(vehiculoCoords, { icon: iconVeh })
          .bindPopup(`<strong>Vehículo ${escapeHtml(vehiculo.placa)}</strong>`)
          .addTo(group);
      }

      if (trazoCoords.length >= 2) {
        L.polyline(trazoCoords, { color: '#2563eb', weight: 4, opacity: 0.82 }).addTo(group);
      }

      if (boundsPts.length >= 2) {
        mapa.fitBounds(L.latLngBounds(boundsPts), { padding: [24, 24], maxZoom: 15 });
      } else if (boundsPts.length === 1) {
        mapa.setView(boundsPts[0], 14);
      }
    } catch {
      /* tolerante a entornos sin layout DOM completo (jsdom) */
    }
  }, [origenCoords, origen?.nombre, paradasValidas, vehiculo, vehiculoCoords, trazoCoords]);

  const enfocarPunto = (lat: number, lng: number) => {
    try {
      mapRef.current?.setView([lat, lng], 15);
    } catch {
      /* noop */
    }
  };

  return (
    <Paper variant="outlined" sx={{ p: 1.5 }} data-testid="mapa-ruta-tms">
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', sm: 'center' }}
        spacing={1}
        sx={{ mb: 1 }}
      >
        <Typography variant="subtitle2" fontWeight={700}>
          {titulo}
        </Typography>
        <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
          {fuentePolilinea && (
            <Chip size="small" variant="outlined" label={`Trazo: ${fuentePolilinea}`} />
          )}
          {vehiculo && vehiculoCoords && (
            <Chip
              size="small"
              color="secondary"
              data-testid="mapa-vehiculo-chip"
              label={`Chofer GPS: ${vehiculo.placa} (${vehiculoCoords[0].toFixed(4)}, ${vehiculoCoords[1].toFixed(4)})`}
              onClick={() => enfocarPunto(vehiculoCoords[0], vehiculoCoords[1])}
            />
          )}
        </Stack>
      </Stack>

      <Box
        ref={containerRef}
        data-testid="mapa-ruta-tms-canvas"
        sx={{
          width: '100%',
          height: altura,
          borderRadius: 1,
          overflow: 'hidden',
          bgcolor: 'action.hover',
          border: '1px solid',
          borderColor: 'divider',
        }}
      />

      {paradasValidas.length > 0 && (
        <Stack
          direction="row"
          spacing={0.75}
          flexWrap="wrap"
          useFlexGap
          sx={{ mt: 1 }}
          data-testid="mapa-ruta-tms-paradas"
        >
          {paradasValidas.map((p) => (
            <Chip
              key={p.id_parada}
              size="small"
              onClick={() => enfocarPunto(p.lat, p.lng)}
              label={`#${p.secuencia} ${p.etiqueta}${p.empaque ? ` · ${p.empaque}` : ''} (${p.estado})`}
              sx={{
                bgcolor: colorPorEstadoParada(p.estado),
                color: '#fff',
                fontWeight: 600,
                '&:hover': { opacity: 0.9 },
              }}
            />
          ))}
        </Stack>
      )}
    </Paper>
  );
}
