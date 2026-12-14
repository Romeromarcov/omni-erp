"""Vistas REST SENIAT 360°: Retenciones IVA (.txt/PDF), ISLR (.xml/PDF), Imprenta Digital, IGTF/ITF y Libro Art. 177."""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DataError, IntegrityError, transaction
from django.db.models import Prefetch
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.compras.models import FacturaCompra
from apps.contabilidad.services import AsientoError
from apps.core.exceptions import domain_error_response
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess, IsMfaEnrolledIfRequired
from apps.core.idempotency import idempotent
from apps.core.models import Contacto, Sucursal
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    EmpresaInjectMixin,
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    get_empresas_visible,
    validar_uuid_param,
)
from apps.localizacion_ve.imprenta_digital import (
    ImprentaDigitalError,
    anular_en_imprenta_digital,
    emitir_en_imprenta_digital,
)
from apps.ventas.models import FacturaFiscal

from .catalogo_islr_seniat import cargar_catalogo_islr_seniat
from .catalogo_municipal_ve import cargar_catalogo_actividades_municipales
from .models import (
    ActividadEconomicaMunicipal,
    ComprobanteRetencionISLR,
    ComprobanteRetencionIVA,
    ComprobanteRetencionMunicipal,
    ConceptoRetencionISLR,
    DeclaracionIVA,
    DocumentoImprentaDigital,
    LineaComprobanteRetencionIVA,
    UnidadTributaria,
)
from .serializers_seniat import (
    ActividadEconomicaMunicipalSerializer,
    CalcularDeclaracionIVAInputSerializer,
    CalcularIGTFITFInputSerializer,
    ComprobanteRetencionISLRSerializer,
    ComprobanteRetencionIVASerializer,
    ComprobanteRetencionMunicipalSerializer,
    ConceptoRetencionISLRSerializer,
    DeclaracionIVASerializer,
    DocumentoImprentaDigitalSerializer,
    EmitirComprobanteIVAAgrupadoInputSerializer,
    EmitirImprentaDigitalInputSerializer,
    EmitirRetencionISLRInputSerializer,
    EmitirRetencionIVAInputSerializer,
    RegistrarRetencionMunicipalInputSerializer,
    UnidadTributariaSerializer,
)
from .services_declaracion_iva import calcular_declaracion_iva, contabilizar_declaracion_iva
from .services_retenciones import (
    RetencionFiscalError,
    anular_retencion_islr,
    anular_retencion_iva,
    anular_retencion_municipal,
    calcular_igtf_y_itf_bancario,
    emitir_retencion_islr,
    emitir_retencion_iva,
    generar_libro_inventario_art177,
    generar_pdf_arc_anual,
    generar_pdf_comprobante_retencion_islr,
    generar_pdf_comprobante_retencion_iva,
    generar_pdf_comprobante_retencion_municipal,
    generar_txt_retenciones_iva_seniat,
    generar_txt_retenciones_municipales,
    generar_xml_retenciones_islr_seniat,
    registrar_comprobante_iva_agrupado,
    registrar_retencion_municipal,
)
from .views_libros import _resolver_empresa, _resolver_rango


def _resolver_empresa_mutacion(user, raw_empresa_id=None):
    empresas = get_empresas_visible(user)
    if raw_empresa_id:
        uid = validar_uuid_param(str(raw_empresa_id), "id_empresa")
        empresa = empresas.filter(pk=uid).first()
        if empresa is None:
            raise ValidationError({"id_empresa": "Empresa no encontrada o sin acceso."})
        return empresa
    empresa = empresas.first()
    if empresa is None:
        raise ValidationError({"id_empresa": "No tiene una empresa activa asignada."})
    return empresa


def _no_nul(valor: str | None, campo: str) -> str | None:
    if valor is None or valor == "":
        return None
    if "\x00" in str(valor):
        raise ValidationError({campo: "Parámetro inválido."})
    return str(valor).strip()


def _safe_filename(nombre: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(nombre or "archivo"))


