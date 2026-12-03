import os
import re
import uuid
from datetime import date as _date

from django.db.models import Prefetch
from django.http import FileResponse
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.idempotency import idempotent
from apps.core.storage import StorageService
from apps.core.viewsets import (
    BaseModelViewSet,
    NulSafeFilterMixin,
    filtrar_ambito_queryset,
    get_empresas_visible,
    validar_uuid_param,
)

from .models import CategoriaGasto, DetalleGasto, Gasto, ReembolsoGasto
from .serializers import (
    CategoriaGastoSerializer,
    DetalleGastoSerializer,
    GastoSerializer,
    ReembolsoGastoSerializer,
)
from .services import (
    GastoError,
    anular_reembolso,
    aprobar_gasto,
    pagar_gasto,
    procesar_pago_reembolso,
    rechazar_gasto,
)

_EXTS_ADJUNTO = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".webp", ".xml", ".xlsx", ".csv"})
_MAX_ADJUNTO_BYTES = 10 * 1024 * 1024
_ESTADOS_GASTO = frozenset({"PENDIENTE_APROBACION", "APROBADO", "RECHAZADO", "REEMBOLSADO", "CONTABILIZADO", "PAGADO"})
_ESTADOS_REEMBOLSO = frozenset({"PENDIENTE", "PAGADO", "ANULADO"})


def _empresas(request):
    return get_empresas_visible(request.user)


def _resolver_caja_y_cuenta(data, empresa):
    """Resuelve y valida `id_caja` o `id_cuenta_bancaria` dentro de la empresa (R-CODE-1)."""
    from apps.finanzas.models import Caja, CuentaBancariaEmpresa

    raw_caja = data.get("id_caja")
    raw_cuenta = data.get("id_cuenta_bancaria")
    if raw_caja and raw_cuenta:
        raise GastoError("No puede indicar caja y cuenta bancaria simultáneamente.")

    caja = None
    cuenta = None
    if raw_caja:
        try:
            uid = uuid.UUID(str(raw_caja).strip())
        except (ValueError, TypeError) as exc:
            raise GastoError("Identificador de caja inválido.") from exc
        try:
            caja = Caja.objects.get(pk=uid, empresa=empresa)
        except Caja.DoesNotExist as exc:
            raise GastoError("Caja no encontrada en la empresa.") from exc

    if raw_cuenta:
        try:
            uid = uuid.UUID(str(raw_cuenta).strip())
        except (ValueError, TypeError) as exc:
            raise GastoError("Identificador de cuenta bancaria inválido.") from exc
        try:
            cuenta = CuentaBancariaEmpresa.objects.get(pk=uid, id_empresa=empresa)
        except CuentaBancariaEmpresa.DoesNotExist as exc:
            raise GastoError("Cuenta bancaria no encontrada en la empresa.") from exc

    return caja, cuenta


class CategoriaGastoViewSet(NulSafeFilterMixin, BaseModelViewSet):  # BUG-03: era viewsets.ModelViewSet
    queryset = CategoriaGasto.objects.all()
    serializer_class = CategoriaGastoSerializer
    search_fields = ["nombre_categoria", "descripcion"]
    ordering_fields = ["nombre_categoria", "fecha_creacion"]
    ordering = ["nombre_categoria"]

    def get_queryset(self):
        # R-CODE-1: filtrar por empresas visibles del usuario autenticado
        return CategoriaGasto.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def activas(self, request):
        """Obtiene solo las categorías activas de las empresas propias"""
        categorias_activas = self.get_queryset().filter(activo=True)
        serializer = self.get_serializer(categorias_activas, many=True)
        return Response(serializer.data)


