"""Tests unitarios para `apps.core.management.commands.mapa_superficie`."""

import sys
from types import SimpleNamespace

import pytest

from apps.core.management.commands.mapa_superficie import (
    _collect_mcp_tools,
    _matriz_mcp_celery_commands,
)

pytestmark = pytest.mark.unit


def test_collect_mcp_tools_incluye_builtins_y_descubiertas():
    """Verifica que el colector real incluya tools core + _DISCOVERED_TOOLS."""
    from apps.core import mcp_server

    tools = dict(_collect_mcp_tools())
    assert "omni_ping" in tools
    assert tools["omni_ping"] == "apps.core.mcp_server"
    assert "core_estado_mfa_usuario" in tools
    assert tools["core_estado_mfa_usuario"] == "apps.core.mcp_server"
    assert len(tools) >= len(mcp_server._BUILTIN_TOOL_MODULES) + len(mcp_server._DISCOVERED_TOOLS)
    for nombre in mcp_server._DISCOVERED_TOOLS:
        assert nombre in tools


def test_collect_mcp_tools_ramas_fallback_y_dedup(monkeypatch):
    """Cubre las ramas de catálogo, _DISCOVERED_TOOLS, FastMCP _tool_manager y vars()."""

    def fn_descubierta():
        return None

    fn_descubierta.__module__ = "apps.ventas.mcp"

    def fn_fastmcp():
        return None

    fn_fastmcp.__module__ = "apps.crm.mcp"

    def omni_extra():
        return None

    def core_extra():
        return None

    fake_mod = SimpleNamespace(
        _catalogo_tools_completo=lambda: [
            {"name": "", "origen": "core"},
            {"name": "omni_ping", "origen": "core"},
            {"name": "agentes_ping", "origen": "apps.agentes.mcp"},
        ],
        _DISCOVERED_TOOLS={"ventas_descubierta": fn_descubierta},
        mcp=SimpleNamespace(
            _tool_manager=SimpleNamespace(
                list_tools=lambda: [
                    SimpleNamespace(name="", fn=None),
                    SimpleNamespace(name="crm_fastmcp", fn=fn_fastmcp),
                ]
            )
        ),
        omni_extra=omni_extra,
        core_extra=core_extra,
    )
    monkeypatch.setitem(sys.modules, "apps.core.mcp_server", fake_mod)

    resultado = dict(_collect_mcp_tools())
    assert resultado == {
        "agentes_ping": "apps.agentes.mcp",
        "core_extra": "apps.core.mcp_server",
        "crm_fastmcp": "apps.crm.mcp",
        "omni_extra": "apps.core.mcp_server",
        "omni_ping": "apps.core.mcp_server",
        "ventas_descubierta": "apps.ventas.mcp",
    }


def test_collect_mcp_tools_import_error_retorna_vacio(monkeypatch):
    """Si apps.core.mcp_server falla al importar, retorna lista vacía sin romper."""
    monkeypatch.setitem(sys.modules, "apps.core.mcp_server", None)
    assert _collect_mcp_tools() == []


def test_matriz_mcp_celery_commands_reporta_totales(monkeypatch):
    """Verifica el render de la matriz MCP/Celery/Commands con el total real."""
    from apps.core import mcp_server

    contenido = _matriz_mcp_celery_commands()
    esperado_total = len(mcp_server._catalogo_tools_completo())
    assert f"_Total tools MCP: {esperado_total}_" in contenido
    assert "| `core_estado_mfa_usuario` | apps.core.mcp_server |" in contenido
    assert "apps.ventas.mcp" in contenido