class ConceptoRetencionISLRViewSet(NulSafeFilterMixin, viewsets.ReadOnlyModelViewSet):
    """Catálogo global Decreto 1808 de conceptos de retención ISLR."""

    queryset = ConceptoRetencionISLR.objects.filter(activo=True).order_by("codigo")
    serializer_class = ConceptoRetencionISLRSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    rbac_modulo = "fiscal"
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["codigo", "nombre", "tipo_persona_fiscal"]
    ordering_fields = ["codigo", "porcentaje_retencion"]
    ordering = ["codigo"]

    def get_queryset(self):
        qs = super().get_queryset()
        tipo = _no_nul(self.request.query_params.get("tipo_persona_fiscal"), "tipo_persona_fiscal")
        if tipo:
            qs = qs.filter(tipo_persona_fiscal=tipo.upper())
        return qs

    @idempotent(scope="fiscal:catalogo_islr_seniat")
    @action(
        detail=False,
        methods=["post"],
        url_path="cargar-catalogo-seniat",
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cargar_catalogo_seniat(self, request):
        """Siembra idempotentemente los 87 conceptos oficiales ISLR SENIAT (001..087)."""
        raw_emp = request.data.get("id_empresa") if isinstance(request.data, dict) else None
        empresa = _resolver_empresa_mutacion(request.user, raw_emp)
        raw_sob = request.data.get("sobrescribir", False) if isinstance(request.data, dict) else False
        sobrescribir = raw_sob is True or (isinstance(raw_sob, str) and raw_sob.strip().lower() in ("true", "1"))
        resultado = cargar_catalogo_islr_seniat(empresa, sobrescribir_existentes=sobrescribir)
        return Response(resultado, status=status.HTTP_200_OK)


class UnidadTributariaViewSet(
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    BaseModelViewSet,
):
    """Histórico de valores de Unidad Tributaria (SENIAT) por vigencia y empresa."""

    queryset = UnidadTributaria.objects.all()
    serializer_class = UnidadTributariaSerializer
    pagination_class = PageNumberPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["fecha_vigencia", "valor"]
    ordering = ["-fecha_vigencia"]

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .order_by("-fecha_vigencia")
        )

    def perform_create(self, serializer) -> None:
        try:
            with transaction.atomic():
                super().perform_create(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {
                    "fecha_vigencia": "Ya existe una Unidad Tributaria registrada para esta fecha de vigencia en la empresa."
                }
            ) from exc

    def perform_update(self, serializer) -> None:
        try:
            with transaction.atomic():
                super().perform_update(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {
                    "fecha_vigencia": "Ya existe una Unidad Tributaria registrada para esta fecha de vigencia en la empresa."
                }
            ) from exc


