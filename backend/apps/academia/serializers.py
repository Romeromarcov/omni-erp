"""Serializers de Academia Omni 360 con whitelist explícita, topes enteros y bloqueo anti-NUL (Plan 12 · Ola E)."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from .models import (
    CODIGOS_RUTAS_OFICIALES,
    ConfiguracionAcademiaEmpresa,
    MisionPracticaUsuario,
    ProgresoRutaAcademia,
    SesionExamenAcademia,
)


def rechazar_bytes_nul(valor: Any, campo: str = "payload", _depth: int = 0) -> None:
    """Rechaza recursivamente cualquier cadena o clave que contenga bytes NUL (\\x00)."""
    if _depth > 8:
        raise serializers.ValidationError({campo: "Estructura JSON demasiado anidada."})
    if isinstance(valor, str):
        if "\x00" in valor:
            raise serializers.ValidationError({campo: "El valor no puede contener caracteres NUL."})
    elif isinstance(valor, dict):
        if len(valor) > 100:
            raise serializers.ValidationError({campo: "Demasiadas claves en el objeto JSON."})
        for k, v in valor.items():
            rechazar_bytes_nul(str(k), campo, _depth + 1)
            rechazar_bytes_nul(v, campo, _depth + 1)
    elif isinstance(valor, (list, tuple)):
        if len(valor) > 100:
            raise serializers.ValidationError({campo: "Demasiados elementos en la lista."})
        for item in valor:
            rechazar_bytes_nul(item, campo, _depth + 1)


class ConfiguracionAcademiaEmpresaSerializer(serializers.ModelSerializer):
    umbral_aprobacion_examen = serializers.IntegerField(min_value=70, max_value=100, required=False, default=85)

    class Meta:
        model = ConfiguracionAcademiaEmpresa
        fields = [
            "id_configuracion",
            "id_empresa",
            "umbral_aprobacion_examen",
            "exigir_certificacion_pos",
            "habilitar_misiones_reales",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_configuracion", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        rechazar_bytes_nul(attrs, "configuracion")
        return super().validate(attrs)


class ProgresoRutaAcademiaSerializer(serializers.ModelSerializer):
    porcentaje_avance = serializers.IntegerField(min_value=0, max_value=100, read_only=True)
    puntos_xp = serializers.IntegerField(min_value=0, max_value=1_000_000, read_only=True)
    puntaje_mejor_examen = serializers.IntegerField(min_value=0, max_value=100, read_only=True)

    class Meta:
        model = ProgresoRutaAcademia
        fields = [
            "id_progreso",
            "id_empresa",
            "usuario",
            "codigo_ruta",
            "lecciones_completadas",
            "simuladores_completados",
            "misiones_completadas",
            "porcentaje_avance",
            "puntos_xp",
            "certificado_emitido",
            "codigo_certificado",
            "fecha_certificacion",
            "puntaje_mejor_examen",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class MisionPracticaUsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = MisionPracticaUsuario
        fields = [
            "id_mision_usuario",
            "id_empresa",
            "usuario",
            "codigo_ruta",
            "codigo_mision",
            "estado",
            "iniciada_en",
            "completada_en",
            "evidencia_json",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class SesionExamenAcademiaPublicSerializer(serializers.ModelSerializer):
    """Serializer seguro de Sesión de Examen: JAMÁS incluye ``clave_respuestas_servidor_json``."""

    indice_actual = serializers.IntegerField(min_value=0, max_value=100, read_only=True)
    total_preguntas = serializers.IntegerField(min_value=1, max_value=100, read_only=True)
    puntaje_porcentaje = serializers.IntegerField(min_value=0, max_value=100, read_only=True)
    umbral_requerido = serializers.IntegerField(min_value=70, max_value=100, read_only=True)

    class Meta:
        model = SesionExamenAcademia
        fields = [
            "id_sesion_examen",
            "id_empresa",
            "usuario",
            "codigo_ruta",
            "preguntas_presentadas_json",
            "indice_actual",
            "total_preguntas",
            "puntaje_porcentaje",
            "umbral_requerido",
            "estado",
            "iniciada_en",
            "finalizada_en",
            "expira_en",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


def _validar_codigo_texto(valor: str, campo: str) -> str:
    rechazar_bytes_nul(valor, campo)
    limpio = str(valor or "").strip().upper()
    if not limpio:
        raise serializers.ValidationError("Este campo no puede estar vacío.")
    return limpio


class CompletarLeccionInputSerializer(serializers.Serializer):
    codigo_ruta = serializers.ChoiceField(choices=list(CODIGOS_RUTAS_OFICIALES))
    codigo_leccion = serializers.CharField(min_length=2, max_length=60)

    def validate_codigo_leccion(self, value: str) -> str:
        return _validar_codigo_texto(value, "codigo_leccion")


class CompletarSimuladorInputSerializer(serializers.Serializer):
    codigo_ruta = serializers.ChoiceField(choices=list(CODIGOS_RUTAS_OFICIALES))
    codigo_simulador = serializers.CharField(min_length=2, max_length=60)
    puntaje_obtenido = serializers.IntegerField(min_value=0, max_value=100, required=False, default=100)
    datos_ejercicio = serializers.DictField(required=False, default=dict)

    def validate_codigo_simulador(self, value: str) -> str:
        return _validar_codigo_texto(value, "codigo_simulador")

    def validate_datos_ejercicio(self, value: dict[str, Any]) -> dict[str, Any]:
        rechazar_bytes_nul(value, "datos_ejercicio")
        return value


class MisionAccionInputSerializer(serializers.Serializer):
    codigo_mision = serializers.CharField(min_length=2, max_length=60)

    def validate_codigo_mision(self, value: str) -> str:
        return _validar_codigo_texto(value, "codigo_mision")


class IniciarExamenInputSerializer(serializers.Serializer):
    codigo_ruta = serializers.ChoiceField(choices=list(CODIGOS_RUTAS_OFICIALES))


class ResponderExamenInputSerializer(serializers.Serializer):
    respuestas = serializers.DictField(
        child=serializers.IntegerField(min_value=0, max_value=10),
        required=False,
    )
    indice_pregunta = serializers.IntegerField(min_value=0, max_value=50, required=False)
    opcion_elegida = serializers.IntegerField(min_value=0, max_value=10, required=False)
    finalizar = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        rechazar_bytes_nul(attrs, "examen")
        tiene_mapa = attrs.get("respuestas") is not None
        tiene_paso = attrs.get("indice_pregunta") is not None and attrs.get("opcion_elegida") is not None
        es_cierre = bool(self.context.get("forzar_finalizar") or attrs.get("finalizar"))
        if not tiene_mapa and not tiene_paso and not es_cierre:
            raise serializers.ValidationError(
                "Debes enviar 'respuestas' (mapa completo) o el par 'indice_pregunta' y 'opcion_elegida'."
            )
        if tiene_mapa:
            mapa = attrs["respuestas"]
            if not mapa:
                raise serializers.ValidationError({"respuestas": "El diccionario de respuestas no puede estar vacío."})
            for k in mapa:
                if not str(k).isdigit():
                    raise serializers.ValidationError({"respuestas": f"Clave de índice inválida: '{k}'."})
        return attrs
