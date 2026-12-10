"""Management command idempotente para cargar los 87 conceptos oficiales ISLR SENIAT (Decreto 1.808)."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.core.rls import rls_bypass
from apps.fiscal.catalogo_islr_seniat import cargar_catalogo_islr_seniat


class Command(BaseCommand):
    # Nota RLS: ConceptoRetencionISLR es catálogo regulatorio global SENIAT (sin id_empresa);
    # se ejecuta bajo rls_bypass explícito desde estado fail-closed.
    help = "Carga de forma idempotente el catálogo oficial SENIAT de 87 conceptos ISLR (001..087)."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--sobrescribir",
            action="store_true",
            default=False,
            help="Actualiza también los códigos oficiales 001..087 ya existentes.",
        )

    def handle(self, *args, **options) -> None:
        with rls_bypass():
            res = cargar_catalogo_islr_seniat(sobrescribir_existentes=bool(options.get("sobrescribir")))
        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo ISLR SENIAT procesado: total={res['total_catalogo']}, "
                f"creados={res['creados']}, actualizados={res['actualizados']}, "
                f"existentes={res['existentes']}."
            )
        )
