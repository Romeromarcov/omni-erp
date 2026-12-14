"""Serializers para el módulo de Agentes IA (M9 / Plan 05 P2-2 / Plan 11 Ola 6)."""

from decimal import Decimal
import re

from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from apps.core import llm_gateway
from apps.core.net_security import SSRFValidationError
from apps.core.serializer_mixins import NulSafeSerializerMixin, validar_fk_empresa
from apps.core.viewsets import get_empresas_visible, resolver_empresa_activa

from .models import (
    AgenteDefinicion,
    ConsumoLLM,
    EjecucionAgente,
    LeccionAgenteEmpresa,
    PrediccionAgente,
    ProveedorLLMEmpresa,
)

_CODIGO_AGENTE_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{1,62}$")


class PrediccionAgenteSerializer(serializers.ModelSerializer):
    esta_vigente = serializers.SerializerMethodField()

    def get_esta_vigente(self, obj):
        return obj.resultado_humano == "pendiente"

    class Meta:
        model = PrediccionAgente
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_prediccion",
            "esta_vigente",
            "agente",
            "input_texto",
            "input_monto",
            "input_metadata",
            "categoria_predicha",
            "confianza",
            "razonamiento",
            "alternativas",
            "resultado_humano",
            "categoria_correcta",
            "modelo_llm",
            "latencia_ms",
            "fecha_prediccion",
            "id_empresa",
        ]
        read_only_fields = [
            "id_prediccion",
            "fecha_prediccion",
            "modelo_llm",
            "latencia_ms",
        ]


class EjecucionAgenteSerializer(serializers.ModelSerializer):
    """Serializer de solo lectura para ejecuciones asíncronas de agentes IA."""

    class Meta:
        model = EjecucionAgente
        fields = [
            "id_ejecucion",
            "agente",
            "estado",
            "celery_task_id",
            "parametros",
            "resultado",
            "mensaje_error",
            "iniciado_por",
            "fecha_creacion",
            "fecha_inicio",
            "fecha_fin",
            "id_empresa",
        ]
        read_only_fields = [
            "id_ejecucion",
            "agente",
            "estado",
            "celery_task_id",
            "parametros",
            "resultado",
            "mensaje_error",
            "iniciado_por",
            "fecha_creacion",
            "fecha_inicio",
            "fecha_fin",
            "id_empresa",
        ]


class AnalizarCobranzaInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``cobranza_estratega``."""

    empresa_id = serializers.UUIDField(required=False)
    persistir = serializers.BooleanField(required=False, default=False)


class AnalizarReordenInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``reorden_sugeridor``."""

    empresa_id = serializers.UUIDField(required=False)
    solo_alertas = serializers.BooleanField(required=False, default=True)
    persistir = serializers.BooleanField(required=False, default=False)


class AnalizarPersonalizacionInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``personalizacion_capa2``."""

    empresa_id = serializers.UUIDField(required=False)


class ClasificarGastoInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``clasificador_gastos``."""

    gasto_id = serializers.UUIDField(required=True)
    aplicar = serializers.BooleanField(required=False, default=False)


class CalificarLeadConnectInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``connect_calificador``."""

    lead_id = serializers.UUIDField(required=True)


class ProponerSeguimientoConnectInputSerializer(serializers.Serializer):
    """Parámetros de entrada para encolar ``connect_seguimiento``."""

    lead_id = serializers.UUIDField(required=True)


class ConsumoLLMSerializer(serializers.ModelSerializer):
    """Serializer de solo lectura para registros de consumo y costo LLM (Plan 05 P2-3)."""

    class Meta:
        model = ConsumoLLM
        fields = [
            "id_consumo",
            "id_empresa",
            "proveedor",
            "uso",
            "modelo",
            "tokens_entrada",
            "tokens_salida",
            "costo_estimado_usd",
            "latencia_ms",
            "creado_en",
        ]
        read_only_fields = fields


class ConsumoLLMPorModeloSerializer(serializers.Serializer):
    """Desglose agregado de consumo LLM por modelo."""

    modelo = serializers.CharField(read_only=True)
    llamadas = serializers.IntegerField(read_only=True)
    tokens_entrada_total = serializers.IntegerField(read_only=True)
    tokens_salida_total = serializers.IntegerField(read_only=True)
    costo_total_usd = serializers.DecimalField(
        max_digits=16,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )


class ConsumoLLMPorUsoSerializer(serializers.Serializer):
    """Desglose agregado de consumo LLM por uso."""

    uso = serializers.CharField(read_only=True)
    llamadas = serializers.IntegerField(read_only=True)
    tokens_entrada_total = serializers.IntegerField(read_only=True)
    tokens_salida_total = serializers.IntegerField(read_only=True)
    costo_total_usd = serializers.DecimalField(
        max_digits=16,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )


class ConsumoLLMResumenSerializer(serializers.Serializer):
    """Resumen agregado de consumo LLM (totales y desglose por modelo/uso)."""

    llamadas = serializers.IntegerField(read_only=True)
    tokens_entrada_total = serializers.IntegerField(read_only=True)
    tokens_salida_total = serializers.IntegerField(read_only=True)
    costo_total_usd = serializers.DecimalField(
        max_digits=16,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )
    latencia_promedio_ms = serializers.IntegerField(read_only=True)
    por_modelo = ConsumoLLMPorModeloSerializer(many=True, read_only=True)
    por_uso = ConsumoLLMPorUsoSerializer(many=True, read_only=True)


class EjecutarAgenteOperativoInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    """Entrada para ejecutar cualquiera de los 5 agentes IA operativos (Plan 09 Fase 8.2)."""

    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    agente = serializers.ChoiceField(choices=["COBRANZA", "TESORERO", "LOGISTICO", "COMPRADOR", "CFO_COPILOT"])
    persistir = serializers.BooleanField(required=False, default=True)
    limite = serializers.IntegerField(required=False, default=25, min_value=1, max_value=100)


class ProveedorLLMEmpresaSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    """Serializer seguro para ``ProveedorLLMEmpresa``: nunca expone ``api_key`` tras guardar."""

    api_key = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=512,
        help_text="Clave API secreta (solo escritura; nunca se devuelve en lectura).",
    )
    tiene_api_key = serializers.SerializerMethodField()
    api_key_enmascarada = serializers.SerializerMethodField()
    consumo_mes_usd = serializers.SerializerMethodField()
    prioridad = serializers.IntegerField(required=False, default=10, min_value=1, max_value=1000)
    presupuesto_mensual_usd = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("99999999.99"),
    )

    class Meta:
        model = ProveedorLLMEmpresa
        fields = [
            "id_proveedor",
            "id_empresa",
            "nombre",
            "proveedor",
            "modelo_defecto",
            "modelo_fallback",
            "base_url",
            "api_key",
            "tiene_api_key",
            "api_key_enmascarada",
            "modo_facturacion",
            "usos_permitidos",
            "prioridad",
            "presupuesto_mensual_usd",
            "consumo_mes_usd",
            "activo",
            "ultimo_test_ok",
            "ultimo_test_fecha",
            "ultimo_test_mensaje",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_proveedor",
            "id_empresa",
            "tiene_api_key",
            "api_key_enmascarada",
            "consumo_mes_usd",
            "ultimo_test_ok",
            "ultimo_test_fecha",
            "ultimo_test_mensaje",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    @staticmethod
    def _api_key_raw(obj: ProveedorLLMEmpresa) -> str:
        creds = obj.credenciales if isinstance(obj.credenciales, dict) else {}
        return str(creds.get("api_key") or "").strip()

    def get_tiene_api_key(self, obj: ProveedorLLMEmpresa) -> bool:
        return bool(self._api_key_raw(obj))

    def get_api_key_enmascarada(self, obj: ProveedorLLMEmpresa) -> str:
        raw = self._api_key_raw(obj)
        if not raw:
            return ""
        if len(raw) <= 4:
            return "••••"
        return f"••••{raw[-4:]}"

    def get_consumo_mes_usd(self, obj: ProveedorLLMEmpresa) -> str:
        ahora = timezone.now()
        agg = ConsumoLLM.objects.filter(
            id_empresa_id=obj.id_empresa_id,
            proveedor=obj.proveedor,
            creado_en__year=ahora.year,
            creado_en__month=ahora.month,
        ).aggregate(total=Sum("costo_estimado_usd"))
        total = Decimal(str(agg.get("total") or "0")).quantize(Decimal("0.000001"))
        return f"{total:.6f}"

    def validate_usos_permitidos(self, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise serializers.ValidationError("usos_permitidos debe ser una lista.")
        validos = {llm_gateway.USO_AGENTE, llm_gateway.USO_CHAT, llm_gateway.USO_ANALISIS, llm_gateway.USO_CONSTRUCTOR}
        salida = []
        for item in value:
            u = str(item or "").strip().lower()
            if u not in validos:
                raise serializers.ValidationError(f"Uso no válido: '{item}'. Válidos: {sorted(validos)}")
            if u not in salida:
                salida.append(u)
        return salida

    def validate(self, attrs):
        attrs = super().validate(attrs)
        prov = attrs.get("proveedor") or (self.instance.proveedor if self.instance else "")
        modo = attrs.get("modo_facturacion") or (self.instance.modo_facturacion if self.instance else "BYO_KEY")
        base_url = attrs.get("base_url")
        if base_url is None and self.instance is not None:
            base_url = self.instance.base_url
        base_clean = (base_url or "").strip()

        if modo == "OMNI_METERED":
            if base_clean:
                raise serializers.ValidationError(
                    {"base_url": "No se permite definir una base_url personalizada en modo OMNI_METERED."}
                )
            if prov in (llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE, llm_gateway.PROVEEDOR_OLLAMA):
                raise serializers.ValidationError(
                    {"modo_facturacion": f"El proveedor '{prov}' no admite modo OMNI_METERED; use BYO_KEY."}
                )

        if prov == llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE and not base_clean:
            raise serializers.ValidationError({"base_url": "Los proveedores openai_compatible requieren base_url."})

        if base_clean:
            try:
                attrs["base_url"] = llm_gateway.validar_base_url_proveedor(base_clean, proveedor=prov)
            except SSRFValidationError as exc:
                raise serializers.ValidationError({"base_url": str(exc)}) from exc

        if self.instance is not None:
            prev_base = (self.instance.base_url or "").strip()
            new_base = (attrs.get("base_url") if "base_url" in attrs else prev_base) or ""
            new_base = new_base.strip()
            prev_creds = self.instance.credenciales if isinstance(self.instance.credenciales, dict) else {}
            tenia_secret = bool(str(prev_creds.get("api_key") or "").strip()) or bool(prev_creds.get("headers"))
            cambio_destino = ("base_url" in attrs and new_base != prev_base) or (
                "proveedor" in attrs and attrs["proveedor"] != self.instance.proveedor
            )
            if cambio_destino and tenia_secret and "api_key" not in attrs:
                raise serializers.ValidationError(
                    {
                        "api_key": (
                            "Por seguridad, al cambiar 'base_url' o 'proveedor' debe ingresar nuevamente 'api_key' "
                            "(o enviarla vacía para eliminar la credencial previa)."
                        )
                    }
                )

        return attrs

    def create(self, validated_data):
        api_key = validated_data.pop("api_key", None)
        creds = {}
        if api_key is not None and str(api_key).strip():
            creds["api_key"] = str(api_key).strip()
        validated_data["credenciales"] = creds
        return super().create(validated_data)

    def update(self, instance, validated_data):
        api_key = validated_data.pop("api_key", None)
        if api_key is not None:
            creds = dict(instance.credenciales or {}) if isinstance(instance.credenciales, dict) else {}
            if str(api_key).strip():
                creds["api_key"] = str(api_key).strip()
            else:
                creds.pop("api_key", None)
            validated_data["credenciales"] = creds
        return super().update(instance, validated_data)


class LeccionAgenteEmpresaSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = LeccionAgenteEmpresa
        fields = [
            "id_leccion",
            "id_empresa",
            "agente",
            "prediccion",
            "contexto_clave",
            "categoria_predicha",
            "categoria_correcta",
            "tipo_feedback",
            "regla_aprendida",
            "es_obligatoria",
            "veces_aplicada",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_leccion", "id_empresa", "veces_aplicada", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        prediccion = attrs.get("prediccion")
        if prediccion is not None:
            request = self.context.get("request") if hasattr(self, "context") else None
            empresa = self.instance.id_empresa if self.instance is not None else None
            if empresa is None and request is not None and getattr(request.user, "is_authenticated", False):
                empresa = resolver_empresa_activa(request)
            visibles: set[str] | None = None
            if request is not None and getattr(request.user, "is_authenticated", False):
                visibles = {str(e.pk) for e in get_empresas_visible(request.user)}
            elif empresa is not None:
                visibles = {str(empresa.pk)}
            empresa_ref = str(empresa.pk) if empresa is not None else None
            validar_fk_empresa(prediccion, "prediccion", empresa_ref, visibles, etiqueta="Predicción")
        return attrs


class AgenteDefinicionSerializer(NulSafeSerializerMixin, serializers.ModelSerializer):
    presupuesto_tokens_max = serializers.IntegerField(required=False, default=4096, min_value=64, max_value=32768)
    rate_limit_por_hora = serializers.IntegerField(required=False, default=30, min_value=1, max_value=10000)

    class Meta:
        model = AgenteDefinicion
        fields = [
            "id_agente",
            "id_empresa",
            "codigo",
            "nombre",
            "descripcion",
            "instrucciones",
            "tools_mcp_permitidas",
            "modelo_preferido",
            "nivel_autonomia",
            "trigger_tipo",
            "presupuesto_tokens_max",
            "rate_limit_por_hora",
            "activo",
            "creado_por",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_agente", "id_empresa", "creado_por", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        codigo = attrs.get("codigo") or (self.instance.codigo if self.instance is not None else "")
        if codigo:
            request = self.context.get("request") if hasattr(self, "context") else None
            empresa = self.instance.id_empresa if self.instance is not None else None
            if empresa is None and request is not None and getattr(request.user, "is_authenticated", False):
                empresa = resolver_empresa_activa(request)
            if empresa is not None:
                qs = AgenteDefinicion.objects.filter(id_empresa=empresa, codigo=codigo)
                if self.instance is not None:
                    qs = qs.exclude(pk=self.instance.pk)
                if qs.exists():
                    raise serializers.ValidationError({"codigo": "Ya existe un agente con este código en la empresa."})
        return attrs

    def validate_codigo(self, value: str) -> str:
        clean = (value or "").strip().lower()
        if not _CODIGO_AGENTE_RE.match(clean):
            raise serializers.ValidationError("El código debe tener 2–63 caracteres minúsculas, dígitos, '-' o '_'.")
        return clean

    def validate_tools_mcp_permitidas(self, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise serializers.ValidationError("tools_mcp_permitidas debe ser una lista de nombres de herramientas.")
        salida = []
        for item in value:
            t = str(item or "").strip()
            if t and t not in salida:
                salida.append(t)
        return salida


class EjecutarAgenteL2InputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    prompt = serializers.CharField(required=True, min_length=1, max_length=4000)


class DiagnosticoAutoMejoraInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    empresa_id = serializers.UUIDField(required=False, allow_null=True)
    min_muestras = serializers.IntegerField(required=False, default=5, min_value=1, max_value=1000)
    degradar_automatico = serializers.BooleanField(required=False, default=True)


class AplicarAutonomiaInputSerializer(NulSafeSerializerMixin, serializers.Serializer):
    empresa_id = serializers.UUIDField(required=False, allow_null=True)
    agente = serializers.CharField(required=True, min_length=2, max_length=50)
    nivel_autonomia = serializers.ChoiceField(choices=["SOMBRA", "SUGERENCIA", "AUTONOMO"])
