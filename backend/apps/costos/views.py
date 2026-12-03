from apps.core.viewsets import BaseModelViewSet, get_empresas_visible

from . import models, serializers


def _empresas(request):
    return get_empresas_visible(request.user)


class CostoProduccionViewSet(BaseModelViewSet):
    queryset = models.CostoProduccion.objects.all()
    serializer_class = serializers.CostoProduccionSerializer

    def get_queryset(self):
        # R-CODE-1
        return models.CostoProduccion.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_empresa", "id_orden_produccion", "id_moneda"
        )


class CostoEstandarProductoViewSet(BaseModelViewSet):
    queryset = models.CostoEstandarProducto.objects.all()
    serializer_class = serializers.CostoEstandarProductoSerializer

    def get_queryset(self):
        # R-CODE-1
        return models.CostoEstandarProducto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_empresa", "id_producto", "id_moneda"
        )


class AnalisisVariacionCostoViewSet(BaseModelViewSet):
    queryset = models.AnalisisVariacionCosto.objects.all()
    serializer_class = serializers.AnalisisVariacionCostoSerializer

    def get_queryset(self):
        # R-CODE-1
        return models.AnalisisVariacionCosto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_empresa", "id_orden_produccion", "id_producto"
        )