class GastoViewSet(NulSafeFilterMixin, BaseModelViewSet):  # BUG-03: era viewsets.ModelViewSet
    queryset = Gasto.objects.all()
    serializer_class = GastoSerializer
    search_fields = ["descripcion", "numero_factura"]
    ordering_fields = ["fecha_gasto", "monto", "fecha_creacion"]
    ordering = ["-fecha_gasto"]

    def get_queryset(self):
        # R-CODE-1: filtrar por empresas visibles del usuario autenticado
        qs = (
            Gasto.objects.filter(id_empresa__in=_empresas(self.request))
            .select_related("id_categoria_gasto", "id_proveedor", "id_centro_costo", "id_moneda")
            .prefetch_related(Prefetch("detalles", queryset=DetalleGasto.objects.select_related("id_cuenta_contable")))
        )

        estado_raw = self.request.query_params.get("estado_gasto")
        if estado_raw is not None and estado_raw != "":
            if "\x00" in estado_raw:
                raise ValidationError({"estado_gasto": "Parámetro inválido."})
            estados = [e.strip().upper() for e in estado_raw.split(",") if e.strip()]
            invalidos = [e for e in estados if e not in _ESTADOS_GASTO]
            if invalidos:
                raise ValidationError({"estado_gasto": f"Estado inválido: {', '.join(invalidos)}."})
            if estados:
                qs = qs.filter(estado_gasto__in=estados)

        for param, field in (
            ("id_categoria_gasto", "id_categoria_gasto_id"),
            ("id_centro_costo", "id_centro_costo_id"),
            ("id_proveedor", "id_proveedor_id"),
        ):
            raw_val = self.request.query_params.get(param)
            if raw_val is not None and raw_val != "":
                qs = qs.filter(**{field: validar_uuid_param(raw_val, param)})

        return filtrar_ambito_queryset(qs, self.request)

    def perform_destroy(self, instance):
        if instance.estado_gasto in ("APROBADO", "CONTABILIZADO", "REEMBOLSADO", "PAGADO"):
            raise ValidationError(
                {"estado_gasto": f"No se puede eliminar un gasto en estado {instance.estado_gasto}."}
            )
        instance.delete()

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        """Aprueba un gasto y genera su(s) asiento(s) contable(s) (R-CODE-11).

        La validación de respaldo documental, el enforcement de período fiscal y
        la generación de asientos viven en ``services.aprobar_gasto`` (atómico).
        """
        gasto = self.get_object()
        try:
            aprobar_gasto(gasto, usuario=request.user)
        except GastoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        gasto.refresh_from_db()
        serializer = self.get_serializer(gasto)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def rechazar(self, request, pk=None):
        """Rechaza un gasto pendiente."""
        gasto = self.get_object()
        motivo = request.data.get("motivo", "")
        try:
            rechazar_gasto(gasto, usuario=request.user, motivo=motivo)
        except GastoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        gasto.refresh_from_db()
        serializer = self.get_serializer(gasto)
        return Response(serializer.data)

    @idempotent("gastos:pagar")
    @action(detail=True, methods=["post"], url_path="pagar")
    def pagar(self, request, pk=None):
        """Paga un gasto APROBADO/CONTABILIZADO descontando caja o banco con asiento atómico."""
        gasto = self.get_object()
        fecha_raw = request.data.get("fecha_pago")
        fecha_pago = None
        if fecha_raw:
            try:
                fecha_pago = _date.fromisoformat(str(fecha_raw).strip())
            except ValueError:
                return domain_error_response(
                    GastoError("fecha_pago inválida: use formato YYYY-MM-DD."),
                    status_code=status.HTTP_400_BAD_REQUEST,
                    key="detail",
                )

        try:
            caja, cuenta = _resolver_caja_y_cuenta(request.data, gasto.id_empresa)
            res = pagar_gasto(
                gasto,
                usuario=request.user,
                caja=caja,
                cuenta_bancaria=cuenta,
                referencia=str(request.data.get("referencia") or "").strip(),
                fecha_pago=fecha_pago,
            )
        except GastoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        gasto.refresh_from_db()
        data = self.get_serializer(gasto).data
        data["movimiento_id"] = str(res["movimiento"].pk)
        data["asiento_id"] = str(res["asiento"].pk) if res.get("asiento") else None
        return Response(data)

    @action(
        detail=True,
        methods=["post", "get"],
        url_path="adjunto",
        parser_classes=[MultiPartParser, FormParser],
    )
    def adjunto(self, request, pk=None):
        """Sube (POST) o descarga (GET) el archivo de respaldo del gasto."""
        gasto = self.get_object()

        if request.method == "GET":
            if not gasto.adjunto:
                return Response({"detail": "El gasto no tiene adjunto."}, status=status.HTTP_404_NOT_FOUND)
            nombre = gasto.adjunto_nombre or os.path.basename(gasto.adjunto.name)
            try:
                stream = gasto.adjunto.open("rb")
            except (FileNotFoundError, ValueError):
                return Response({"detail": "El archivo adjunto no está disponible."}, status=status.HTTP_404_NOT_FOUND)
            try:
                resp = FileResponse(stream, as_attachment=True, filename=nombre)
                resp["X-Content-Type-Options"] = "nosniff"
                return resp
            except Exception:
                stream.close()
                raise

        archivo = request.FILES.get("archivo")
        if not archivo:
            return Response({"detail": 'El campo "archivo" es requerido.'}, status=status.HTTP_400_BAD_REQUEST)
        if (archivo.size or 0) > _MAX_ADJUNTO_BYTES:
            return Response(
                {"detail": "El archivo supera el límite máximo permitido de 10 MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_name = str(archivo.name or "adjunto").replace("\\", "/")
        nombre_limpio = re.sub(r"[\x00-\x1f\x7f]", "", os.path.basename(raw_name)).strip() or "adjunto"
        ext = os.path.splitext(nombre_limpio)[1].lower()
        if ext not in _EXTS_ADJUNTO:
            return Response(
                {"detail": f"Extensión '{ext or 'vacía'}' no permitida."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        content_bytes = archivo.read(_MAX_ADJUNTO_BYTES + 1)
        if len(content_bytes) > _MAX_ADJUNTO_BYTES:
            return Response(
                {"detail": "El archivo supera el límite máximo permitido de 10 MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if hasattr(archivo, "seek"):
            archivo.seek(0)

        try:
            StorageService()._validate_magic_bytes(
                content_bytes,
                nombre_limpio,
                content_type=getattr(archivo, "content_type", None),
            )
        except ValueError as exc:
            return domain_error_response(
                exc,
                status_code=status.HTTP_400_BAD_REQUEST,
                key="detail",
                default_message="El archivo adjunto no es válido.",
            )

        if gasto.adjunto:
            gasto.adjunto.delete(save=False)
        safe_name = StorageService._sanitize_filename(nombre_limpio[:120])
        storage_key = f"empresas/{gasto.id_empresa_id}/gastos/{uuid.uuid4().hex}_{safe_name}"
        saved_name = gasto.adjunto.storage.save(storage_key, archivo)
        gasto.adjunto.name = saved_name
        gasto.adjunto_nombre = nombre_limpio[:255]
        gasto.save(update_fields=["adjunto", "adjunto_nombre"])
        gasto.refresh_from_db()
        return Response(self.get_serializer(gasto).data)

    @action(detail=False, methods=["get"])
    def resumen_por_categoria(self, request):
        """Obtiene resumen de gastos por categoría"""
        # R-CODE-1: siempre parte de get_queryset() que ya aplica filtro de empresa propia
        gastos = (
            self.get_queryset()
            .filter(estado_gasto__in=["APROBADO", "REEMBOLSADO", "CONTABILIZADO", "PAGADO"])
            .select_related("id_categoria_gasto")
        )

        empresa_id = request.query_params.get("empresa_id")

        # Agrupar por categoría
        resumen = {}
        for gasto in gastos:
            categoria_id = str(gasto.id_categoria_gasto.id_categoria_gasto)
            if categoria_id not in resumen:
                resumen[categoria_id] = {
                    "categoria_nombre": gasto.id_categoria_gasto.nombre_categoria,
                    "total_gastos": 0,
                    "cantidad_gastos": 0,
                }

            resumen[categoria_id]["total_gastos"] += gasto.monto
            resumen[categoria_id]["cantidad_gastos"] += 1

        return Response(
            {
                "empresa_id": empresa_id,
                "resumen_por_categoria": list(resumen.values()),
                "total_general": sum(r["total_gastos"] for r in resumen.values()),
            }
        )

    @action(detail=False, methods=["get"])
    def pendientes_aprobacion(self, request):
        """Obtiene gastos pendientes de aprobación de las empresas propias"""
        # R-CODE-1: get_queryset() ya aplica filtro de empresa; nunca self.queryset
        gastos_pendientes = self.get_queryset().filter(estado_gasto="PENDIENTE_APROBACION")
        serializer = self.get_serializer(gastos_pendientes, many=True)
        return Response(serializer.data)


class ReembolsoGastoViewSet(NulSafeFilterMixin, BaseModelViewSet):  # BUG-03: era viewsets.ModelViewSet
    queryset = ReembolsoGasto.objects.all()
    serializer_class = ReembolsoGastoSerializer

    def get_queryset(self):
        # R-CODE-1
        qs = ReembolsoGasto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_gasto", "id_caja", "id_cuenta_bancaria", "id_moneda"
        )
        estado_raw = self.request.query_params.get("estado_reembolso")
        if estado_raw is not None and estado_raw != "":
            if "\x00" in estado_raw:
                raise ValidationError({"estado_reembolso": "Parámetro inválido."})
            est = estado_raw.strip().upper()
            if est not in _ESTADOS_REEMBOLSO:
                raise ValidationError({"estado_reembolso": f"Estado inválido: {est}."})
            qs = qs.filter(estado_reembolso=est)

        gasto_raw = self.request.query_params.get("id_gasto")
        if gasto_raw is not None and gasto_raw != "":
            qs = qs.filter(id_gasto_id=validar_uuid_param(gasto_raw, "id_gasto"))
        return qs

    search_fields = ["id_gasto__descripcion"]
    ordering_fields = ["fecha_reembolso", "monto_reembolso", "fecha_creacion"]
    ordering = ["-fecha_reembolso"]

    @idempotent("gastos:procesar-reembolso")
    @action(detail=True, methods=["post"])
    def procesar_pago(self, request, pk=None):
        """Procesa atómicamente el pago de un reembolso, descontando caja/banco si aplica."""
        reembolso = self.get_object()
        try:
            caja, cuenta = _resolver_caja_y_cuenta(request.data, reembolso.id_empresa)
            procesar_pago_reembolso(
                reembolso,
                usuario=request.user,
                caja=caja,
                cuenta_bancaria=cuenta,
                referencia=str(request.data.get("referencia") or "").strip(),
            )
        except GastoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)

        reembolso.refresh_from_db()
        serializer = self.get_serializer(reembolso)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula un reembolso"""
        reembolso = self.get_object()
        try:
            anular_reembolso(reembolso)
        except GastoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)

        reembolso.refresh_from_db()
        serializer = self.get_serializer(reembolso)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def pendientes_pago(self, request):
        """Obtiene reembolsos pendientes de pago (solo empresa propia — R-CODE-1)."""
        # R-CODE-1: get_queryset() ya filtra por empresa visible; nunca self.queryset
        reembolsos_pendientes = self.get_queryset().filter(estado_reembolso="PENDIENTE")
        serializer = self.get_serializer(reembolsos_pendientes, many=True)
        return Response(serializer.data)


class DetalleGastoViewSet(NulSafeFilterMixin, BaseModelViewSet):
    """Líneas de imputación contable de un gasto (ExpenseLine)."""

    queryset = DetalleGasto.objects.all()
    serializer_class = DetalleGastoSerializer
    ordering_fields = ["monto"]

    def get_queryset(self):
        # R-CODE-1: el detalle se acota por la empresa del gasto padre.
        qs = DetalleGasto.objects.filter(id_gasto__id_empresa__in=_empresas(self.request))
        gasto_raw = self.request.query_params.get("id_gasto")
        if gasto_raw is not None and gasto_raw != "":
            qs = qs.filter(id_gasto_id=validar_uuid_param(gasto_raw, "id_gasto"))
        return qs

    def perform_destroy(self, instance):
        if instance.id_gasto.estado_gasto in ("APROBADO", "CONTABILIZADO", "REEMBOLSADO", "PAGADO"):
            raise ValidationError(
                {"id_gasto": f"No se pueden eliminar líneas de un gasto en estado {instance.id_gasto.estado_gasto}."}
            )
        instance.delete()