class ComprobanteRetencionIVAViewSet(NulSafeFilterMixin, ActiveFilterMixin, viewsets.ReadOnlyModelViewSet):
    """Comprobantes de Retención IVA: emisión, anulación, PDF y exportador TXT 16 columnas SENIAT."""

    queryset = ComprobanteRetencionIVA.objects.all()
    serializer_class = ComprobanteRetencionIVASerializer
    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    modulo_requerido = "fiscal"
    rbac_modulo = "fiscal"
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["numero_comprobante", "numero_documento", "contacto__nombre", "contacto__rif"]
    ordering_fields = ["fecha_emision", "numero_comprobante", "monto_retenido"]
    ordering = ["-fecha_emision", "-numero_comprobante"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .select_related("contacto", "id_empresa")
            .prefetch_related(
                Prefetch(
                    "lineas",
                    queryset=LineaComprobanteRetencionIVA.objects.filter(activo=True).order_by(
                        "orden", "fecha_creacion"
                    ),
                )
            )
        )
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        periodo = _no_nul(self.request.query_params.get("periodo"), "periodo")
        if periodo:
            qs = qs.filter(periodo_impositivo=periodo)
        quincena_raw = _no_nul(self.request.query_params.get("quincena"), "quincena")
        if quincena_raw:
            if quincena_raw not in ("1", "2"):
                raise ValidationError({"quincena": "La quincena debe ser 1 o 2."})
            qs = qs.filter(quincena=int(quincena_raw))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        tipo_op = _no_nul(self.request.query_params.get("tipo_operacion"), "tipo_operacion")
        if tipo_op:
            qs = qs.filter(tipo_operacion=tipo_op.upper())
        return qs

    @idempotent(scope="fiscal:ret_iva")
    @action(
        detail=False,
        methods=["post"],
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def emitir(self, request):
        """Emite atómicamente un Comprobante de Retención de IVA."""
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "El cuerpo de la petición debe ser un objeto JSON."})
        inp = EmitirRetencionIVAInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))

        contacto = Contacto.objects.filter(pk=vd["contacto"], id_empresa=empresa, activo=True).first()
        if contacto is None:
            raise ValidationError({"contacto": "Contacto no encontrado en la empresa activa."})

        fc = None
        if vd.get("factura_compra"):
            fc = FacturaCompra.objects.filter(pk=vd["factura_compra"], id_empresa=empresa, activo=True).first()
            if fc is None:
                raise ValidationError({"factura_compra": "Factura de compra no encontrada en la empresa activa."})

        fv = None
        if vd.get("factura_venta"):
            fv = FacturaFiscal.objects.filter(pk=vd["factura_venta"], id_empresa=empresa, activo=True).first()
            if fv is None:
                raise ValidationError({"factura_venta": "Factura fiscal no encontrada en la empresa activa."})

        try:
            comp = emitir_retencion_iva(
                empresa=empresa,
                contacto=contacto,
                fecha_emision=vd.get("fecha_emision") or timezone.localdate(),
                numero_documento=vd["numero_documento"],
                base_imponible=vd["base_imponible"],
                monto_total_documento=vd.get("monto_total_documento"),
                monto_exento=vd.get("monto_exento", 0),
                alicuota_iva=vd.get("alicuota_iva", 16),
                monto_iva=vd.get("monto_iva"),
                porcentaje_retencion=vd.get("porcentaje_retencion"),
                numero_control=vd.get("numero_control", ""),
                numero_documento_afectado=vd.get("numero_documento_afectado", "0"),
                tipo_operacion=vd.get("tipo_operacion", "COMPRA"),
                tipo_transaccion=vd.get("tipo_transaccion", "01"),
                factura_compra=fc,
                factura_venta=fv,
                numero_comprobante=vd.get("numero_comprobante") or None,
                quincena=vd.get("quincena"),
                validar_formato_14_digitos=bool(vd.get("validar_formato_14_digitos", False)),
                usuario=request.user,
            )
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except (RetencionFiscalError, ValueError, DjangoValidationError, IntegrityError, DataError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionIVASerializer(comp).data, status=status.HTTP_201_CREATED)

    @idempotent(scope="fiscal:ret_iva_agrupada")
    @action(
        detail=False,
        methods=["post"],
        url_path="emitir-agrupado",
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def emitir_agrupado(self, request):
        """Emite un Comprobante de Retención IVA quincenal agrupado (multi-factura y/o multi-alícuota)."""
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "El cuerpo de la petición debe ser un objeto JSON."})
        inp = EmitirComprobanteIVAAgrupadoInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))

        contacto = Contacto.objects.filter(pk=vd["contacto"], id_empresa=empresa, activo=True).first()
        if contacto is None:
            raise ValidationError({"contacto": "Contacto no encontrado en la empresa activa."})

        try:
            comp = registrar_comprobante_iva_agrupado(
                empresa=empresa,
                contacto=contacto,
                lineas=list(vd["lineas"]),
                fecha_emision=vd.get("fecha_emision") or timezone.localdate(),
                tipo_operacion=vd.get("tipo_operacion", "COMPRA"),
                quincena=vd.get("quincena"),
                porcentaje_retencion=vd.get("porcentaje_retencion"),
                numero_comprobante=vd.get("numero_comprobante") or None,
                validar_formato_14_digitos=bool(vd.get("validar_formato_14_digitos", False)),
                usuario=request.user,
            )
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except (RetencionFiscalError, ValueError, DjangoValidationError, IntegrityError, DataError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionIVASerializer(comp).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula lógicamente un Comprobante de Retención IVA."""
        comp = self.get_object()
        try:
            anulado = anular_retencion_iva(comp, usuario=request.user)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionIVASerializer(anulado).data)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        """Descarga PDF del comprobante de retención IVA."""
        comp = self.get_object()
        contenido = generar_pdf_comprobante_retencion_iva(comp)
        fname = _safe_filename(f"retencion_iva_{comp.numero_comprobante}.pdf")
        resp = HttpResponse(contenido, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp

    @action(detail=False, methods=["get"], url_path="exportar-txt")
    def exportar_txt(self, request):
        """Exporta relación TXT SENIAT de 16 columnas para el período ?periodo=AAAAMM[&quincena=1|2]."""
        emp_id = request.query_params.get("id_empresa") or request.query_params.get("empresa")
        empresa = _resolver_empresa_mutacion(request.user, emp_id)
        periodo = _no_nul(request.query_params.get("periodo"), "periodo") or f"{timezone.localdate():%Y%m}"
        quincena_raw = _no_nul(request.query_params.get("quincena"), "quincena")
        quincena_val: int | None = None
        if quincena_raw:
            if quincena_raw not in ("1", "2"):
                raise ValidationError({"quincena": "La quincena debe ser 1 o 2."})
            quincena_val = int(quincena_raw)
        try:
            txt = generar_txt_retenciones_iva_seniat(empresa, periodo, quincena=quincena_val)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        sufijo_q = f"_Q{quincena_val}" if quincena_val else ""
        fname = _safe_filename(f"retenciones_iva_{periodo}{sufijo_q}.txt")
        resp = HttpResponse(txt, content_type="text/plain; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp


class ComprobanteRetencionISLRViewSet(NulSafeFilterMixin, ActiveFilterMixin, viewsets.ReadOnlyModelViewSet):
    """Comprobantes de Retención ISLR (Decreto 1808): emisión, anulación, PDF y exportador XML SENIAT."""

    queryset = ComprobanteRetencionISLR.objects.all()
    serializer_class = ComprobanteRetencionISLRSerializer
    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    modulo_requerido = "fiscal"
    rbac_modulo = "fiscal"
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["numero_comprobante", "numero_factura", "contacto__nombre", "concepto__codigo"]
    ordering_fields = ["fecha_emision", "numero_comprobante", "monto_retenido"]
    ordering = ["-fecha_emision", "-numero_comprobante"]

    def get_queryset(self):
        qs = super().get_queryset().select_related("contacto", "concepto", "id_empresa")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        periodo = _no_nul(self.request.query_params.get("periodo"), "periodo")
        if periodo:
            qs = qs.filter(periodo_impositivo=periodo)
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        tipo_op = _no_nul(self.request.query_params.get("tipo_operacion"), "tipo_operacion")
        if tipo_op:
            qs = qs.filter(tipo_operacion=tipo_op.upper())
        return qs

    @idempotent(scope="fiscal:ret_islr")
    @action(
        detail=False,
        methods=["post"],
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def emitir(self, request):
        """Emite atómicamente un Comprobante de Retención ISLR (Decreto 1808)."""
        inp = EmitirRetencionISLRInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))

        contacto = Contacto.objects.filter(pk=vd["contacto"], id_empresa=empresa, activo=True).first()
        if contacto is None:
            raise ValidationError({"contacto": "Contacto no encontrado en la empresa activa."})

        concepto = ConceptoRetencionISLR.objects.filter(pk=vd["concepto"], activo=True).first()
        if concepto is None:
            raise ValidationError({"concepto": "Concepto ISLR no encontrado o inactivo."})

        fc = None
        if vd.get("factura_compra"):
            fc = FacturaCompra.objects.filter(pk=vd["factura_compra"], id_empresa=empresa, activo=True).first()
            if fc is None:
                raise ValidationError({"factura_compra": "Factura de compra no encontrada en la empresa activa."})

        fv = None
        if vd.get("factura_venta"):
            fv = FacturaFiscal.objects.filter(pk=vd["factura_venta"], id_empresa=empresa, activo=True).first()
            if fv is None:
                raise ValidationError({"factura_venta": "Factura fiscal no encontrada en la empresa activa."})

        try:
            comp = emitir_retencion_islr(
                empresa=empresa,
                contacto=contacto,
                concepto=concepto,
                fecha_emision=vd.get("fecha_emision") or timezone.localdate(),
                numero_factura=vd["numero_factura"],
                monto_operacion=vd["monto_operacion"],
                numero_control=vd.get("numero_control", ""),
                tipo_operacion=vd.get("tipo_operacion", "COMPRA"),
                factura_compra=fc,
                factura_venta=fv,
                numero_comprobante=vd.get("numero_comprobante") or None,
                valor_ut=vd.get("valor_ut"),
                omitir_exencion=bool(vd.get("omitir_exencion", False)),
                usuario=request.user,
            )
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except (RetencionFiscalError, ValueError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionISLRSerializer(comp).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula lógicamente un Comprobante de Retención ISLR."""
        comp = self.get_object()
        try:
            anulado = anular_retencion_islr(comp, usuario=request.user)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionISLRSerializer(anulado).data)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        """Descarga PDF del comprobante de retención ISLR."""
        comp = self.get_object()
        contenido = generar_pdf_comprobante_retencion_islr(comp)
        fname = _safe_filename(f"retencion_islr_{comp.numero_comprobante}.pdf")
        resp = HttpResponse(contenido, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp

    @action(detail=False, methods=["get"], url_path="exportar-xml")
    def exportar_xml(self, request):
        """Exporta XML SENIAT de retenciones ISLR para ?periodo=AAAAMM."""
        emp_id = request.query_params.get("id_empresa") or request.query_params.get("empresa")
        empresa = _resolver_empresa_mutacion(request.user, emp_id)
        periodo = _no_nul(request.query_params.get("periodo"), "periodo") or f"{timezone.localdate():%Y%m}"
        try:
            xml_str = generar_xml_retenciones_islr_seniat(empresa, periodo)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        xml_bytes = xml_str.encode("iso-8859-1", errors="replace")
        resp = HttpResponse(xml_bytes, content_type="application/xml; charset=iso-8859-1")
        fname = _safe_filename(f"retenciones_islr_{periodo}.xml")
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp

    @action(detail=False, methods=["get"], url_path="arc-anual-pdf")
    def arc_anual_pdf(self, request):
        """Genera el Certificado Anual ARC de ISLR (PDF ReportLab — Art. 24 Decreto 1.808)."""
        emp_id = request.query_params.get("id_empresa") or request.query_params.get("empresa")
        empresa = _resolver_empresa_mutacion(request.user, emp_id)

        anio_raw = _no_nul(request.query_params.get("anio") or request.query_params.get("year"), "anio")
        if anio_raw:
            try:
                anio = int(anio_raw)
            except ValueError as exc:
                raise ValidationError({"anio": "El año fiscal debe ser un entero de 4 dígitos."}) from exc
        else:
            anio = timezone.localdate().year

        rif_sujeto = _no_nul(
            request.query_params.get("rif_sujeto") or request.query_params.get("tercero_rif"),
            "rif_sujeto",
        )
        contacto_raw = _no_nul(request.query_params.get("contacto"), "contacto")
        contacto_uid = validar_uuid_param(contacto_raw, "contacto") if contacto_raw else None
        prov_raw = _no_nul(request.query_params.get("proveedor_id"), "proveedor_id")
        prov_uid = validar_uuid_param(prov_raw, "proveedor_id") if prov_raw else None

        try:
            pdf_bytes = generar_pdf_arc_anual(
                empresa,
                anio,
                rif_sujeto=rif_sujeto,
                contacto_id=contacto_uid,
                proveedor_id=prov_uid,
            )
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)

        etiqueta = rif_sujeto or contacto_uid or prov_uid or "sujeto"
        fname = _safe_filename(f"arc_islr_{anio}_{etiqueta}.pdf")
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp


