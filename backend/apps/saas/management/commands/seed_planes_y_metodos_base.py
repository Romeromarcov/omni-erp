"""Management command idempotente para sembrar planes SaaS y métodos de pago base."""

from apps.saas.seed_data import sembrar_planes_y_metodos_base
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Siembra planes SaaS base (Gratuito, Starter, PyME, Enterprise) y métodos de pago globales."

    def handle(self, *args, **options):
        # Nota RLS: sembrar_planes_y_metodos_base ejecuta bajo rls.rls_bypass()
        # porque Plan y el catálogo global de MetodoPago (empresa=None) no pertenecen a un tenant.
        res = sembrar_planes_y_metodos_base()
        self.stdout.write(
            self.style.SUCCESS(
                "Planes y métodos base listos "
                f"(planes_creados={res['planes_creados']}, "
                f"planes_actualizados={res['planes_actualizados']}, "
                f"metodos_creados={res['metodos_creados']})."
            )
        )
