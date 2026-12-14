"""Paginador estándar de Omni ERP con soporte seguro de ``?page_size=`` acotado."""

from __future__ import annotations

from rest_framework.pagination import PageNumberPagination


class OmniPageNumberPagination(PageNumberPagination):
    """Mantiene ``page_size = 20`` por defecto y permite ``?page_size=N`` hasta ``500``."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 500
