from rest_framework import serializers

from apps.core.serializer_mixins import NulSafeSerializerMixin

from .dsl import get_config_activa
from .models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP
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
