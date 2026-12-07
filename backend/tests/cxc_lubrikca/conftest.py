"""Fixtures locales para la suite CxC Lubrikca (habilita el módulo opt-in ADR-019)."""

import pytest


@pytest.fixture
def empresa_a(empresa_a):
    empresa_a.modulos_activos = ["cxc-lubrikca"]
    empresa_a.save(update_fields=["modulos_activos"])
    return empresa_a


@pytest.fixture
def empresa_b(empresa_b):
    empresa_b.modulos_activos = ["cxc-lubrikca"]
    empresa_b.save(update_fields=["modulos_activos"])
    return empresa_b
