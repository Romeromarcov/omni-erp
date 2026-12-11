import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.core.serializer_mixins import (
    NulSafeSerializerMixin,
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from .dsl import get_config_activa
from .models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP, ReporteDinamico, SuscripcionReporte
from .reportes_engine import (
    ReporteAccesoDenegadoError,
    ReporteDefinicionInvalidaError,
    validar_definicion_reporte,
    verificar_permisos_ejecucion_reporte,
)
from .runtime import validar_datos_entidad_custom


class PersonalizacionConfigSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = PersonalizacionConfig
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_config",
            "version",
            "descripcion",
            "config_yaml",
            "config_dict",
            "activo",
            "fecha_creacion",
            "fecha_aplicacion",
            "resultado_aplicacion",
            "id_empresa",
        ]
        read_only_fields = ["id_config", "fecha_creacion"]


class EntidadInstanciaSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = EntidadInstancia
        fields = [
            "id_instancia",
            "id_empresa",
            "nombre_entidad",
            "datos",
            "activo",
            "fecha_creacion",
            "fecha_modificacion",
        ]
        read_only_fields = ["id_instancia", "id_empresa", "fecha_creacion", "fecha_modificacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        nombre_entidad = attrs.get("nombre_entidad") or (
            self.instance.nombre_entidad if self.instance is not None else ""
        )
        datos = attrs.get("datos")
        if datos is None and self.instance is not None:
            datos = self.instance.datos
        if not isinstance(datos, dict):
            raise serializers.ValidationError({"datos": "Debe ser un objeto JSON."})

        request = self.context.get("request") if hasattr(self, "context") else None
        empresa = self.instance.id_empresa if self.instance is not None else None
        if empresa is None and request is not None and getattr(request.user, "is_authenticated", False):
            from apps.core.viewsets import resolver_empresa_activa  # noqa: PLC0415

            empresa = resolver_empresa_activa(request)

        if empresa is not None and nombre_entidad:
            config = get_config_activa(empresa)
            entidades_def = config.get("entidades") or []
            if entidades_def:
                nombres = {e.get("nombre") for e in entidades_def if e.get("nombre")}
                if nombre_entidad not in nombres:
                    raise serializers.ValidationError(
                        {"nombre_entidad": f"Entidad '{nombre_entidad}' no está definida en el DSL activo."}
                    )
            errores = validar_datos_entidad_custom(empresa, nombre_entidad, datos)
            if errores:
                raise serializers.ValidationError({"datos": errores})
        return attrs


class PropuestaCambioERPSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = PropuestaCambioERP
        fields = [
            "id_propuesta",
            "id_empresa",
            "nivel",
            "riesgo",
            "estado",
            "prompt_usuario",
            "titulo",
            "resumen_preview",
            "propuesta_json",
            "diff_estructurado",
            "snapshot_previo",
            "l4_spec",
            "l4_dispatch_info",
            "solicitado_por",
            "aprobado_por",
            "fecha_creacion",
            "fecha_aprobacion",
            "fecha_aplicacion",
            "fecha_reversion",
        ]
        read_only_fields = fields


class GenerarPropuestaInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    prompt = serializers.CharField(required=True, min_length=3, max_length=4000)


_SLUG_CODIGO_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,79}$")
_CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def _resolver_empresa_serializer(serializer_obj):
    if serializer_obj.instance is not None:
        return serializer_obj.instance.id_empresa
    request = serializer_obj.context.get("request") if hasattr(serializer_obj, "context") else None
    if request is not None and getattr(request.user, "is_authenticated", False):
        from apps.core.viewsets import resolver_empresa_activa  # noqa: PLC0415

        return resolver_empresa_activa(request)
    return None


class ReporteDinamicoSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = ReporteDinamico
        fields = [
            "id_reporte",
            "id_empresa",
            "codigo",
            "nombre",
            "descripcion",
            "categoria",
            "modelo_base",
            "definicion_json",
            "formato_defecto",
            "orientacion_pdf",
            "es_plantilla_sistema",
            "creado_por",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_reporte",
            "id_empresa",
            "es_plantilla_sistema",
            "creado_por",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate_codigo(self, value: str) -> str:
        limpio = str(value or "").strip().lower()
        if not _SLUG_CODIGO_RE.fullmatch(limpio):
            raise serializers.ValidationError(
                "El código debe tener entre 2 y 80 caracteres en minúsculas (a-z, 0-9, guion o guion bajo)."
            )
        return limpio

    def validate_nombre(self, value: str) -> str:
        limpio = str(value or "").strip()
        if not limpio or _CTRL_CHARS_RE.search(limpio):
            raise serializers.ValidationError("El nombre del reporte es inválido.")
        return limpio

    def validate(self, attrs):
        attrs = super().validate(attrs)
        modelo_base = attrs.get("modelo_base") or (self.instance.modelo_base if self.instance is not None else "")
        definicion_json = attrs.get("definicion_json")
        if definicion_json is None and self.instance is not None:
            definicion_json = self.instance.definicion_json
        if not isinstance(definicion_json, dict):
            raise serializers.ValidationError({"definicion_json": "Debe ser un objeto JSON declarativo."})

        empresa = _resolver_empresa_serializer(self)
        request = self.context.get("request") if hasattr(self, "context") else None
        usuario = getattr(request, "user", None) if request is not None else None

        try:
            if empresa is not None:
                verificar_permisos_ejecucion_reporte(empresa, modelo_base, usuario=usuario)
            attrs["definicion_json"] = validar_definicion_reporte(modelo_base, definicion_json)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except ReporteDefinicionInvalidaError as exc:
            raise serializers.ValidationError({"definicion_json": str(exc)}) from exc
        return attrs


class SuscripcionReporteSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    reporte_nombre = serializers.ReadOnlyField(source="reporte.nombre")
    hora_envio = serializers.IntegerField(min_value=0, max_value=23, required=False, default=8)
    minuto_envio = serializers.IntegerField(min_value=0, max_value=59, required=False, default=0)
    dia_semana = serializers.IntegerField(min_value=0, max_value=6, required=False, allow_null=True, default=None)
    dia_mes = serializers.IntegerField(min_value=1, max_value=28, required=False, allow_null=True, default=None)

    class Meta:
        model = SuscripcionReporte
        fields = [
            "id_suscripcion",
            "id_empresa",
            "reporte",
            "reporte_nombre",
            "nombre",
            "frecuencia",
            "hora_envio",
            "minuto_envio",
            "dia_semana",
            "dia_mes",
            "formato",
            "parametros_valores",
            "destinatarios_emails",
            "enviar_si_vacio",
            "ultima_ejecucion_en",
            "proxima_ejecucion_en",
            "ultimo_estado",
            "ultimo_error",
            "creado_por",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_suscripcion",
            "id_empresa",
            "reporte_nombre",
            "ultima_ejecucion_en",
            "proxima_ejecucion_en",
            "ultimo_estado",
            "ultimo_error",
            "creado_por",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate_reporte(self, value):
        emp = _resolver_empresa_serializer(self)
        empresa_ref = str(emp.pk) if emp is not None else empresa_efectiva_contexto(self)
        validar_fk_empresa(
            value,
            "reporte",
            empresa_ref,
            empresas_visibles_contexto(self),
            etiqueta="Reporte dinámico",
        )
        return value

    def validate_nombre(self, value: str) -> str:
        limpio = str(value or "").strip()
        if not limpio or _CTRL_CHARS_RE.search(limpio):
            raise serializers.ValidationError("El nombre de la suscripción contiene caracteres inválidos.")
        return limpio

    def validate_parametros_valores(self, value):
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("parametros_valores debe ser un objeto JSON.")
        for k, v in value.items():
            if _CTRL_CHARS_RE.search(str(k)) or (isinstance(v, str) and _CTRL_CHARS_RE.search(v)):
                raise serializers.ValidationError("parametros_valores contiene caracteres de control no permitidos.")
        return value

    def validate_destinatarios_emails(self, value):
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Debe especificar al menos un destinatario de correo.")
        if len(value) > 20:
            raise serializers.ValidationError("No se permiten más de 20 destinatarios por suscripción.")

        limpios: list[str] = []
        for idx, raw in enumerate(value):
            if not isinstance(raw, str):
                raise serializers.ValidationError(f"El destinatario en posición {idx + 1} debe ser texto.")
            correo = raw.strip().lower()
            if not correo or _CTRL_CHARS_RE.search(correo) or len(correo) > 254:
                raise serializers.ValidationError(f"Dirección de correo inválida: '{raw}'.")
            try:
                validate_email(correo)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(f"Dirección de correo inválida: '{correo}'.") from exc
            if correo not in limpios:
                limpios.append(correo)

        if not limpios:
            raise serializers.ValidationError("Debe especificar al menos un correo electrónico válido.")
        return limpios

    def validate(self, attrs):
        attrs = super().validate(attrs)
        reporte_obj = attrs.get("reporte") or (self.instance.reporte if self.instance is not None else None)
        empresa = _resolver_empresa_serializer(self)
        request = self.context.get("request") if hasattr(self, "context") else None
        usuario = getattr(request, "user", None) if request is not None else None
        if (
            empresa is not None
            and reporte_obj is not None
            and usuario is not None
            and getattr(usuario, "is_authenticated", False)
        ):
            try:
                verificar_permisos_ejecucion_reporte(empresa, reporte_obj.modelo_base, usuario=usuario)
            except ReporteAccesoDenegadoError as exc:
                raise PermissionDenied(str(exc)) from exc

        frecuencia = attrs.get("frecuencia") or (self.instance.frecuencia if self.instance is not None else "SEMANAL")
        dia_semana = attrs.get("dia_semana", self.instance.dia_semana if self.instance is not None else None)
        dia_mes = attrs.get("dia_mes", self.instance.dia_mes if self.instance is not None else None)

        if frecuencia == "SEMANAL" and dia_semana is None:
            attrs["dia_semana"] = 0
        elif frecuencia == "MENSUAL" and dia_mes is None:
            attrs["dia_mes"] = 1
        return attrs


class EjecutarReporteInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    parametros_valores = serializers.JSONField(required=False, default=dict)
    usar_cache = serializers.BooleanField(required=False, default=True)

    def validate_parametros_valores(self, value):
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("Debe ser un objeto JSON.")
        return value


class PrevisualizarDefinicionInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    modelo_base = serializers.CharField(required=True, max_length=80)
    definicion_json = serializers.JSONField(required=True)
    parametros_valores = serializers.JSONField(required=False, default=dict)

    def validate_definicion_json(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Debe ser un objeto JSON declarativo.")
        return value

    def validate_parametros_valores(self, value):
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("Debe ser un objeto JSON.")
        return value


class ExportarReporteInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    formato = serializers.ChoiceField(
        choices=["XLSX", "PDF", "CSV", "XML"],
        required=False,
        default="XLSX",
    )
    parametros_valores = serializers.JSONField(required=False, default=dict)

    def validate_parametros_valores(self, value):
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("Debe ser un objeto JSON.")
        return value


class ImportarDefinicionReporteInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    definicion = serializers.JSONField(required=True)
    sobrescribir = serializers.BooleanField(required=False, default=False)

    def validate_definicion(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("La definición importada debe ser un objeto JSON.")
        return value
