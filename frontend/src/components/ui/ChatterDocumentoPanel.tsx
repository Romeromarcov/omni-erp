import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  Divider,
  List,
  ListItem,
  ListItemText,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import ChatOutlined from '@mui/icons-material/ChatOutlined';
import EmailOutlined from '@mui/icons-material/EmailOutlined';
import SendOutlined from '@mui/icons-material/SendOutlined';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { chatterKeys } from '../../lib/queryKeys';
import { mensajeDeError } from '../../utils/api';
import {
  chatterService,
  type PlantillaWhatsApp,
  type TipoDocumentoChatter,
} from '../../services/chatterService';
import SectionTitle from './SectionTitle';
import StatusChip from './StatusChip';

interface ChatterDocumentoPanelProps {
  tipoDocumento: TipoDocumentoChatter;
  documentoId: string;
  empresaId?: string;
  telefonoDefault?: string;
  emailDefault?: string;
  referenciaDocumento?: string;
}

const PLANTILLAS_WHATSAPP: Array<{ value: PlantillaWhatsApp; label: string }> = [
  { value: 'libre', label: 'Mensaje libre' },
  { value: 'cotizacion', label: 'Seguimiento de Cotización' },
  { value: 'cobranza', label: 'Aviso / Cobranza' },
  { value: 'tracking', label: 'Despacho / Tracking' },
];

function esEmailSeguro(email: string): boolean {
  return /^[^\s@\r\n]+@[^\s@\r\n]+\.[^\s@\r\n]+$/.test(email.trim());
}

export default function ChatterDocumentoPanel({
  tipoDocumento,
  documentoId,
  empresaId,
  telefonoDefault = '',
  emailDefault = '',
  referenciaDocumento = '',
}: ChatterDocumentoPanelProps) {
  const queryClient = useQueryClient();
  const feedback = useContext(FeedbackContext);

  const [canalTab, setCanalTab] = useState<'NOTA' | 'WHATSAPP' | 'EMAIL'>('NOTA');
  const [cuerpo, setCuerpo] = useState('');
  const [telefono, setTelefono] = useState(telefonoDefault);
  const [plantilla, setPlantilla] = useState<PlantillaWhatsApp>('libre');
  const [emailDestino, setEmailDestino] = useState(emailDefault);
  const [asuntoEmail, setAsuntoEmail] = useState(
    referenciaDocumento ? `Documento ${referenciaDocumento}` : 'Notificación de documento',
  );
  const [errorMsg, setErrorMsg] = useState('');

  const { data: mensajes = [], isLoading } = useQuery({
    queryKey: chatterKeys.porDocumento(tipoDocumento, documentoId, empresaId || null),
    queryFn: () => chatterService.list(tipoDocumento, documentoId, empresaId || undefined),
    enabled: Boolean(documentoId),
    retry: false,
  });

  const enviarMutation = useMutation({
    mutationFn: async () => {
      if (canalTab === 'WHATSAPP') {
        if (!telefono.trim()) {
          throw new Error('Ingrese el teléfono destinatario para WhatsApp.');
        }
        return chatterService.enviarWhatsApp({
          id_empresa: empresaId || undefined,
          tipo_documento: tipoDocumento,
          documento_id: documentoId,
          telefono: telefono.trim(),
          plantilla,
          cuerpo: cuerpo.trim(),
          contexto: referenciaDocumento ? { referencia: referenciaDocumento } : {},
        });
      }
      if (!cuerpo.trim()) {
        throw new Error('Escriba el contenido del mensaje.');
      }
      if (canalTab === 'EMAIL') {
        if (!esEmailSeguro(emailDestino)) {
          throw new Error('Ingrese un correo electrónico válido.');
        }
        return chatterService.crearMensaje({
          id_empresa: empresaId || undefined,
          tipo_documento: tipoDocumento,
          documento_id: documentoId,
          canal: 'EMAIL',
          es_nota_interna: false,
          cuerpo: `Para: ${emailDestino.trim()} | Asunto: ${asuntoEmail.trim()}\n${cuerpo.trim()}`,
        });
      }
      return chatterService.crearMensaje({
        id_empresa: empresaId || undefined,
        tipo_documento: tipoDocumento,
        documento_id: documentoId,
        canal: 'IN_APP',
        es_nota_interna: true,
        cuerpo: cuerpo.trim(),
      });
    },
    onSuccess: (msg) => {
      setErrorMsg('');
      setCuerpo('');
      void queryClient.invalidateQueries({
        queryKey: chatterKeys.porDocumento(tipoDocumento, documentoId, empresaId || null),
      });
      feedback?.snackbar.success(
        msg.canal === 'WHATSAPP'
          ? `WhatsApp procesado (${msg.estado_envio}).`
          : msg.canal === 'EMAIL'
            ? 'Envío por correo registrado en chatter.'
            : 'Nota interna registrada.',
      );
    },
    onError: (err: unknown) => {
      setErrorMsg(mensajeDeError(err, 'No se pudo registrar el mensaje en el chatter.'));
    },
  });

  const mailtoUrl =
    canalTab === 'EMAIL' && esEmailSeguro(emailDestino)
      ? `mailto:${encodeURIComponent(emailDestino.trim())}?subject=${encodeURIComponent(asuntoEmail.replace(/[\r\n]/g, ' ').trim())}&body=${encodeURIComponent(cuerpo.trim())}`
      : undefined;

  return (
    <Card sx={{ p: 3, mt: 2 }}>
      <SectionTitle>Chatter del Documento (Notas / WhatsApp / Email)</SectionTitle>
      <Tabs value={canalTab} onChange={(_, v: 'NOTA' | 'WHATSAPP' | 'EMAIL') => setCanalTab(v)} sx={{ mb: 2 }}>
        <Tab icon={<ChatOutlined fontSize="small" />} iconPosition="start" label="Nota Interna" value="NOTA" />
        <Tab icon={<SendOutlined fontSize="small" />} iconPosition="start" label="WhatsApp" value="WHATSAPP" />
        <Tab icon={<EmailOutlined fontSize="small" />} iconPosition="start" label="Email" value="EMAIL" />
      </Tabs>

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg('')}>
          {errorMsg}
        </Alert>
      )}

      <Stack spacing={1.5} sx={{ mb: 2 }}>
        {canalTab === 'WHATSAPP' && (
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
            <TextField
              size="small"
              label="Teléfono WhatsApp (E.164 o local VE)"
              placeholder="+584141234567"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              fullWidth
            />
            <TextField
              select
              size="small"
              label="Plantilla WhatsApp"
              value={plantilla}
              onChange={(e) => setPlantilla(e.target.value as PlantillaWhatsApp)}
              sx={{ minWidth: 220 }}
            >
              {PLANTILLAS_WHATSAPP.map((p) => (
                <MenuItem key={p.value} value={p.value}>
                  {p.label}
                </MenuItem>
              ))}
            </TextField>
          </Stack>
        )}

        {canalTab === 'EMAIL' && (
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
            <TextField
              size="small"
              type="email"
              label="Correo destinatario"
              value={emailDestino}
              onChange={(e) => setEmailDestino(e.target.value)}
              fullWidth
            />
            <TextField
              size="small"
              label="Asunto"
              value={asuntoEmail}
              onChange={(e) => setAsuntoEmail(e.target.value)}
              fullWidth
            />
          </Stack>
        )}

        <TextField
          size="small"
          multiline
          minRows={2}
          label={
            canalTab === 'NOTA'
              ? 'Escribe una nota interna…'
              : canalTab === 'WHATSAPP'
                ? 'Mensaje WhatsApp'
                : 'Cuerpo del correo'
          }
          value={cuerpo}
          onChange={(e) => setCuerpo(e.target.value)}
          fullWidth
        />

        <Stack direction="row" spacing={1} justifyContent="flex-end">
          {mailtoUrl && (
            <Button component="a" href={mailtoUrl} variant="outlined" size="small" startIcon={<EmailOutlined />}>
              Abrir cliente Email
            </Button>
          )}
          <Button
            variant="contained"
            size="small"
            startIcon={<SendOutlined />}
            onClick={() => enviarMutation.mutate()}
            disabled={enviarMutation.isPending}
          >
            {canalTab === 'WHATSAPP'
              ? 'Enviar WhatsApp'
              : canalTab === 'EMAIL'
                ? 'Registrar Email'
                : 'Publicar Nota'}
          </Button>
        </Stack>
      </Stack>

      <Divider sx={{ my: 1.5 }} />

      {isLoading ? (
        <Typography variant="body2" color="text.secondary">
          Cargando historial…
        </Typography>
      ) : mensajes.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No hay mensajes ni envíos registrados aún en este documento.
        </Typography>
      ) : (
        <List dense>
          {mensajes.map((m) => (
            <ListItem key={m.id_mensaje} divider alignItems="flex-start">
              <ListItemText
                primary={
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap', mb: 0.5 }}>
                    <Chip size="small" label={m.canal} color={m.canal === 'WHATSAPP' ? 'success' : 'default'} />
                    <StatusChip value={m.estado_envio} />
                    <Typography variant="caption" color="text.secondary">
                      {m.autor_username || 'Sistema'} · {new Date(m.fecha_creacion).toLocaleString()}
                    </Typography>
                  </Box>
                }
                secondary={
                  <Typography variant="body2" sx={{ whiteSpace: 'pre-line' }}>
                    {m.cuerpo}
                  </Typography>
                }
              />
            </ListItem>
          ))}
        </List>
      )}
    </Card>
  );
}