class DocumentoImprentaDigitalViewSet(NulSafeFilterMixin, ActiveFilterMixin, viewsets.ReadOnlyModelViewSet):
    """Emisión y anulación ante Imprenta Digital SENIAT (Providencia 000102/000121)."""

    queryset = DocumentoImprentaDigital.objects.all()
    serializer_class = DocumentoImprentaDigitalSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    rbac_modulo = "fiscal"
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["referencia_documento", "numero_control_asignado", "codigo_validacion"]
    ordering_fields = ["emitido_en", "tipo_documento", "estado"]
    ordering = ["-emitido_en"]

    def get_queryset(self):
        qs = super().get_queryset().filter(id_empresa__in=get_empresas_visible(self.request.user))
        tipo_doc = _no_nul(self.request.query_params.get("tipo_documento"), "tipo_documento")
        if tipo_doc:
            qs = qs.filter(tipo_documento=tipo_doc.upper())
        return qs

    @idempotent(scope="fiscal:imprenta_digital")
    @action(
        detail=False,
        methods=["post"],
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def emitir(self, request):
        """Emite documento ante la Imprenta Digital configurada (Simulado o Unidigital)."""
        inp = EmitirImprentaDigitalInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))
        try:
            doc = emitir_en_imprenta_digital(
                empresa=empresa,
                tipo_documento=vd["tipo_documento"],
                referencia_documento=vd["referencia_documento"],
                payload=vd.get("payload"),
                proveedor_override=vd.get("proveedor"),
            )
        except (ImprentaDigitalError, ValueError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(DocumentoImprentaDigitalSerializer(doc).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula una emisión fiscal previa ante la Imprenta Digital."""
        doc = self.get_object()
        motivo = str(request.data.get("motivo") or "") if isinstance(request.data, dict) else ""
        try:
            anulado = anular_en_imprenta_digital(doc, motivo=motivo)
        except (ImprentaDigitalError, ValueError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(DocumentoImprentaDigitalSerializer(anulado).data)


class LibroInventarioArt177View(APIView):
    """GET /api/fiscal/libro-inventario-art177/?empresa=<uuid>&periodo=YYYY-MM."""

    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    rbac_modulo = "fiscal"
    modulo_activo = "fiscal"

    def get(self, request):
        empresa, err = _resolver_empresa(request)
        if err:
            return err
        inicio, fin, err = _resolver_rango(request)
        if err:
            return err
        try:
            data = generar_libro_inventario_art177(empresa, inicio, fin)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(data)


class CalcularIGTFITFView(APIView):
    """POST /api/fiscal/calcular-igtf-itf/ — desglosa IGTF 3% (divisa) e ITF bancario 2% (SPE)."""

    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    rbac_modulo = "fiscal"
    rbac_accion = "VER"
    modulo_activo = "fiscal"

    def post(self, request):
        inp = CalcularIGTFITFInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        try:
            res = calcular_igtf_y_itf_bancario(
                vd["monto"],
                vd["moneda_iso"],
                es_contribuyente_especial=bool(vd.get("es_contribuyente_especial", False)),
                es_debito_bancario=bool(vd.get("es_debito_bancario", False)),
                alicuota_igtf=vd.get("alicuota_igtf", 3),
                alicuota_itf=vd.get("alicuota_itf", 2),
            )
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(res)


class DeclaracionIVAViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseReadOnlyViewSet):
    """Liquidación y Declaración Mensual de IVA (Forma 30 SENIAT)."""

    queryset = DeclaracionIVA.objects.all()
    serializer_class = DeclaracionIVASerializer
    rbac_modulo = "fiscal"
    ordering = ["-anio", "-mes"]

    @property
    def rbac_accion(self) -> str | None:
        if self.action == "contabilizar":
            return "APROBAR"
        if self.action == "calcular":
            data = getattr(self.request, "data", None)
            guardar = True if not isinstance(data, dict) else bool(data.get("guardar", True))
            return "CREAR" if guardar else "VER"
        return None

    def get_queryset(self):
        qs = super().get_queryset().filter(id_empresa__in=get_empresas_visible(self.request.user))
        anio = _no_nul(self.request.query_params.get("anio"), "anio")
        if anio:
            try:
                qs = qs.filter(anio=int(anio))
            except ValueError as exc:
                raise ValidationError({"anio": "Año inválido."}) from exc
        mes = _no_nul(self.request.query_params.get("mes"), "mes")
        if mes:
            try:
                qs = qs.filter(mes=int(mes))
            except ValueError as exc:
                raise ValidationError({"mes": "Mes inválido."}) from exc
        return qs

    @action(
        detail=False,
        methods=["post"],
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def calcular(self, request):
        """Calcula (y opcionalmente persiste) la liquidación mensual de IVA."""
        inp = CalcularDeclaracionIVAInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))
        try:
            res = calcular_declaracion_iva(
                empresa,
                vd["anio"],
                vd["mes"],
                excedente_anterior_manual=vd.get("excedente_anterior_manual"),
                guardar=bool(vd.get("guardar", True)),
                observaciones=vd.get("observaciones", ""),
            )
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        decl = res.pop("declaracion", None)
        payload = {
            **{k: str(v) if hasattr(v, "quantize") else v for k, v in res.items()},
            "declaracion": DeclaracionIVASerializer(decl).data if decl is not None else None,
        }
        return Response(payload, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def contabilizar(self, request, pk=None):
        """Contabiliza el cierre mensual de IVA dejando el neto por pagar o excedente."""
        decl = self.get_object()
        try:
            actualizada = contabilizar_declaracion_iva(decl, usuario=request.user)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(DeclaracionIVASerializer(actualizada).data, status=status.HTTP_200_OK)


class ActividadEconomicaMunicipalViewSet(
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    BaseModelViewSet,
):
    """Clasificador de Actividades Económicas Municipales (IAE) por empresa y municipio."""

    queryset = ActividadEconomicaMunicipal.objects.all()
    serializer_class = ActividadEconomicaMunicipalSerializer
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["municipio", "codigo", "nombre"]
    ordering_fields = ["municipio", "codigo", "alicuota"]
    ordering = ["municipio", "codigo"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_empresa", "id_sucursal")
            .order_by("municipio", "codigo")
        )
        municipio = _no_nul(self.request.query_params.get("municipio"), "municipio")
        if municipio:
            qs = qs.filter(municipio__iexact=municipio)
        sucursal_raw = _no_nul(self.request.query_params.get("id_sucursal"), "id_sucursal")
        if sucursal_raw:
            qs = qs.filter(id_sucursal_id=validar_uuid_param(sucursal_raw, "id_sucursal"))
        return qs

    def _validar_sucursal_empresa(self, serializer) -> None:
        sucursal = serializer.validated_data.get("id_sucursal")
        if sucursal is None and serializer.instance is not None:
            sucursal = serializer.instance.id_sucursal
        empresa = serializer.validated_data.get("id_empresa") or getattr(serializer.instance, "id_empresa", None)
        if empresa is None:
            empresa = get_empresas_visible(self.request.user).first()
        if sucursal is not None and empresa is not None and sucursal.id_empresa_id != empresa.pk:
            raise ValidationError({"id_sucursal": "La sucursal no pertenece a la empresa activa."})

    def perform_create(self, serializer) -> None:
        self._validar_sucursal_empresa(serializer)
        try:
            with transaction.atomic():
                super().perform_create(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {"codigo": "Ya existe una actividad económica con este código y municipio en la empresa."}
            ) from exc

    def perform_update(self, serializer) -> None:
        self._validar_sucursal_empresa(serializer)
        try:
            with transaction.atomic():
                super().perform_update(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {"codigo": "Ya existe una actividad económica con este código y municipio en la empresa."}
            ) from exc

    @idempotent(scope="fiscal:catalogo_municipal")
    @action(
        detail=False,
        methods=["post"],
        url_path="cargar-catalogo",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cargar_catalogo(self, request):
        """Siembra idempotentemente el catálogo base de actividades económicas municipales."""
        if request.data not in (None, "") and not isinstance(request.data, dict):
            raise ValidationError({"detail": "El cuerpo de la petición debe ser un objeto JSON."})
        payload = request.data if isinstance(request.data, dict) else {}
        empresa = _resolver_empresa_mutacion(request.user, payload.get("id_empresa"))
        municipio = _no_nul(str(payload.get("municipio") or "General"), "municipio") or "General"
        sucursal_obj = None
        if payload.get("id_sucursal"):
            suc_uid = validar_uuid_param(str(payload["id_sucursal"]), "id_sucursal")
            sucursal_obj = Sucursal.objects.filter(pk=suc_uid, id_empresa=empresa).first()
            if sucursal_obj is None:
                raise ValidationError({"id_sucursal": "Sucursal no encontrada en la empresa activa."})
        raw_sob = payload.get("sobrescribir", False)
        sobrescribir = raw_sob is True or (isinstance(raw_sob, str) and raw_sob.strip().lower() in ("true", "1"))
        res = cargar_catalogo_actividades_municipales(
            empresa,
            municipio=municipio,
            sucursal=sucursal_obj,
            sobrescribir=sobrescribir,
        )
        return Response(res, status=status.HTTP_200_OK)


class ComprobanteRetencionMunicipalViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    BaseModelViewSet,
):
    """Comprobantes de Retención Municipal (IAE): registro COMPRA/VENTA, anulación, PDF y TXT/CSV."""

    queryset = ComprobanteRetencionMunicipal.objects.all()
    serializer_class = ComprobanteRetencionMunicipalSerializer
    http_method_names = ["get", "post", "head", "options"]
    pagination_class = PageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "numero_comprobante",
        "numero_factura_origen",
        "tercero_nombre",
        "tercero_rif",
        "municipio",
        "actividad_economica__codigo",
    ]
    ordering_fields = ["fecha_emision", "numero_comprobante", "monto_retenido_ves", "municipio"]
    ordering = ["-fecha_emision", "-numero_comprobante"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .select_related("actividad_economica", "contacto", "id_empresa", "id_sucursal")
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
        )
        periodo = _no_nul(
            self.request.query_params.get("periodo") or self.request.query_params.get("periodo_fiscal"),
            "periodo",
        )
        if periodo:
            qs = qs.filter(periodo_fiscal=periodo)
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        tipo_op = _no_nul(self.request.query_params.get("tipo_operacion"), "tipo_operacion")
        if tipo_op:
            qs = qs.filter(tipo_operacion=tipo_op.upper())
        municipio = _no_nul(self.request.query_params.get("municipio"), "municipio")
        if municipio:
            qs = qs.filter(municipio__iexact=municipio)
        return qs

    def create(self, request, *args, **kwargs):
        return self.registrar(request)

    @idempotent(scope="fiscal:ret_municipal")
    @action(
        detail=False,
        methods=["post"],
        url_path="registrar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar(self, request):
        """Registra atómicamente una Retención Municipal (IAE) en COMPRA o VENTA."""
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "El cuerpo de la petición debe ser un objeto JSON."})
        inp = RegistrarRetencionMunicipalInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = _resolver_empresa_mutacion(request.user, vd.get("id_empresa"))

        actividad = ActividadEconomicaMunicipal.objects.filter(
            pk=vd["actividad_economica"],
            id_empresa=empresa,
            activo=True,
        ).first()
        if actividad is None:
            raise ValidationError({"actividad_economica": "Actividad económica municipal no encontrada o inactiva."})

        sucursal = None
        if vd.get("id_sucursal"):
            sucursal = Sucursal.objects.filter(pk=vd["id_sucursal"], id_empresa=empresa).first()
            if sucursal is None:
                raise ValidationError({"id_sucursal": "Sucursal no encontrada en la empresa activa."})

        contacto = None
        if vd.get("contacto"):
            contacto = Contacto.objects.filter(pk=vd["contacto"], id_empresa=empresa, activo=True).first()
            if contacto is None:
                raise ValidationError({"contacto": "Contacto no encontrado en la empresa activa."})

        fc = None
        if vd.get("id_factura_compra"):
            fc = FacturaCompra.objects.filter(pk=vd["id_factura_compra"], id_empresa=empresa, activo=True).first()
            if fc is None:
                raise ValidationError({"id_factura_compra": "Factura de compra no encontrada en la empresa activa."})

        fv = None
        if vd.get("id_factura_venta"):
            fv = FacturaFiscal.objects.filter(pk=vd["id_factura_venta"], id_empresa=empresa, activo=True).first()
            if fv is None:
                raise ValidationError({"id_factura_venta": "Factura de venta no encontrada en la empresa activa."})

        try:
            comp = registrar_retencion_municipal(
                empresa=empresa,
                actividad_economica=actividad,
                fecha_emision=vd.get("fecha_emision") or timezone.localdate(),
                tipo_operacion=vd.get("tipo_operacion", "COMPRA"),
                base_imponible_ves=vd.get("base_imponible_ves"),
                base_imponible_documento=vd.get("base_imponible_documento"),
                moneda_documento=vd.get("moneda_documento") or None,
                tasa_cambio=vd.get("tasa_cambio"),
                alicuota=vd.get("alicuota"),
                porcentaje_retencion=vd.get("porcentaje_retencion"),
                municipio=vd.get("municipio") or None,
                licencia_actividades_economicas=vd.get("licencia_actividades_economicas", ""),
                id_sucursal=sucursal,
                contacto=contacto,
                id_factura_compra=fc,
                id_factura_venta=fv,
                tercero_nombre=vd.get("tercero_nombre") or None,
                tercero_rif=vd.get("tercero_rif") or None,
                numero_factura_origen=vd.get("numero_factura_origen") or None,
                numero_control_origen=vd.get("numero_control_origen") or None,
                numero_comprobante=vd.get("numero_comprobante") or None,
                usuario=request.user,
            )
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except (RetencionFiscalError, ValueError, DjangoValidationError, IntegrityError, DataError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionMunicipalSerializer(comp).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula un Comprobante de Retención Municipal revirtiendo asiento y restituyendo CxP/CxC."""
        comp = self.get_object()
        try:
            anulado = anular_retencion_municipal(comp, usuario=request.user)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(ComprobanteRetencionMunicipalSerializer(anulado).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        """Descarga PDF del Comprobante de Retención Municipal (IAE)."""
        comp = self.get_object()
        contenido = generar_pdf_comprobante_retencion_municipal(comp)
        fname = _safe_filename(f"retencion_municipal_{comp.numero_comprobante}.pdf")
        resp = HttpResponse(contenido, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp

    @action(detail=False, methods=["get"], url_path="exportar-txt")
    def exportar_txt(self, request):
        """Exporta TXT/CSV tabular de retenciones municipales del período ?periodo=AAAAMM."""
        emp_id = request.query_params.get("id_empresa") or request.query_params.get("empresa")
        empresa = _resolver_empresa_mutacion(request.user, emp_id)
        periodo = _no_nul(request.query_params.get("periodo"), "periodo") or f"{timezone.localdate():%Y%m}"
        municipio = _no_nul(request.query_params.get("municipio"), "municipio")
        tipo_op = _no_nul(request.query_params.get("tipo_operacion"), "tipo_operacion")
        formato = (_no_nul(request.query_params.get("formato"), "formato") or "TXT").upper()
        if formato not in ("TXT", "CSV"):
            raise ValidationError({"formato": "Formato inválido; use TXT o CSV."})
        try:
            contenido = generar_txt_retenciones_municipales(
                empresa,
                periodo,
                municipio=municipio,
                tipo_operacion=tipo_op,
                formato=formato,
            )
        except RetencionFiscalError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)

        ext = "csv" if formato == "CSV" else "txt"
        ctype = "text/csv; charset=utf-8" if formato == "CSV" else "text/plain; charset=utf-8"
        sufijo_muni = f"_{municipio}" if municipio else ""
        fname = _safe_filename(f"retenciones_municipales_{periodo}{sufijo_muni}.{ext}")
        resp = HttpResponse(contenido, content_type=ctype)
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp
