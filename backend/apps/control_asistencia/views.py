from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.viewsets import ActiveFilterMixin, BaseModelViewSet, NulSafeFilterMixin, get_empresas_visible

from .models import AsignacionHorario, FeriadoLaboral, HorarioTrabajo, RegistroAsistencia, ResumenAsistenciaDiario
from .serializers import (
    AsignacionHorarioSerializer,
    FeriadoLaboralSerializer,
    HorarioTrabajoSerializer,
    RegistroAsistenciaSerializer,
    ResumenAsistenciaDiarioSerializer,
)
from .services import AsistenciaError, generar_resumenes_diarios


def _empresas(request):
    return get_empresas_visible(request.user)


def _parse_int_pos(raw, campo: str, *, default: int | None = None, minimo: int = 1, maximo: int = 9999) -> int:
    if raw is None or raw == "":
        if default is not None:
            return default
        raise ValidationError({campo: f"'{campo}' es requerido."})
    try:
        val = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError({campo: f"'{campo}' inválido."}) from exc
    if val < minimo or val > maximo:
        raise ValidationError({campo: f"'{campo}' debe estar entre {minimo} y {maximo}."})
    return val


def _parse_fecha(raw, campo: str) -> date | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw).strip())
    except ValueError as exc:
        raise ValidationError({campo: f"Fecha inválida en '{campo}' (use YYYY-MM-DD)."}) from exc


class HorarioTrabajoViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = HorarioTrabajo.objects.all()
    serializer_class = HorarioTrabajoSerializer
    filterset_fields = ["activo", "id_empresa"]
    search_fields = ["nombre_horario", "descripcion"]
    ordering_fields = ["nombre_horario", "total_horas_semanales"]
    ordering = ["nombre_horario"]

    def get_queryset(self):
        return HorarioTrabajo.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def activos(self, request):
        """Obtiene horarios activos"""
        horarios_activos = self.get_queryset().filter(activo=True)
        serializer = self.get_serializer(horarios_activos, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def desactivar(self, request, pk=None):
        """Desactiva un horario de trabajo"""
        horario = self.get_object()
        asignaciones_activas = AsignacionHorario.objects.filter(id_horario=horario, activo=True).count()
        if asignaciones_activas > 0:
            return Response(
                {"error": f"No se puede desactivar. Hay {asignaciones_activas} asignaciones activas"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        horario.activo = False
        horario.save(update_fields=["activo"])
        return Response(self.get_serializer(horario).data)


class FeriadoLaboralViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """CRUD de feriados laborales configurables por empresa."""

    queryset = FeriadoLaboral.objects.all()
    serializer_class = FeriadoLaboralSerializer
    filterset_fields = ["id_empresa", "es_recurrente_anual", "activo"]
    search_fields = ["nombre"]
    ordering_fields = ["fecha", "nombre"]
    ordering = ["fecha"]

    def get_queryset(self):
        return super().get_queryset().filter(id_empresa__in=_empresas(self.request))


class AsignacionHorarioViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = AsignacionHorario.objects.all()
    serializer_class = AsignacionHorarioSerializer
    filterset_fields = ["activo", "id_empleado", "id_horario"]
    ordering_fields = ["fecha_inicio", "fecha_fin"]
    ordering = ["-fecha_inicio"]

    def get_queryset(self):
        return AsignacionHorario.objects.filter(id_horario__id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def activas(self, request):
        """Obtiene asignaciones activas"""
        empleado_id = request.query_params.get("empleado_id")
        filters = {"activo": True}
        if empleado_id:
            filters["id_empleado_id"] = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)

        asignaciones_activas = self.get_queryset().filter(**filters)
        serializer = self.get_serializer(asignaciones_activas, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def por_empleado(self, request):
        """Obtiene asignaciones por empleado"""
        empleado_id = request.query_params.get("empleado_id")
        if not empleado_id:
            return Response({"error": "Debe especificar el ID del empleado"}, status=status.HTTP_400_BAD_REQUEST)
        emp_pk = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)
        asignaciones = self.get_queryset().filter(id_empleado_id=emp_pk)
        serializer = self.get_serializer(asignaciones, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def finalizar(self, request, pk=None):
        """Finaliza una asignación de horario"""
        asignacion = self.get_object()
        if not asignacion.activo:
            return Response({"error": "La asignación ya está finalizada"}, status=status.HTTP_400_BAD_REQUEST)

        fecha_fin = _parse_fecha(request.data.get("fecha_fin"), "fecha_fin") or timezone.localdate()
        asignacion.fecha_fin = fecha_fin
        asignacion.activo = False
        asignacion.save(update_fields=["fecha_fin", "activo"])
        return Response(self.get_serializer(asignacion).data)


class RegistroAsistenciaViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = RegistroAsistencia.objects.all()
    serializer_class = RegistroAsistenciaSerializer
    filterset_fields = ["id_empleado", "tipo_marcado", "metodo_marcado"]
    search_fields = ["observaciones"]
    ordering_fields = ["fecha_hora_marcado"]
    ordering = ["-fecha_hora_marcado"]

    def get_queryset(self):
        return RegistroAsistencia.objects.filter(id_empleado__empresa__in=_empresas(self.request))

    @action(detail=False, methods=["post"])
    def marcar_asistencia(self, request):
        """Registra un marcado de asistencia"""
        empleado_id = request.data.get("empleado_id")
        tipo_marcado = request.data.get("tipo_marcado")
        metodo_marcado = request.data.get("metodo_marcado", "WEB")
        ubicacion_gps = request.data.get("ubicacion_gps")
        observaciones = request.data.get("observaciones")

        if empleado_id in (None, "") or isinstance(empleado_id, bool) or not tipo_marcado:
            return Response({"error": "Empleado y tipo de marcado son requeridos"}, status=status.HTTP_400_BAD_REQUEST)

        tipos_validos = {c[0] for c in RegistroAsistencia._meta.get_field("tipo_marcado").choices}
        metodos_validos = {c[0] for c in RegistroAsistencia._meta.get_field("metodo_marcado").choices}
        if not isinstance(tipo_marcado, str) or len(tipo_marcado) > 20 or tipo_marcado not in tipos_validos:
            return Response({"error": "Tipo de marcado inválido."}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(metodo_marcado, str) or len(metodo_marcado) > 50 or metodo_marcado not in metodos_validos:
            return Response({"error": "Método de marcado inválido."}, status=status.HTTP_400_BAD_REQUEST)

        from apps.rrhh.models import Empleado

        emp_pk = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)
        if not Empleado.objects.filter(pk=emp_pk, empresa__in=_empresas(request)).exists():
            return Response({"error": "Empleado no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        registro = RegistroAsistencia.objects.create(
            id_empleado_id=emp_pk,
            fecha_hora_marcado=timezone.now(),
            tipo_marcado=tipo_marcado,
            metodo_marcado=metodo_marcado,
            ubicacion_gps_json=ubicacion_gps,
            observaciones=observaciones,
        )
        return Response(self.get_serializer(registro).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def por_empleado_fecha(self, request):
        """Obtiene registros por empleado y rango de fechas"""
        empleado_id = request.query_params.get("empleado_id")
        fecha_inicio = _parse_fecha(request.query_params.get("fecha_inicio"), "fecha_inicio")
        fecha_fin = _parse_fecha(request.query_params.get("fecha_fin"), "fecha_fin")

        if not empleado_id:
            return Response({"error": "Debe especificar el ID del empleado"}, status=status.HTTP_400_BAD_REQUEST)

        emp_pk = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)
        filters: dict = {"id_empleado_id": emp_pk}
        if fecha_inicio:
            filters["fecha_hora_marcado__date__gte"] = fecha_inicio
        if fecha_fin:
            filters["fecha_hora_marcado__date__lte"] = fecha_fin

        registros = self.get_queryset().filter(**filters)
        return Response(self.get_serializer(registros, many=True).data)

    @action(detail=False, methods=["get"])
    def hoy(self, request):
        """Obtiene registros del día actual"""
        empleado_id = request.query_params.get("empleado_id")
        hoy = timezone.localdate()

        filters: dict = {"fecha_hora_marcado__date": hoy}
        if empleado_id:
            filters["id_empleado_id"] = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)

        registros = self.get_queryset().filter(**filters)
        return Response(self.get_serializer(registros, many=True).data)


class ResumenAsistenciaDiarioViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = ResumenAsistenciaDiario.objects.all()
    serializer_class = ResumenAsistenciaDiarioSerializer
    filterset_fields = ["id_empleado", "fecha", "es_ausencia", "ausencia_justificada", "tipo_dia", "estado_revision"]
    ordering_fields = ["fecha", "horas_trabajadas_netas"]
    ordering = ["-fecha"]

    def get_queryset(self):
        return ResumenAsistenciaDiario.objects.filter(id_empleado__empresa__in=_empresas(self.request))

    @action(detail=False, methods=["post"])
    def generar_resumen_diario(self, request):
        """Genera resumen diario real (Decimal, horario, feriado l10n, licencias/vacaciones, tardanzas)."""
        fecha = _parse_fecha(request.data.get("fecha"), "fecha") or timezone.localdate()
        fecha_fin = _parse_fecha(request.data.get("fecha_fin"), "fecha_fin")
        recalcular = bool(request.data.get("recalcular", False))
        raw_emp = request.data.get("empleado_id")
        emp_pk = None
        if raw_emp is not None and raw_emp != "":
            if isinstance(raw_emp, bool):
                return Response({"error": "empleado_id inválido"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                emp_pk = int(raw_emp)
            except (TypeError, ValueError):
                return Response({"error": "Empleado no encontrado"}, status=status.HTTP_404_NOT_FOUND)
            if emp_pk < 1 or emp_pk > 2_147_483_647:
                return Response({"error": "Empleado no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        try:
            resumenes_creados = generar_resumenes_diarios(
                empresas_qs=_empresas(request),
                fecha_inicio=fecha,
                fecha_fin=fecha_fin,
                empleado_id=emp_pk,
                recalcular=recalcular,
            )
        except AsistenciaError as exc:
            status_code = (
                status.HTTP_404_NOT_FOUND if "no encontrado" in str(exc).lower() else status.HTTP_400_BAD_REQUEST
            )
            return domain_error_response(exc, status_code=status_code)

        return Response({"mensaje": f"Se generaron {resumenes_creados} resúmenes diarios", "fecha": str(fecha)})

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        """Aprueba un resumen de asistencia"""
        resumen = self.get_object()
        if resumen.estado_revision == "APROBADO":
            return Response({"error": "El resumen ya está aprobado"}, status=status.HTTP_400_BAD_REQUEST)

        resumen.estado_revision = "APROBADO"
        resumen.observaciones_supervisor = request.data.get("observaciones", "")
        resumen.save(update_fields=["estado_revision", "observaciones_supervisor"])
        return Response(self.get_serializer(resumen).data)

    @action(detail=False, methods=["get"])
    def pendientes_revision(self, request):
        """Obtiene resúmenes pendientes de revisión"""
        empleado_id = request.query_params.get("empleado_id")
        fecha_desde = _parse_fecha(request.query_params.get("fecha_desde"), "fecha_desde")
        fecha_hasta = _parse_fecha(request.query_params.get("fecha_hasta"), "fecha_hasta")

        filters: dict = {"estado_revision": "PENDIENTE"}
        if empleado_id:
            filters["id_empleado_id"] = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)
        if fecha_desde:
            filters["fecha__gte"] = fecha_desde
        if fecha_hasta:
            filters["fecha__lte"] = fecha_hasta

        resumenes = self.get_queryset().filter(**filters)
        return Response(self.get_serializer(resumenes, many=True).data)

    @action(detail=False, methods=["get"])
    def reporte_mensual(self, request):
        """Genera reporte mensual de asistencia en Decimal exacto."""
        empleado_id = request.query_params.get("empleado_id")
        if not empleado_id:
            return Response({"error": "Debe especificar el ID del empleado"}, status=status.HTTP_400_BAD_REQUEST)

        emp_pk = _parse_int_pos(empleado_id, "empleado_id", maximo=2_147_483_647)
        hoy = timezone.localdate()
        anio = _parse_int_pos(request.query_params.get("año"), "año", default=hoy.year, minimo=1900, maximo=2100)
        mes = _parse_int_pos(request.query_params.get("mes"), "mes", default=hoy.month, minimo=1, maximo=12)

        resumenes = self.get_queryset().filter(id_empleado_id=emp_pk, fecha__year=anio, fecha__month=mes)

        total_dias = resumenes.count()
        dias_trabajados = resumenes.filter(es_ausencia=False).count()
        ausencias = resumenes.filter(es_ausencia=True).count()
        ausencias_injustificadas = resumenes.filter(es_ausencia=True, ausencia_justificada=False).count()
        agg = resumenes.aggregate(
            horas_totales=Sum("horas_trabajadas_netas"),
            horas_extras_normal=Sum("horas_extras_normal"),
            horas_extras_nocturnas=Sum("horas_extras_nocturnas"),
            horas_extras_feriado=Sum("horas_extras_feriado"),
            horas_nocturnas=Sum("horas_nocturnas"),
        )
        horas_totales = agg["horas_totales"] or Decimal("0.00")
        tardanzas = resumenes.filter(minutos_tardanza__gt=0).count()

        return Response(
            {
                "empleado_id": str(emp_pk),
                "año": str(anio),
                "mes": str(mes),
                "total_dias": total_dias,
                "dias_trabajados": dias_trabajados,
                "ausencias": ausencias,
                "ausencias_injustificadas": ausencias_injustificadas,
                "horas_totales": horas_totales,
                "horas_extras_normal": agg["horas_extras_normal"] or Decimal("0.00"),
                "horas_extras_nocturnas": agg["horas_extras_nocturnas"] or Decimal("0.00"),
                "horas_extras_feriado": agg["horas_extras_feriado"] or Decimal("0.00"),
                "horas_nocturnas": agg["horas_nocturnas"] or Decimal("0.00"),
                "tardanzas": tardanzas,
                "resumenes": self.get_serializer(resumenes, many=True).data,
            }
        )
