from datetime import timedelta
from django.db.models import Avg, Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.viewsets import BaseModelViewSet, NulSafeFilterMixin, get_empresas_visible, validar_uuid_param

from .models import BaseConocimientoArticulo, CategoriaTicket, FeedbackCliente, InteraccionTicket, TicketSoporte
from .serializers import (
    BaseConocimientoArticuloSerializer,
    CategoriaTicketSerializer,
    FeedbackClienteSerializer,
    InteraccionTicketSerializer,
    TicketSoporteSerializer,
)
from .services import ServicioClienteError, crear_o_vincular_rma, evaluar_sla_ticket, evaluar_sla_tickets_queryset


def _empresas(request):
    return get_empresas_visible(request.user)


class CategoriaTicketViewSet(BaseModelViewSet):
    queryset = CategoriaTicket.objects.all()
    serializer_class = CategoriaTicketSerializer
    filterset_fields = ["activo", "id_empresa"]
    search_fields = ["nombre_categoria", "descripcion"]
    ordering_fields = ["nombre_categoria"]
    ordering = ["nombre_categoria"]

    def get_queryset(self):
        # R-CODE-1
        return CategoriaTicket.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def activas(self, request):
        """Obtiene categorías activas"""
        categorias_activas = self.get_queryset().filter(activo=True)
        serializer = self.get_serializer(categorias_activas, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def estadisticas(self, request, pk=None):
        """Obtiene estadísticas de tickets por categoría"""
        categoria = self.get_object()

        tickets_count = TicketSoporte.objects.filter(id_categoria_ticket=categoria).count()
        tickets_abiertos = TicketSoporte.objects.filter(
            id_categoria_ticket=categoria, estado_ticket__in=["ABIERTO", "ASIGNADO", "EN_PROGRESO"]
        ).count()
        tickets_cerrados = TicketSoporte.objects.filter(id_categoria_ticket=categoria, estado_ticket="CERRADO").count()

        return Response(
            {
                "total_tickets": tickets_count,
                "tickets_abiertos": tickets_abiertos,
                "tickets_cerrados": tickets_cerrados,
                "porcentaje_resolucion": (tickets_cerrados / max(tickets_count, 1)) * 100,
            }
        )


class TicketSoporteViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = TicketSoporte.objects.all()
    serializer_class = TicketSoporteSerializer
    filterset_fields = [
        "estado_ticket",
        "prioridad",
        "id_categoria_ticket",
        "id_empresa",
        "id_cliente",
        "id_contacto",
        "id_producto",
        "id_factura",
        "id_pedido",
        "id_devolucion",
        "sla_incumplido",
        "id_cliente_temp",
        "id_agente_asignado",
        "id_agente_asignado_temp",
    ]
    search_fields = ["numero_ticket", "asunto", "descripcion"]
    ordering_fields = ["fecha_apertura", "fecha_ultima_actualizacion", "prioridad"]
    ordering = ["-fecha_apertura"]

    def get_queryset(self):
        # R-CODE-1
        return TicketSoporte.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def abiertos(self, request):
        """Obtiene tickets abiertos"""
        agente_id = request.query_params.get("agente_id")
        filters = {"estado_ticket__in": ["ABIERTO", "ASIGNADO", "EN_PROGRESO", "ESCALADO"]}
        if agente_id:
            filters["id_agente_asignado_temp"] = agente_id

        tickets_abiertos = self.get_queryset().filter(**filters)
        serializer = self.get_serializer(tickets_abiertos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def por_prioridad(self, request):
        """Obtiene tickets filtrados por prioridad"""
        prioridad = request.query_params.get("prioridad")
        if not prioridad:
            return Response({"error": "Debe especificar la prioridad"}, status=status.HTTP_400_BAD_REQUEST)

        tickets = self.get_queryset().filter(prioridad=prioridad)
        serializer = self.get_serializer(tickets, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def asignar_agente(self, request, pk=None):
        """Asigna un agente a un ticket"""
        ticket = self.get_object()
        agente_id = request.data.get("agente_id")

        if not agente_id:
            return Response({"error": "Debe especificar el ID del agente"}, status=status.HTTP_400_BAD_REQUEST)

        if str(agente_id).strip().isdigit():
            from apps.rrhh.models import Empleado

            empleado = Empleado.objects.filter(pk=int(str(agente_id).strip()), empresa=ticket.id_empresa).first()
            if empleado is None:
                return Response({"error": "Agente no encontrado en la empresa."}, status=status.HTTP_404_NOT_FOUND)
            ticket.id_agente_asignado = empleado
        else:
            ticket.id_agente_asignado_temp = validar_uuid_param(str(agente_id), "agente_id")
        ticket.estado_ticket = "ASIGNADO"
        ticket.save()

        # Crear interacción de asignación
        InteraccionTicket.objects.create(
            id_ticket=ticket,
            tipo_interaccion="ASIGNACION",
            contenido=f"Ticket asignado al agente {agente_id}",
            id_usuario_interactor_temp=request.user.pk if hasattr(request.user, "pk") else None,
        )

        serializer = self.get_serializer(ticket)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def cambiar_estado(self, request, pk=None):
        """Cambia el estado de un ticket"""
        ticket = self.get_object()
        nuevo_estado = request.data.get("estado")
        comentario = request.data.get("comentario", "")

        estados_validos = [
            "ABIERTO",
            "ASIGNADO",
            "EN_PROGRESO",
            "PENDIENTE_CLIENTE",
            "RESUELTO",
            "CERRADO",
            "ESCALADO",
        ]

        if nuevo_estado not in estados_validos:
            return Response(
                {"error": f'Estado inválido. Estados válidos: {", ".join(estados_validos)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        estado_anterior = ticket.estado_ticket
        ticket.estado_ticket = nuevo_estado

        # Si se resuelve/cierra el ticket, establecer fecha de cierre y evaluar SLA
        if nuevo_estado in ("RESUELTO", "CERRADO") and ticket.fecha_cierre is None:
            ticket.fecha_cierre = timezone.now()

        ticket.save()
        evaluar_sla_ticket(ticket, guardar=True)

        # Crear interacción de cambio de estado
        InteraccionTicket.objects.create(
            id_ticket=ticket,
            tipo_interaccion="CAMBIO_ESTADO",
            contenido=f"Estado cambiado de {estado_anterior} a {nuevo_estado}. {comentario}",
            id_usuario_interactor_temp=request.user.pk if hasattr(request.user, "pk") else None,
        )

        serializer = self.get_serializer(ticket)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def escalar(self, request, pk=None):
        """Escala un ticket"""
        ticket = self.get_object()
        razon = request.data.get("razon", "")
        nuevo_agente_id = request.data.get("nuevo_agente_id")

        ticket.estado_ticket = "ESCALADO"
        if ticket.prioridad != "URGENTE":
            ticket.prioridad = "ALTA"

        if nuevo_agente_id:
            if str(nuevo_agente_id).strip().isdigit():
                from apps.rrhh.models import Empleado

                empleado = Empleado.objects.filter(
                    pk=int(str(nuevo_agente_id).strip()), empresa=ticket.id_empresa
                ).first()
                if empleado is None:
                    return Response({"error": "Agente no encontrado en la empresa."}, status=status.HTTP_404_NOT_FOUND)
                ticket.id_agente_asignado = empleado
            else:
                ticket.id_agente_asignado_temp = validar_uuid_param(str(nuevo_agente_id), "nuevo_agente_id")

        ticket.save()
        evaluar_sla_ticket(ticket, guardar=True)

        # Crear interacción de escalación
        InteraccionTicket.objects.create(
            id_ticket=ticket,
            tipo_interaccion="CAMBIO_ESTADO",
            contenido=f"Ticket escalado. Razón: {razon}",
            id_usuario_interactor_temp=request.user.pk if hasattr(request.user, "pk") else None,
        )

        serializer = self.get_serializer(ticket)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="vincular-rma")
    def vincular_rma(self, request, pk=None):
        """Vincula o crea una devolución/RMA de ventas asociada al ticket."""
        ticket = self.get_object()
        id_devolucion_raw = request.data.get("id_devolucion")
        devolucion_existente = None
        if id_devolucion_raw:
            from apps.ventas.models import DevolucionVenta

            dev_uuid = validar_uuid_param(str(id_devolucion_raw), "id_devolucion")
            devolucion_existente = DevolucionVenta.objects.filter(
                pk=dev_uuid, id_empresa__in=_empresas(request)
            ).first()
            if devolucion_existente is None:
                return Response(
                    {"error": "Devolución RMA no encontrada."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        try:
            devolucion = crear_o_vincular_rma(
                ticket,
                motivo_devolucion=request.data.get("motivo_devolucion", "DEFECTO"),
                usuario=request.user,
                devolucion_existente=devolucion_existente,
                observaciones=str(request.data.get("observaciones") or ""),
            )
        except ServicioClienteError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)

        ticket.refresh_from_db()
        data = self.get_serializer(ticket).data
        data["rma_numero_devolucion"] = devolucion.numero_devolucion
        data["rma_estado"] = devolucion.estado
        return Response(data, status=status.HTTP_200_OK if devolucion_existente else status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="evaluar-sla")
    def evaluar_sla(self, request):
        """Evalúa el estado SLA de los tickets abiertos del tenant."""
        abiertos = self.get_queryset().exclude(estado_ticket__in=["RESUELTO", "CERRADO"])
        resumen = evaluar_sla_tickets_queryset(abiertos)
        return Response(resumen)

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        """Obtiene métricas para dashboard de servicio al cliente"""
        agente_id = request.query_params.get("agente_id")

        filters = {}
        if agente_id:
            filters["id_agente_asignado_temp"] = agente_id

        queryset = self.get_queryset().filter(**filters)

        # Métricas generales
        total_tickets = queryset.count()
        tickets_abiertos = queryset.filter(
            estado_ticket__in=["ABIERTO", "ASIGNADO", "EN_PROGRESO", "ESCALADO"]
        ).count()
        tickets_cerrados_hoy = queryset.filter(
            estado_ticket="CERRADO", fecha_cierre__date=timezone.localdate()
        ).count()

        # Tickets por prioridad
        tickets_por_prioridad = queryset.values("prioridad").annotate(count=Count("id_ticket"))

        # Tickets por estado
        tickets_por_estado = queryset.values("estado_ticket").annotate(count=Count("id_ticket"))

        # Tiempo promedio de resolución (últimos 30 días)
        tickets_cerrados_recientes = queryset.filter(
            estado_ticket="CERRADO", fecha_cierre__gte=timezone.now() - timedelta(days=30)
        )

        tiempo_promedio = 0
        if tickets_cerrados_recientes.exists():
            tiempos_resolucion = []
            for ticket in tickets_cerrados_recientes:
                if ticket.fecha_cierre:
                    tiempo_resolucion = (ticket.fecha_cierre - ticket.fecha_apertura).total_seconds() / 3600
                    tiempos_resolucion.append(tiempo_resolucion)

            if tiempos_resolucion:
                tiempo_promedio = sum(tiempos_resolucion) / len(tiempos_resolucion)

        return Response(
            {
                "total_tickets": total_tickets,
                "tickets_abiertos": tickets_abiertos,
                "tickets_cerrados_hoy": tickets_cerrados_hoy,
                "tickets_sla_incumplido": queryset.filter(sla_incumplido=True).count(),
                "tiempo_promedio_resolucion_horas": round(tiempo_promedio, 2),
                "tickets_por_prioridad": list(tickets_por_prioridad),
                "tickets_por_estado": list(tickets_por_estado),
            }
        )


class InteraccionTicketViewSet(BaseModelViewSet):
    queryset = InteraccionTicket.objects.all()
    serializer_class = InteraccionTicketSerializer
    filterset_fields = ["id_ticket", "tipo_interaccion", "id_usuario_interactor_temp"]
    search_fields = ["contenido"]
    ordering_fields = ["fecha_hora_interaccion"]
    ordering = ["fecha_hora_interaccion"]

    def get_queryset(self):
        # R-CODE-1 via TicketSoporte → id_empresa
        return InteraccionTicket.objects.filter(id_ticket__id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["post"])
    def agregar_comentario(self, request):
        """Agrega un comentario a un ticket"""
        ticket_id = request.data.get("ticket_id")
        contenido = request.data.get("contenido")

        if not ticket_id or not contenido:
            return Response({"error": "ticket_id y contenido son requeridos"}, status=status.HTTP_400_BAD_REQUEST)

        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            ticket = TicketSoporte.objects.get(pk=ticket_id, id_empresa__in=_empresas(request))
        except (TicketSoporte.DoesNotExist, DjangoValidationError, ValueError, TypeError):
            return Response({"error": "Ticket no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        interaccion = InteraccionTicket.objects.create(
            id_ticket=ticket,
            tipo_interaccion="COMENTARIO",
            contenido=contenido,
            id_usuario_interactor_temp=request.user.pk if hasattr(request.user, "pk") else None,
        )

        serializer = self.get_serializer(interaccion)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BaseConocimientoArticuloViewSet(BaseModelViewSet):
    queryset = BaseConocimientoArticulo.objects.all()
    serializer_class = BaseConocimientoArticuloSerializer
    filterset_fields = ["activo", "visibilidad", "id_categoria_ticket", "id_empresa"]
    search_fields = ["titulo", "contenido", "palabras_clave"]
    ordering_fields = ["titulo", "fecha_publicacion", "fecha_ultima_revision"]
    ordering = ["-fecha_ultima_revision"]

    def get_queryset(self):
        # R-CODE-1
        return BaseConocimientoArticulo.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def publicos(self, request):
        """Obtiene artículos públicos"""
        categoria_id = request.query_params.get("categoria_id")
        filters = {"activo": True, "visibilidad": "PUBLICA"}
        if categoria_id:
            filters["id_categoria_ticket"] = categoria_id

        articulos = self.get_queryset().filter(**filters)
        serializer = self.get_serializer(articulos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def buscar(self, request):
        """Busca artículos por palabras clave"""
        query = request.query_params.get("q")
        if not query:
            return Response({"error": "Debe especificar una consulta de búsqueda"}, status=status.HTTP_400_BAD_REQUEST)

        # Buscar en título, contenido y palabras clave
        articulos = (
            self.get_queryset()
            .filter(activo=True)
            .filter(Q(titulo__icontains=query) | Q(contenido__icontains=query) | Q(palabras_clave__icontains=query))
        )

        serializer = self.get_serializer(articulos, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def actualizar_revision(self, request, pk=None):
        """Actualiza la fecha de última revisión del artículo"""
        articulo = self.get_object()
        articulo.fecha_ultima_revision = timezone.now()
        articulo.save()

        serializer = self.get_serializer(articulo)
        return Response(serializer.data)


class FeedbackClienteViewSet(BaseModelViewSet):
    queryset = FeedbackCliente.objects.all()
    serializer_class = FeedbackClienteSerializer
    filterset_fields = ["tipo_feedback", "id_empresa", "id_cliente_temp", "id_ticket_origen", "calificacion"]
    search_fields = ["comentarios"]
    ordering_fields = ["fecha_feedback", "calificacion"]
    ordering = ["-fecha_feedback"]

    def get_queryset(self):
        # R-CODE-1
        return FeedbackCliente.objects.filter(id_empresa__in=_empresas(self.request))

    @action(detail=False, methods=["get"])
    def estadisticas_satisfaccion(self, request):
        """Obtiene estadísticas de satisfacción del cliente"""
        fecha_desde = request.query_params.get("fecha_desde")
        fecha_hasta = request.query_params.get("fecha_hasta")

        filters = {"tipo_feedback": "ENCUESTA_SATISFACCION", "calificacion__isnull": False}
        if fecha_desde:
            filters["fecha_feedback__date__gte"] = fecha_desde
        if fecha_hasta:
            filters["fecha_feedback__date__lte"] = fecha_hasta

        feedback = self.get_queryset().filter(**filters)

        if not feedback.exists():
            return Response({"total_respuestas": 0, "calificacion_promedio": 0, "distribución_calificaciones": {}})

        # Calcular estadísticas
        total_respuestas = feedback.count()
        calificacion_promedio = feedback.aggregate(Avg("calificacion"))["calificacion__avg"] or 0

        # Distribución de calificaciones
        distribucion = feedback.values("calificacion").annotate(count=Count("id_feedback")).order_by("calificacion")

        return Response(
            {
                "total_respuestas": total_respuestas,
                "calificacion_promedio": round(calificacion_promedio, 2),
                "distribucion_calificaciones": {str(item["calificacion"]): item["count"] for item in distribucion},
            }
        )

    @action(detail=False, methods=["get"])
    def por_tipo(self, request):
        """Obtiene feedback filtrado por tipo"""
        tipo = request.query_params.get("tipo")
        empresa_id = request.query_params.get("empresa_id")

        if not tipo:
            return Response({"error": "Debe especificar el tipo de feedback"}, status=status.HTTP_400_BAD_REQUEST)

        feedback = self.get_queryset().filter(tipo_feedback=tipo)
        serializer = self.get_serializer(feedback, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def quejas_sugerencias(self, request):
        """Obtiene quejas y sugerencias"""
        feedback = self.get_queryset().filter(tipo_feedback__in=["QUEJA", "SUGERENCIA"])
        serializer = self.get_serializer(feedback, many=True)
        return Response(serializer.data)
