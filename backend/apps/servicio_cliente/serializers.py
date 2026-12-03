from rest_framework import serializers

from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from . import models
from .services import calcular_fecha_limite_sla, evaluar_sla_ticket

# Serializadores para servicio_cliente
# Ejemplo:
# class TuModeloSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = models.TuModelo
#         fields = '__all__'

# Serializadores agregados automáticamente


class CategoriaTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.CategoriaTicket
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_categoria_ticket",
            "nombre_categoria",
            "descripcion",
            "activo",
            "id_empresa",
        ]


class TicketSoporteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        empresa_ref = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)

        for campo, etiqueta in (
            ("id_categoria_ticket", "Categoría de ticket"),
            ("id_cliente", "Cliente"),
            ("id_contacto", "Contacto"),
            ("id_producto", "Producto"),
            ("id_factura", "Factura"),
            ("id_pedido", "Pedido"),
            ("id_devolucion", "Devolución/RMA"),
            ("id_agente_asignado", "Agente asignado"),
        ):
            obj = attrs.get(campo, getattr(self.instance, campo, None))
            if obj is not None:
                validar_fk_empresa(obj, campo, empresa_ref, visibles, etiqueta=etiqueta)

        reportante = attrs.get("id_usuario_reporta", getattr(self.instance, "id_usuario_reporta", None))
        if reportante is not None and empresa_ref is not None:
            if not reportante.empresas.filter(pk=empresa_ref).exists():
                raise serializers.ValidationError(
                    {"id_usuario_reporta": "El usuario reportante no pertenece a la empresa del ticket."}
                )

        return attrs

    def create(self, validated_data):
        if validated_data.get("id_cliente") is not None and validated_data.get("id_cliente_temp") is None:
            validated_data["id_cliente_temp"] = validated_data["id_cliente"].pk
        if validated_data.get("fecha_limite_sla") is None:
            limite = validated_data.get("sla_vencimiento") or calcular_fecha_limite_sla(
                validated_data.get("prioridad", "MEDIA")
            )
            validated_data["fecha_limite_sla"] = limite
            validated_data["sla_vencimiento"] = limite
        elif validated_data.get("sla_vencimiento") is None:
            validated_data["sla_vencimiento"] = validated_data["fecha_limite_sla"]
        ticket = super().create(validated_data)
        evaluar_sla_ticket(ticket, guardar=True)
        return ticket

    def update(self, instance, validated_data):
        prioridad_anterior = instance.prioridad
        if validated_data.get("id_cliente") is not None and "id_cliente_temp" not in validated_data:
            validated_data["id_cliente_temp"] = validated_data["id_cliente"].pk
        if (
            "prioridad" in validated_data
            and validated_data["prioridad"] != prioridad_anterior
            and "fecha_limite_sla" not in validated_data
            and instance.estado_ticket not in ("RESUELTO", "CERRADO")
        ):
            nuevo_limite = calcular_fecha_limite_sla(validated_data["prioridad"], instance.fecha_apertura)
            validated_data["fecha_limite_sla"] = nuevo_limite
            validated_data["sla_vencimiento"] = nuevo_limite
        ticket = super().update(instance, validated_data)
        evaluar_sla_ticket(ticket, guardar=True)
        return ticket

    class Meta:
        model = models.TicketSoporte
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_ticket",
            "numero_ticket",
            "asunto",
            "descripcion",
            "id_cliente",
            "id_contacto",
            "id_producto",
            "id_factura",
            "id_pedido",
            "id_devolucion",
            "id_cliente_temp",
            "id_usuario_reporta",
            "id_usuario_reporta_temp",
            "prioridad",
            "estado_ticket",
            "id_agente_asignado",
            "id_agente_asignado_temp",
            "fecha_apertura",
            "fecha_ultima_actualizacion",
            "fecha_cierre",
            "fecha_limite_sla",
            "sla_vencimiento",
            "sla_incumplido",
            "id_empresa",
            "id_categoria_ticket",
        ]
        read_only_fields = ["sla_incumplido", "fecha_apertura", "fecha_ultima_actualizacion"]


class InteraccionTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.InteraccionTicket
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_interaccion",
            "fecha_hora_interaccion",
            "tipo_interaccion",
            "id_usuario_interactor_temp",
            "contenido",
            "fecha_creacion",
            "id_ticket",
        ]


class BaseConocimientoArticuloSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.BaseConocimientoArticulo
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_articulo",
            "titulo",
            "contenido",
            "palabras_clave",
            "fecha_publicacion",
            "fecha_ultima_revision",
            "activo",
            "visibilidad",
            "id_empresa",
            "id_categoria_ticket",
        ]


class FeedbackClienteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        empresa_ref = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)
        cliente = attrs.get("id_cliente", getattr(self.instance, "id_cliente", None))
        if cliente is not None:
            validar_fk_empresa(cliente, "id_cliente", empresa_ref, visibles, etiqueta="Cliente")
        ticket = attrs.get("id_ticket_origen", getattr(self.instance, "id_ticket_origen", None))
        if ticket is not None:
            validar_fk_empresa(ticket, "id_ticket_origen", empresa_ref, visibles, etiqueta="Ticket")
        return attrs

    class Meta:
        model = models.FeedbackCliente
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_feedback",
            "id_cliente",
            "id_cliente_temp",
            "fecha_feedback",
            "calificacion",
            "comentarios",
            "tipo_feedback",
            "id_empresa",
            "id_ticket_origen",
        ]
