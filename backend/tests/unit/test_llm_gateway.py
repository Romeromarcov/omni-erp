"""
Tests del gateway LLM (apps/core/llm_gateway.py) — Plan 05 · P2-1.

Todo sin red: el SDK de anthropic se usa solo para construir excepciones
tipadas reales; los clientes son mocks. Cubre:

  - Fallback en cascada: principal falla → alterno responde → LLMUnavailable.
  - Circuit breaker por proveedor: abre tras N fallos consecutivos, falla
    rápido mientras está abierto y se recupera pasada la ventana.
  - Timeouts/reintentos configurados por env al construir el cliente.
  - Streaming: fallback al abrir, passthrough de text_stream/get_final_message,
    propagación de errores del cuerpo.
  - Registro de consumo por tenant (log estructurado + hook P2-3).
  - Superficie: ningún SDK instanciado ni modelo hardcodeado fuera del gateway.
"""

import logging
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import anthropic as sdk_anthropic
import httpx
import pytest

from apps.core import llm_gateway
from apps.core.llm_gateway import (
    LLMGateway,
    LLMResult,
    LLMUnavailable,
    PROVEEDOR_ANTHROPIC,
    USO_AGENTE,
    USO_ANALISIS,
    USO_CHAT,
)

pytestmark = pytest.mark.unit

_ENVS_GATEWAY = (
    "LLM_PROVIDER",
    "LLM_MODEL",
    "LLM_MODEL_CHAT",
    "LLM_MODEL_ANALISIS",
    "LLM_MODEL_CONSTRUCTOR",
    "LLM_MODEL_FALLBACK",
    "LLM_BASE_URL",
    "LLM_TIMEOUT",
    "LLM_MAX_RETRIES",
    "LLM_CB_UMBRAL",
    "LLM_CB_VENTANA",
    "LLM_PRICING_JSON",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "OPENROUTER_API_KEY",
    "GROQ_API_KEY",
    "DEEPSEEK_API_KEY",
    "ZAI_API_KEY",
    "KIMI_API_KEY",
    "NVIDIA_API_KEY",
    "MISTRAL_API_KEY",
    "XAI_API_KEY",
    "TOGETHER_API_KEY",
    "OLLAMA_API_KEY",
    "OPENAI_COMPATIBLE_API_KEY",
)


@pytest.fixture(autouse=True)
def _entorno_limpio(monkeypatch):
    """Aísla env y estado del circuito compartido en cada test del módulo."""
    for var in _ENVS_GATEWAY:
        monkeypatch.delenv(var, raising=False)
    llm_gateway.resetear_circuito()
    yield
    llm_gateway.resetear_circuito()


# ── Helpers ───────────────────────────────────────────────────────────────────


def _respuesta_ok(texto="hola", tokens_in=11, tokens_out=7, stop="end_turn"):
    return SimpleNamespace(
        content=[SimpleNamespace(text=texto)],
        usage=SimpleNamespace(input_tokens=tokens_in, output_tokens=tokens_out),
        stop_reason=stop,
    )


def _exc_conexion():
    return sdk_anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.invalid/v1/messages"))


def _exc_status(codigo):
    peticion = httpx.Request("POST", "https://api.invalid/v1/messages")
    respuesta = httpx.Response(codigo, request=peticion)
    return sdk_anthropic.APIStatusError(f"http {codigo}", response=respuesta, body=None)


class _StreamFalso:
    def __init__(self, textos, final=None):
        self.text_stream = iter(textos)
        self._final = final

    def get_final_message(self):
        return self._final


class _ManagerFalso:
    """Context manager estilo client.messages.stream(...)."""

    def __init__(self, stream=None, error_apertura=None):
        self._stream = stream
        self._error = error_apertura
        self.salidas = []

    def __enter__(self):
        if self._error is not None:
            raise self._error
        return self._stream

    def __exit__(self, *exc_info):
        self.salidas.append(exc_info)
        return False


def _gateway_aislado(client, **kwargs):
    """Gateway con breaker propio (sin tocar el estado compartido)."""
    kwargs.setdefault("breaker", llm_gateway._CircuitBreaker())
    return LLMGateway(client=client, **kwargs)


# ── Resolución de configuración ───────────────────────────────────────────────


class TestConfiguracionModelos:
    def test_defaults_por_uso_son_los_ids_historicos(self):
        assert llm_gateway.modelo_configurado(USO_AGENTE) == "claude-haiku-4-5-20251001"
        assert llm_gateway.modelo_configurado(USO_CHAT) == "claude-sonnet-4-6"
        assert llm_gateway.modelo_configurado(USO_ANALISIS) == "claude-opus-4-5"
        assert llm_gateway.modelo_fallback() == "claude-sonnet-4-6"

    def test_env_sobreescribe_cada_uso(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL", "modelo-agente-x")
        monkeypatch.setenv("LLM_MODEL_CHAT", "modelo-chat-x")
        monkeypatch.setenv("LLM_MODEL_ANALISIS", "modelo-analisis-x")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "modelo-alterno-x")
        assert llm_gateway.modelo_configurado(USO_AGENTE) == "modelo-agente-x"
        assert llm_gateway.modelo_configurado(USO_CHAT) == "modelo-chat-x"
        assert llm_gateway.modelo_configurado(USO_ANALISIS) == "modelo-analisis-x"
        assert llm_gateway.modelo_fallback() == "modelo-alterno-x"

    def test_uso_desconocido_cae_al_default_de_agente(self):
        assert llm_gateway.modelo_configurado("otro") == "claude-haiku-4-5-20251001"

    def test_cascada_deduplica_principal_igual_a_alterno(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL", "mismo-modelo")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "mismo-modelo")
        gw = _gateway_aislado(MagicMock())
        assert gw._cascada(None, USO_AGENTE) == ["mismo-modelo"]

    def test_env_numerico_invalido_usa_default(self, monkeypatch):
        monkeypatch.setenv("LLM_TIMEOUT", "no-es-numero")
        monkeypatch.setenv("LLM_MAX_RETRIES", "tampoco")
        gw = _gateway_aislado(MagicMock())
        assert gw.timeout == 60.0
        assert gw.max_retries == 2


# ── Disponibilidad y cliente ──────────────────────────────────────────────────


class TestDisponibilidad:
    def test_sin_api_key_no_disponible(self):
        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible() is False

    def test_con_api_key_y_sdk_disponible(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "ci-only-dummy-key-llm")
        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible() is True

    def test_cliente_inyectado_siempre_disponible(self):
        assert _gateway_aislado(MagicMock()).disponible() is True

    def test_proveedor_no_soportado(self, monkeypatch):
        monkeypatch.setenv("LLM_PROVIDER", "proveedor-inexistente")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "ci-only-dummy-key-llm")
        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible() is False
        with pytest.raises(LLMUnavailable, match="no soportado"):
            gw.generate(prompt="hola")

    def test_sin_api_key_generate_lanza_llm_unavailable(self):
        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        with pytest.raises(LLMUnavailable, match="ANTHROPIC_API_KEY"):
            gw.generate(prompt="hola")

    def test_cliente_anthropic_con_timeout_y_retries_de_env(self, monkeypatch):
        """LLM_TIMEOUT / LLM_MAX_RETRIES llegan al constructor del SDK."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "ci-only-dummy-key-llm")
        monkeypatch.setenv("LLM_TIMEOUT", "7.5")
        monkeypatch.setenv("LLM_MAX_RETRIES", "4")
        modulo_falso = MagicMock()
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok()
        modulo_falso.Anthropic.return_value = cliente
        monkeypatch.setattr(llm_gateway, "anthropic", modulo_falso)

        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        resultado = gw.generate(prompt="hola")

        assert modulo_falso.Anthropic.call_args.kwargs == {"timeout": 7.5, "max_retries": 4}
        assert resultado.text == "hola"


# ── generate(): contrato y fallback en cascada ────────────────────────────────


class TestGenerate:
    def test_exige_exactamente_prompt_o_messages(self):
        gw = _gateway_aislado(MagicMock())
        with pytest.raises(ValueError):
            gw.generate()
        with pytest.raises(ValueError):
            gw.generate(prompt="a", messages=[{"role": "user", "content": "b"}])

    def test_respuesta_ok_construye_llmresult(self):
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok("texto", 21, 9)
        gw = _gateway_aislado(cliente)

        r = gw.generate(
            prompt="hola",
            system="eres un test",
            max_tokens=99,
            tools=[{"name": "t"}],
        )

        assert isinstance(r, LLMResult)
        assert (r.text, r.input_tokens, r.output_tokens) == ("texto", 21, 9)
        assert r.model == llm_gateway.modelo_configurado(USO_AGENTE)
        assert r.provider == PROVEEDOR_ANTHROPIC
        assert r.stop_reason == "end_turn"
        kwargs = cliente.messages.create.call_args.kwargs
        assert kwargs["system"] == "eres un test"
        assert kwargs["max_tokens"] == 99
        assert kwargs["tools"] == [{"name": "t"}]
        assert kwargs["messages"] == [{"role": "user", "content": "hola"}]

    def test_fallback_al_alterno_cuando_el_principal_falla(self, monkeypatch):
        """Cascada: principal lanza error de disponibilidad → responde el alterno."""
        monkeypatch.setenv("LLM_MODEL", "modelo-principal")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "modelo-alterno")
        cliente = MagicMock()
        cliente.messages.create.side_effect = [_exc_conexion(), _respuesta_ok("plan b")]
        gw = _gateway_aislado(cliente)

        r = gw.generate(prompt="hola")

        assert r.text == "plan b"
        assert r.model == "modelo-alterno"
        modelos_llamados = [c.kwargs["model"] for c in cliente.messages.create.call_args_list]
        assert modelos_llamados == ["modelo-principal", "modelo-alterno"]

    def test_cascada_agotada_lanza_llm_unavailable_tipada(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL", "modelo-principal")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "modelo-alterno")
        cliente = MagicMock()
        cliente.messages.create.side_effect = TimeoutError("sin red")
        gw = _gateway_aislado(cliente)

        with pytest.raises(LLMUnavailable) as excinfo:
            gw.generate(prompt="hola")

        exc = excinfo.value
        assert exc.proveedor == PROVEEDOR_ANTHROPIC
        assert exc.modelos == ["modelo-principal", "modelo-alterno"]
        assert isinstance(exc.causa, TimeoutError)
        # nombre_error desempaqueta la causa original (paridad con los agentes).
        assert llm_gateway.nombre_error(exc) == "TimeoutError"
        assert llm_gateway.nombre_error(ValueError("x")) == "ValueError"

    def test_error_4xx_activa_cascada_pero_no_abre_circuito(self, monkeypatch):
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")  # cualquier fallo contable abriría
        breaker = llm_gateway._CircuitBreaker()
        cliente = MagicMock()
        cliente.messages.create.side_effect = [_exc_status(404), _respuesta_ok("alterno")]
        gw = LLMGateway(client=cliente, breaker=breaker)

        r = gw.generate(prompt="hola")

        assert r.text == "alterno"
        assert breaker.permite(PROVEEDOR_ANTHROPIC)  # el 404 no contó

    @pytest.mark.parametrize("codigo", [429, 500, 529])
    def test_429_y_5xx_cuentan_para_el_circuito(self, monkeypatch, codigo):
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        breaker = llm_gateway._CircuitBreaker()
        cliente = MagicMock()
        cliente.messages.create.side_effect = [_exc_status(codigo), _respuesta_ok()]
        gw = LLMGateway(client=cliente, breaker=breaker)

        gw.generate(prompt="hola")  # el alterno responde

        # El fallo contable abrió el circuito (umbral=1)… y el éxito posterior lo resetea.
        assert breaker.permite(PROVEEDOR_ANTHROPIC)
        estado = breaker._leer(PROVEEDOR_ANTHROPIC)
        assert estado["fallos"] == 0


# ── Circuit breaker ───────────────────────────────────────────────────────────


class TestCircuitBreaker:
    def test_abre_tras_n_fallos_y_falla_rapido(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL", "m1")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "m2")
        monkeypatch.setenv("LLM_CB_UMBRAL", "3")
        monkeypatch.setenv("LLM_CB_VENTANA", "60")
        reloj = {"t": 1000.0}
        breaker = llm_gateway._CircuitBreaker(reloj=lambda: reloj["t"])
        cliente = MagicMock()
        cliente.messages.create.side_effect = _exc_conexion
        gw = LLMGateway(client=cliente, breaker=breaker)

        with pytest.raises(LLMUnavailable):
            gw.generate(prompt="x")  # 2 fallos (principal + alterno)
        with pytest.raises(LLMUnavailable):
            gw.generate(prompt="x")  # 4 fallos → abierto en el 3º
        assert cliente.messages.create.call_count == 4

        # Circuito abierto: falla rápido SIN tocar al proveedor.
        with pytest.raises(LLMUnavailable, match="Circuito abierto"):
            gw.generate(prompt="x")
        assert cliente.messages.create.call_count == 4

    def test_se_recupera_tras_la_ventana_y_el_exito_resetea(self, monkeypatch):
        monkeypatch.setenv("LLM_CB_UMBRAL", "2")
        monkeypatch.setenv("LLM_CB_VENTANA", "60")
        reloj = {"t": 1000.0}
        breaker = llm_gateway._CircuitBreaker(reloj=lambda: reloj["t"])
        cliente = MagicMock()
        cliente.messages.create.side_effect = _exc_conexion
        gw = LLMGateway(client=cliente, breaker=breaker)

        with pytest.raises(LLMUnavailable):
            gw.generate(prompt="x")  # 2 fallos → circuito abierto hasta t+60
        with pytest.raises(LLMUnavailable, match="Circuito abierto"):
            gw.generate(prompt="x")

        # Pasada la ventana, el circuito se semiabre y deja intentar de nuevo.
        reloj["t"] += 61
        cliente.messages.create.side_effect = None
        cliente.messages.create.return_value = _respuesta_ok("de vuelta")
        r = gw.generate(prompt="x")

        assert r.text == "de vuelta"
        assert breaker._leer(PROVEEDOR_ANTHROPIC)["fallos"] == 0  # éxito resetea

    def test_estado_compartido_via_cache_django(self, monkeypatch):
        """Dos breakers `compartido=True` ven el mismo estado (cache de Django)."""
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        b1 = llm_gateway._CircuitBreaker(compartido=True)
        b2 = llm_gateway._CircuitBreaker(compartido=True)
        try:
            b1.registrar_fallo("proveedor-prueba-cache")
            assert b2.permite("proveedor-prueba-cache") is False
        finally:
            b1.reset()
        assert b2.permite("proveedor-prueba-cache") is True

    def test_resetear_circuito_limpia_el_estado_compartido(self, monkeypatch):
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        gw = LLMGateway()  # sin cliente → usa el breaker compartido del módulo
        gw._breaker.registrar_fallo(PROVEEDOR_ANTHROPIC)
        assert gw._breaker.permite(PROVEEDOR_ANTHROPIC) is False
        llm_gateway.resetear_circuito()
        assert gw._breaker.permite(PROVEEDOR_ANTHROPIC) is True


# ── stream() ──────────────────────────────────────────────────────────────────


class TestStream:
    def test_passthrough_de_text_stream_y_final_message(self):
        final = _respuesta_ok("", 30, 12)
        manager = _ManagerFalso(stream=_StreamFalso(["ho", "la"], final=final))
        cliente = MagicMock()
        cliente.messages.stream.return_value = manager
        gw = _gateway_aislado(cliente)

        with gw.stream(messages=[{"role": "user", "content": "hola"}], uso=USO_CHAT) as s:
            assert list(s.text_stream) == ["ho", "la"]
            assert s.get_final_message() is final

        assert manager.salidas == [(None, None, None)]
        kwargs = cliente.messages.stream.call_args.kwargs
        assert kwargs["model"] == llm_gateway.modelo_configurado(USO_CHAT)

    def test_fallback_al_alterno_si_el_principal_no_abre(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL_CHAT", "chat-principal")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "chat-alterno")
        manager_roto = _ManagerFalso(error_apertura=_exc_conexion())
        manager_ok = _ManagerFalso(stream=_StreamFalso(["plan b"]))
        cliente = MagicMock()
        cliente.messages.stream.side_effect = [manager_roto, manager_ok]
        gw = _gateway_aislado(cliente)

        with gw.stream(messages=[{"role": "user", "content": "hola"}], uso=USO_CHAT) as s:
            assert s.model == "chat-alterno"
            assert "".join(s.text_stream) == "plan b"

        modelos = [c.kwargs["model"] for c in cliente.messages.stream.call_args_list]
        assert modelos == ["chat-principal", "chat-alterno"]

    def test_cascada_agotada_en_apertura_lanza_llm_unavailable(self):
        cliente = MagicMock()
        cliente.messages.stream.side_effect = lambda **_: _ManagerFalso(error_apertura=_exc_conexion())
        gw = _gateway_aislado(cliente)

        with pytest.raises(LLMUnavailable):
            with gw.stream(messages=[{"role": "user", "content": "hola"}]):
                pytest.fail("no debe entrar al cuerpo")  # pragma: no cover

    def test_excepcion_del_cuerpo_se_propaga_y_cierra_el_stream(self):
        manager = _ManagerFalso(stream=_StreamFalso(["x"]))
        cliente = MagicMock()
        cliente.messages.stream.return_value = manager
        gw = _gateway_aislado(cliente)

        with pytest.raises(RuntimeError, match="se cayó el consumidor"):
            with gw.stream(messages=[{"role": "user", "content": "hola"}]):
                raise RuntimeError("se cayó el consumidor")

        assert len(manager.salidas) == 1
        assert manager.salidas[0][0] is RuntimeError  # __exit__ recibió el exc_info

    def test_registra_consumo_con_tokens_del_final_message(self, caplog):
        final = _respuesta_ok("", tokens_in=40, tokens_out=15)
        manager = _ManagerFalso(stream=_StreamFalso(["a"], final=final))
        cliente = MagicMock()
        cliente.messages.stream.return_value = manager
        gw = _gateway_aislado(cliente)
        empresa = SimpleNamespace(pk="emp-stream-1")

        with caplog.at_level(logging.INFO, logger="omni.llm_gateway"):
            with gw.stream(messages=[{"role": "user", "content": "hola"}], empresa=empresa) as s:
                list(s.text_stream)

        consumo = [m for m in caplog.messages if "llm_consumo" in m]
        assert len(consumo) == 1
        assert "empresa=emp-stream-1" in consumo[0]
        assert "tokens_in=40" in consumo[0]
        assert "tokens_out=15" in consumo[0]


# ── Registro de consumo (P2-3 básico) ────────────────────────────────────────


class TestConsumo:
    def test_log_estructurado_con_empresa_y_tokens(self, caplog):
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok("ok", 33, 44)
        gw = _gateway_aislado(cliente)
        empresa = SimpleNamespace(pk="emp-123")

        with caplog.at_level(logging.INFO, logger="omni.llm_gateway"):
            gw.generate(prompt="hola", uso=USO_AGENTE, empresa=empresa)

        consumo = [m for m in caplog.messages if "llm_consumo" in m]
        assert len(consumo) == 1
        assert "proveedor=anthropic" in consumo[0]
        assert "uso=agente" in consumo[0]
        assert "empresa=emp-123" in consumo[0]
        assert "tokens_in=33" in consumo[0]
        assert "tokens_out=44" in consumo[0]

    def test_sin_empresa_loguea_guion(self, caplog):
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok()
        gw = _gateway_aislado(cliente)

        with caplog.at_level(logging.INFO, logger="omni.llm_gateway"):
            gw.generate(prompt="hola")

        consumo = [m for m in caplog.messages if "llm_consumo" in m]
        assert "| empresa=- |" in consumo[0]

    def test_usage_ausente_no_rompe(self):
        """Respuestas sin usage (p. ej. mocks de los agentes) → tokens 0."""
        cliente = MagicMock()
        cliente.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(text="ok")], usage=None, stop_reason=None
        )
        gw = _gateway_aislado(cliente)
        r = gw.generate(prompt="hola")
        assert (r.input_tokens, r.output_tokens) == (0, 0)
        assert r.stop_reason is None

    def test_respuesta_magicmock_pura_no_rompe(self):
        """Un cliente MagicMock sin configurar tampoco rompe el gateway."""
        cliente = MagicMock()
        gw = _gateway_aislado(cliente)
        r = gw.generate(prompt="hola")
        assert isinstance(r, LLMResult)
        assert r.text == ""  # sin bloques de texto reales
        assert r.stop_reason is None

    def test_hook_p23_recibe_el_consumo(self, monkeypatch):
        recibido = {}
        monkeypatch.setattr(llm_gateway, "registrar_consumo_hook", recibido.update)
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok("ok", 5, 3)
        gw = _gateway_aislado(cliente)
        empresa = SimpleNamespace(pk="emp-hook")

        gw.generate(prompt="hola", uso=USO_AGENTE, empresa=empresa)

        assert recibido == {
            "proveedor": "anthropic",
            "uso": "agente",
            "modelo": llm_gateway.modelo_configurado(USO_AGENTE),
            "empresa_id": "emp-hook",
            "tokens_entrada": 5,
            "tokens_salida": 3,
            "latencia_ms": recibido["latencia_ms"],
        }

    def test_hook_que_falla_no_rompe_la_llamada(self, monkeypatch, caplog):
        def hook_roto(_):
            raise RuntimeError("hook explotó")

        monkeypatch.setattr(llm_gateway, "registrar_consumo_hook", hook_roto)
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok("ok")
        gw = _gateway_aislado(cliente)

        with caplog.at_level(logging.ERROR, logger="omni.llm_gateway"):
            r = gw.generate(prompt="hola")

        assert r.text == "ok"
        assert any("registrar_consumo_hook" in m for m in caplog.messages)


# ── Bordes defensivos ────────────────────────────────────────────────────────


class TestBordesDefensivos:
    def test_helpers_toleran_valores_raros(self):
        assert llm_gateway._entero("abc") == 0
        assert llm_gateway._entero(None) == 0
        assert llm_gateway._contenido_de(SimpleNamespace()) == []
        assert llm_gateway._contenido_de(SimpleNamespace(content=5)) == []
        assert llm_gateway._texto_de(None) == ""

    def test_llmstream_es_iterable(self):
        class _Interno:
            text_stream = ()

            def __iter__(self):
                return iter([1, 2])

        envuelto = llm_gateway._LLMStream(_Interno(), model="m", provider="p")
        assert list(envuelto) == [1, 2]
        assert envuelto.model == "m"

    def test_sdk_no_instalado_degrada_y_tipifica(self, monkeypatch):
        """Sin SDK importable: disponible() False y generate() LLMUnavailable."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "ci-only-dummy-key-llm")
        monkeypatch.setitem(sys.modules, "anthropic", None)  # import → ImportError
        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible() is False
        with pytest.raises(LLMUnavailable, match="SDK"):
            gw.generate(prompt="x")

    def test_clasificacion_de_errores(self, monkeypatch):
        gw = _gateway_aislado(MagicMock())
        api_err = sdk_anthropic.APIError("x", httpx.Request("POST", "https://api.invalid/v1/messages"), body=None)
        assert gw._es_error_disponibilidad(api_err) is False  # APIError genérico: no cuenta
        assert gw._es_error_disponibilidad(_exc_conexion()) is True
        assert gw._es_error_disponibilidad(_exc_status(400)) is False
        # SDK falso (MagicMock): isinstance lanza TypeError → cuenta por defecto.
        monkeypatch.setattr(llm_gateway, "anthropic", MagicMock())
        assert gw._es_error_disponibilidad(ValueError("x")) is True

    def test_breaker_sin_django_cache_usa_memoria(self, monkeypatch):
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        monkeypatch.setitem(sys.modules, "django.core.cache", None)
        b = llm_gateway._CircuitBreaker(compartido=True)
        b.registrar_fallo("prov-mem")
        assert b.permite("prov-mem") is False
        b.reset()
        assert b.permite("prov-mem") is True

    def test_breaker_con_cache_rota_cae_a_memoria(self, monkeypatch):
        class _CacheRota:
            def get(self, *a, **k):
                raise RuntimeError("cache caída")

            def set(self, *a, **k):
                raise RuntimeError("cache caída")

            def delete(self, *a, **k):
                raise RuntimeError("cache caída")

        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        monkeypatch.setattr(llm_gateway._CircuitBreaker, "_cache", lambda self: _CacheRota())
        b = llm_gateway._CircuitBreaker(compartido=True)
        b.registrar_fallo("prov-roto")
        assert b.permite("prov-roto") is False
        b.reset()
        assert b.permite("prov-roto") is True

    def test_stream_final_message_que_falla_no_rompe_el_consumo(self, caplog):
        class _StreamSinFinal:
            def __init__(self):
                self.text_stream = iter(("a",))

            def get_final_message(self):
                raise RuntimeError("stream cerrado")

        manager = _ManagerFalso(stream=_StreamSinFinal())
        cliente = MagicMock()
        cliente.messages.stream.return_value = manager
        gw = _gateway_aislado(cliente)

        with caplog.at_level(logging.INFO, logger="omni.llm_gateway"):
            with gw.stream(
                messages=[{"role": "user", "content": "x"}],
                system="sistema",
                tools=[{"name": "t"}],
            ) as s:
                list(s.text_stream)

        kwargs = cliente.messages.stream.call_args.kwargs
        assert kwargs["system"] == "sistema"
        assert kwargs["tools"] == [{"name": "t"}]
        consumo = [m for m in caplog.messages if "llm_consumo" in m]
        assert len(consumo) == 1
        assert "tokens_in=0" in consumo[0]


# ── Ola 6: Multiproveedor v2, Structured, SSRF, Circuit Isolation ─────────────


class TestMultiproveedorV2:
    @pytest.mark.parametrize(
        "proveedor,env_var",
        [
            (llm_gateway.PROVEEDOR_GEMINI, "GEMINI_API_KEY"),
            (llm_gateway.PROVEEDOR_OPENAI, "OPENAI_API_KEY"),
            (llm_gateway.PROVEEDOR_OPENROUTER, "OPENROUTER_API_KEY"),
            (llm_gateway.PROVEEDOR_GROQ, "GROQ_API_KEY"),
            (llm_gateway.PROVEEDOR_DEEPSEEK, "DEEPSEEK_API_KEY"),
            (llm_gateway.PROVEEDOR_ZAI, "ZAI_API_KEY"),
            (llm_gateway.PROVEEDOR_KIMI, "KIMI_API_KEY"),
            (llm_gateway.PROVEEDOR_NVIDIA, "NVIDIA_API_KEY"),
            (llm_gateway.PROVEEDOR_MISTRAL, "MISTRAL_API_KEY"),
            (llm_gateway.PROVEEDOR_XAI, "XAI_API_KEY"),
            (llm_gateway.PROVEEDOR_TOGETHER, "TOGETHER_API_KEY"),
        ],
    )
    def test_proveedores_openai_compat_disponibles_y_generate(self, monkeypatch, proveedor, env_var):
        from unittest.mock import patch

        monkeypatch.setenv("LLM_PROVIDER", proveedor)
        monkeypatch.setenv(env_var, "ci-only-dummy-key-001")

        fake_resp = MagicMock()
        fake_resp.raise_for_status.return_value = None
        fake_resp.json.return_value = {
            "choices": [
                {
                    "finish_reason": "tool_calls",
                    "message": {
                        "content": "Analizando...",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "type": "function",
                                "function": {"name": "buscar_cliente", "arguments": '{"termino": "Acme"}'},
                            }
                        ],
                    },
                }
            ],
            "usage": {"prompt_tokens": 18, "completion_tokens": 9},
        }
        fake_client = MagicMock()
        fake_client.post.return_value = fake_resp
        fake_cm = MagicMock()
        fake_cm.__enter__.return_value = fake_client
        fake_cm.__exit__.return_value = False

        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible() is True

        with patch("apps.core.llm_gateway.httpx.Client", return_value=fake_cm) as client_cls:
            res = gw.generate(
                messages=[
                    {"role": "user", "content": "hola"},
                    {
                        "role": "assistant",
                        "content": [SimpleNamespace(type="tool_use", id="c0", name="ping", input={})],
                    },
                    {
                        "role": "user",
                        "content": [{"type": "tool_result", "tool_use_id": "c0", "content": {"ok": True}}],
                    },
                ],
                system="sistema multi",
                tools=[
                    {
                        "name": "buscar_cliente",
                        "description": "Busca",
                        "input_schema": {"type": "object", "properties": {"termino": {"type": "string"}}},
                    }
                ],
            )

        assert client_cls.call_args.kwargs["follow_redirects"] is False
        assert res.provider == proveedor
        assert res.input_tokens == 18
        assert res.output_tokens == 9
        assert res.stop_reason == "tool_use"
        assert res.text == "Analizando..."
        assert any(getattr(b, "type", None) == "tool_use" and b.name == "buscar_cliente" for b in res.content)

    def test_openai_compat_stream_sse_normaliza_texto_y_tool_calls(self, monkeypatch):
        from unittest.mock import patch

        monkeypatch.setenv("LLM_PROVIDER", llm_gateway.PROVEEDOR_GEMINI)
        monkeypatch.setenv("GEMINI_API_KEY", "ci-only-dummy-key-002")

        sse_lines = [
            'data: {"choices":[{"delta":{"content":"Hola "},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"content":"mundo","tool_calls":[{"index":0,"id":"tc1","function":{"name":"omni_ping","arguments":"{\\"x\\":"}}]},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"1}"}}]},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":12,"completion_tokens":6}}',
            "data: [DONE]",
        ]
        fake_stream_resp = MagicMock()
        fake_stream_resp.raise_for_status.return_value = None
        fake_stream_resp.iter_lines.return_value = iter(sse_lines)

        stream_cm = MagicMock()
        stream_cm.__enter__.return_value = fake_stream_resp
        stream_cm.__exit__.return_value = False

        fake_client = MagicMock()
        fake_client.stream.return_value = stream_cm
        client_cm = MagicMock()
        client_cm.__enter__.return_value = fake_client
        client_cm.__exit__.return_value = False

        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        with patch("apps.core.llm_gateway.httpx.Client", return_value=client_cm):
            with gw.stream(messages=[{"role": "user", "content": "ping"}], system="sys") as s:
                chunks = list(s.text_stream)
                final = s.get_final_message()

        assert chunks == ["Hola ", "mundo"]
        assert final.stop_reason == "tool_use"
        assert final.usage.input_tokens == 12
        assert final.usage.output_tokens == 6
        assert final.content[1].type == "tool_use"
        assert final.content[1].name == "omni_ping"
        assert final.content[1].input == {"x": 1}

    def test_anthropic_prompt_caching_en_system_largo_o_flag(self):
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok("ok", 10, 5)
        gw = _gateway_aislado(cliente)
        gw.generate(prompt="hola", system="instruccion", cache_system=True)
        sys_arg = cliente.messages.create.call_args.kwargs["system"]
        assert isinstance(sys_arg, list)
        assert sys_arg[0]["cache_control"] == {"type": "ephemeral"}

    def test_generate_structured_con_reintento_guiado_pydantic_y_json_schema(self):
        from pydantic import BaseModel

        class _Out(BaseModel):
            categoria: str
            confianza: float

        cliente = MagicMock()
        cliente.messages.create.side_effect = [
            _respuesta_ok("no es json", 10, 4),
            _respuesta_ok('```json\n{"categoria": "transporte", "confianza": 0.92}\n```', 14, 8),
        ]
        gw = _gateway_aislado(cliente)
        res = gw.generate_structured(prompt="taxi", schema=_Out)

        assert isinstance(res.parsed, _Out)
        assert res.parsed.categoria == "transporte"
        assert res.input_tokens == 24
        assert res.output_tokens == 12
        assert cliente.messages.create.call_count == 2
        # Segundo intento recibió feedback del error de validación
        segundo_msgs = cliente.messages.create.call_args_list[1].kwargs["messages"]
        assert "falló la validación" in segundo_msgs[-1]["content"]

    def test_generate_structured_agota_reintentos_y_lanza_error_tipado(self):
        schema = {
            "type": "object",
            "required": ["monto"],
            "properties": {"monto": {"type": "number", "minimum": 1}},
            "additionalProperties": False,
        }
        cliente = MagicMock()
        cliente.messages.create.return_value = _respuesta_ok('{"monto": 0, "extra": true}', 5, 5)
        gw = _gateway_aislado(cliente)
        with pytest.raises(llm_gateway.LLMStructuredValidationError):
            gw.generate_structured(prompt="x", schema=schema, max_validation_retries=1)

    def test_circuito_aislado_por_proveedor_y_empresa(self, monkeypatch):
        monkeypatch.setenv("LLM_CB_UMBRAL", "1")
        monkeypatch.setenv("LLM_MODEL", "m1")
        monkeypatch.setenv("LLM_MODEL_FALLBACK", "m1")
        breaker = llm_gateway._CircuitBreaker()
        cliente = MagicMock()
        cliente.messages.create.side_effect = _exc_conexion()
        gw = LLMGateway(client=cliente, breaker=breaker)
        emp1 = SimpleNamespace(pk="emp-1")
        emp2 = SimpleNamespace(pk="emp-2")

        with pytest.raises(LLMUnavailable):
            gw.generate(prompt="x", empresa=emp1)

        # Circuito abierto para emp-1, pero emp-2 sigue permitido
        assert breaker.permite("anthropic:emp-1") is False
        assert breaker.permite("anthropic:emp-2") is True

        cliente.messages.create.side_effect = None
        cliente.messages.create.return_value = _respuesta_ok("ok emp2")
        res2 = gw.generate(prompt="x", empresa=emp2)
        assert res2.text == "ok emp2"

    def test_ssrf_ollama_bloqueado_en_prod_y_sin_flag(self, settings, monkeypatch):
        from apps.core.net_security import SSRFValidationError

        settings.DEBUG = True
        settings.ALLOW_LOCAL_OLLAMA_IN_DEV = False
        with pytest.raises(SSRFValidationError):
            llm_gateway.validar_base_url_proveedor("http://localhost:11434/v1", proveedor=llm_gateway.PROVEEDOR_OLLAMA)

        settings.ALLOW_LOCAL_OLLAMA_IN_DEV = True
        monkeypatch.setenv("DJANGO_ENV", "dev")
        assert (
            llm_gateway.validar_base_url_proveedor("http://localhost:11434/v1", proveedor=llm_gateway.PROVEEDOR_OLLAMA)
            == "http://localhost:11434/v1"
        )

        # Bloqueado siempre en staging/prod incluso si el flag está activo
        monkeypatch.setenv("DJANGO_ENV", "prod")
        with pytest.raises(SSRFValidationError):
            llm_gateway.validar_base_url_proveedor("http://localhost:11434/v1", proveedor=llm_gateway.PROVEEDOR_OLLAMA)

    def test_test_conexion_proveedor_sanitiza_errores(self):
        from unittest.mock import patch

        req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
        resp_401 = httpx.Response(401, request=req)
        err_401 = httpx.HTTPStatusError("Authorization=ci-only-dummy-key-abc", request=req, response=resp_401)
        with patch("apps.core.llm_gateway.LLMGateway.generate", side_effect=LLMUnavailable("err", causa=err_401)):
            out = llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="ci-only-dummy-key-abc")
        assert out["ok"] is False
        assert "ci-only-dummy-key-abc" not in out["mensaje"]
        assert "401" in out["mensaje"]

        out_ssrf = llm_gateway.test_conexion_proveedor(
            llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE,
            api_key="ci-only-dummy-key-fict",
            base_url="http://169.254.169.254/latest",
        )
        assert out_ssrf["ok"] is False
        assert "seguridad" in out_ssrf["mensaje"].lower()

    def test_normalizadores_openai_y_adapter_reintentos(self, monkeypatch):
        from unittest.mock import patch

        msgs = llm_gateway._normalizar_mensajes_openai(
            [
                {"role": "user", "content": 123},
                {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": "Hola "},
                        {"type": "tool_use", "id": "t1", "name": "ping", "input": {"k": 1}},
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": "t1", "content": "ok"},
                        {"type": "text", "text": "siguiente"},
                    ],
                },
            ],
            system=[{"type": "text", "text": "Sys A"}, SimpleNamespace(text="Sys B")],
        )
        assert msgs[0]["role"] == "system" and "Sys A" in msgs[0]["content"]
        assert msgs[1]["content"] == "123"
        assert msgs[2]["tool_calls"][0]["function"]["name"] == "ping"
        assert msgs[3] == {"role": "tool", "tool_call_id": "t1", "content": "ok"}
        assert msgs[4] == {"role": "user", "content": "siguiente"}

        tools = llm_gateway._normalizar_tools_openai(
            [
                "invalido",  # type: ignore[list-item]
                {"type": "function", "function": {"name": "ya_norm"}},
                {"name": "t2", "description": "d", "input_schema": {"type": "object"}},
            ]
        )
        assert len(tools or []) == 2
        assert llm_gateway._normalizar_tools_openai(None) is None
        assert llm_gateway._parsear_json_args_seguro("no-json") == {}
        assert llm_gateway._mapear_stop_reason_openai("length", False) == "max_tokens"
        assert llm_gateway._mapear_stop_reason_openai("stop", False) == "end_turn"

        # Adapter retry on 429 then success
        req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
        r429 = httpx.Response(429, request=req)
        r200 = MagicMock()
        r200.raise_for_status.return_value = None
        r200.json.return_value = {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {}}
        fake_client = MagicMock()
        fake_client.post.side_effect = [
            httpx.HTTPStatusError("rate limit", request=req, response=r429),
            r200,
        ]
        cm = MagicMock()
        cm.__enter__.return_value = fake_client
        cm.__exit__.return_value = False

        adapter = llm_gateway._OpenAICompatAdapter(
            proveedor=llm_gateway.PROVEEDOR_OPENAI,
            api_key="ci-only-dummy-key-fict",
            base_url="https://api.openai.com/v1",
            timeout=5.0,
            max_retries=1,
            extra_headers={"X-Custom": "1"},
        )
        with (
            patch("apps.core.llm_gateway.httpx.Client", return_value=cm),
            patch("apps.core.llm_gateway.time.sleep", return_value=None),
        ):
            out = adapter.messages.create(model="gpt-4o-mini", messages=[{"role": "user", "content": "hi"}])
        assert out.content[0].text == "ok"

        # test_conexion_proveedor OK + error genérico
        with patch(
            "apps.core.llm_gateway.LLMGateway.generate",
            return_value=llm_gateway.LLMResult(text="OK", model="m1", provider="openai", latencia_ms=5),
        ):
            ok_res = llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="ci-only-dummy-key-prb")
        assert ok_res["ok"] is True

        with patch("apps.core.llm_gateway.LLMGateway.generate", side_effect=RuntimeError("boom")):
            err_res = llm_gateway.test_conexion_proveedor(
                llm_gateway.PROVEEDOR_OPENAI, api_key="ci-only-dummy-key-prb"
            )
        assert err_res["ok"] is False

    def test_nul_safe_serializer_mixin_rechaza_nul_recursivo(self):
        from rest_framework import serializers as drf_ser
        from apps.core.serializer_mixins import NulSafeSerializerMixin

        class _DemoSer(NulSafeSerializerMixin, drf_ser.Serializer):
            nombre = drf_ser.CharField()
            meta = drf_ser.JSONField(required=False)

        s = _DemoSer(data={"nombre": "ok", "meta": {"tags": ["a", "b\x00c"]}})
        assert s.is_valid() is False
        s_ok = _DemoSer(data={"nombre": "ok", "meta": {"tags": ["a", "b"]}})
        assert s_ok.is_valid() is True

    def test_validar_json_schema_completo(self):
        schema = {
            "type": "object",
            "required": ["items", "etiqueta", "conteo", "ratio", "activo", "vacio", "nivel"],
            "properties": {
                "items": {"type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 10}},
                "etiqueta": {"type": "string", "minLength": 2, "maxLength": 5},
                "conteo": {"type": "integer", "minimum": 1, "maximum": 10},
                "ratio": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                "activo": {"type": "boolean"},
                "vacio": {"type": "null"},
                "nivel": {"type": "string", "enum": ["A", "B"]},
            },
            "additionalProperties": False,
        }
        valido = {
            "items": ["uno"],
            "etiqueta": "ab",
            "conteo": 3,
            "ratio": 0.5,
            "activo": True,
            "vacio": None,
            "nivel": "A",
        }
        llm_gateway._validar_json_schema(valido, schema)

        malos = [
            "no-dict",
            {"items": ["uno"]},
            {**valido, "extra": 1},
            {**valido, "items": "no-list"},
            {**valido, "etiqueta": 99},
            {**valido, "etiqueta": "x"},
            {**valido, "etiqueta": "demasiado_largo"},
            {**valido, "conteo": True},
            {**valido, "conteo": 0},
            {**valido, "conteo": 99},
            {**valido, "ratio": "x"},
            {**valido, "activo": "si"},
            {**valido, "vacio": 0},
            {**valido, "nivel": "Z"},
        ]
        for malo in malos:
            with pytest.raises(ValueError):
                llm_gateway._validar_json_schema(malo, schema)

        with pytest.raises(ValueError):
            llm_gateway._extraer_json_de_texto("   ")

    def test_test_conexion_errores_y_stream_y_adapter_edge_cases(self):
        from unittest.mock import patch

        # test_conexion_proveedor: proveedor no soportado, falta api_key, 500, timeout, request error, generic
        assert llm_gateway.test_conexion_proveedor("desconocido")["ok"] is False
        assert llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="")["ok"] is False

        req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
        r500 = httpx.Response(500, request=req)
        with patch(
            "apps.core.llm_gateway.LLMGateway.generate",
            side_effect=LLMUnavailable("err", causa=httpx.HTTPStatusError("500", request=req, response=r500)),
        ):
            out_500 = llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="k")
        assert "500" in out_500["mensaje"]

        with patch(
            "apps.core.llm_gateway.LLMGateway.generate",
            side_effect=LLMUnavailable("err", causa=httpx.TimeoutException("timeout", request=req)),
        ):
            assert (
                "espera" in llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="k")["mensaje"]
            )

        with patch(
            "apps.core.llm_gateway.LLMGateway.generate",
            side_effect=LLMUnavailable("err", causa=httpx.ConnectError("conn", request=req)),
        ):
            assert (
                "conectar" in llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="k")["mensaje"]
            )

        with patch(
            "apps.core.llm_gateway.LLMGateway.generate",
            side_effect=LLMUnavailable("err", causa=ValueError("otro")),
        ):
            assert llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_OPENAI, api_key="k")["ok"] is False

        # _OpenAICompatStream: get_final_message sin iterar text_stream + lineas invalidas
        fake_resp = MagicMock()
        fake_resp.iter_lines.return_value = iter(
            [
                "",
                "event: ping",
                "data: {malformed",
                'data: {"choices": []}',
                'data: {"choices":[{"delta":{"content":"Hi"}}]}',
                "data: [DONE]",
            ]
        )
        st = llm_gateway._OpenAICompatStream(fake_resp)
        final = st.get_final_message()
        assert final.content[0].text == "Hi"
        assert list(st.text_stream) == []

        # _OpenAICompatAdapter: 400 no reintenta, 500 agota reintentos, _es_error_disponibilidad
        r400 = httpx.Response(400, request=req)
        fake_cli = MagicMock()
        fake_cli.post.side_effect = httpx.HTTPStatusError("bad", request=req, response=r400)
        cm = MagicMock()
        cm.__enter__.return_value = fake_cli
        cm.__exit__.return_value = False
        adapter = llm_gateway._OpenAICompatAdapter(
            proveedor=llm_gateway.PROVEEDOR_OPENAI,
            api_key="ci-only-dummy-key-fict",
            base_url="https://api.openai.com/v1",
            max_retries=1,
        )
        with patch("apps.core.llm_gateway.httpx.Client", return_value=cm):
            with pytest.raises(httpx.HTTPStatusError):
                adapter.messages.create(model="gpt-4o-mini", messages=[{"role": "user", "content": "hi"}])

        gw = LLMGateway(breaker=llm_gateway._CircuitBreaker())
        assert (
            gw._es_error_disponibilidad(
                httpx.HTTPStatusError("429", request=req, response=httpx.Response(429, request=req))
            )
            is True
        )
        assert gw._es_error_disponibilidad(httpx.HTTPStatusError("400", request=req, response=r400)) is False
        assert gw._es_error_disponibilidad(httpx.ConnectError("x", request=req)) is True

        gw_bad = LLMGateway(
            proveedor="no_existe", breaker=llm_gateway._CircuitBreaker(), allow_tenant_resolution=False
        )
        with pytest.raises(LLMUnavailable):
            gw_bad.generate(prompt="x")

        fake_cli_500 = MagicMock()
        fake_cli_500.post.side_effect = httpx.HTTPStatusError("500", request=req, response=r500)
        cm500 = MagicMock()
        cm500.__enter__.return_value = fake_cli_500
        cm500.__exit__.return_value = False
        with (
            patch("apps.core.llm_gateway.httpx.Client", return_value=cm500),
            patch("apps.core.llm_gateway.time.sleep", return_value=None),
        ):
            with pytest.raises(httpx.HTTPStatusError):
                adapter.messages.create(model="gpt-4o-mini", messages=[{"role": "user", "content": "hi"}])

    def test_disponible_rutas_presupuesto_y_stream_error_cleanup(self, monkeypatch):
        from decimal import Decimal
        from unittest.mock import patch

        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("LLM_PROVIDER", raising=False)

        emp = SimpleNamespace(pk="emp-rutas")
        cfgs = [
            SimpleNamespace(
                proveedor="no_soportado",
                usos_permitidos=[],
                credenciales={},
                modo_facturacion="BYO_KEY",
                presupuesto_mensual_usd=None,
                base_url="",
                modelo_defecto="",
                modelo_fallback="",
            ),
            SimpleNamespace(
                proveedor="openai",
                usos_permitidos=["chat"],
                credenciales={"api_key": "k1"},
                modo_facturacion="BYO_KEY",
                presupuesto_mensual_usd=Decimal("10.00"),
                base_url="",
                modelo_defecto="",
                modelo_fallback="",
            ),
            SimpleNamespace(
                proveedor="gemini",
                usos_permitidos=["agente"],
                credenciales={},
                modo_facturacion="BYO_KEY",
                presupuesto_mensual_usd=Decimal("5.00"),
                base_url="",
                modelo_defecto="",
                modelo_fallback="",
            ),
            SimpleNamespace(
                proveedor="groq",
                usos_permitidos=["agente"],
                credenciales={"api_key": "k-groq"},
                modo_facturacion="BYO_KEY",
                presupuesto_mensual_usd=Decimal("1.00"),
                base_url="",
                modelo_defecto="",
                modelo_fallback="",
            ),
        ]
        breaker = llm_gateway._CircuitBreaker()
        gw = LLMGateway(breaker=breaker, empresa=emp)

        with patch("apps.core.llm_gateway._cargar_proveedores_empresa", return_value=cfgs):
            assert gw.disponible(uso="agente") is True
            # Presupuesto agotado para groq sin pool global => LLMBudgetExceeded
            with patch("apps.core.llm_gateway._gasto_mensual_empresa_usd", return_value=Decimal("2.00")):
                with pytest.raises(llm_gateway.LLMBudgetExceeded):
                    gw.generate(prompt="hola", uso="agente")

        # _OpenAICompatStreamManager cleanup ante error HTTP en stream
        req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
        r500 = httpx.Response(500, request=req)
        fake_stream_cm = MagicMock()
        fake_stream_resp = MagicMock()
        fake_stream_resp.raise_for_status.side_effect = httpx.HTTPStatusError("500", request=req, response=r500)
        fake_stream_cm.__enter__.return_value = fake_stream_resp
        fake_stream_cm.__exit__.return_value = False
        fake_cli = MagicMock()
        fake_cli.stream.return_value = fake_stream_cm
        cli_cm = MagicMock()
        cli_cm.__enter__.return_value = fake_cli
        cli_cm.__exit__.return_value = False

        adapter = llm_gateway._OpenAICompatAdapter(
            proveedor=llm_gateway.PROVEEDOR_OPENAI,
            api_key="k",
            base_url="https://api.openai.com/v1",
        )
        with patch("apps.core.llm_gateway.httpx.Client", return_value=cli_cm):
            with pytest.raises(httpx.HTTPStatusError):
                with adapter.messages.stream(model="gpt-4o-mini", messages=[{"role": "user", "content": "hi"}]):
                    pass

        # Cubrir helpers de presupuesto, rutas OMNI_METERED, circuito abierto, _crear_cliente_para y _anotar_fallo
        assert llm_gateway._gasto_mensual_empresa_usd(None, "openai") == Decimal("0.000000")
        assert llm_gateway._cargar_proveedores_empresa(None) == []
        with patch("apps.agentes.models.ConsumoLLM.objects.filter", side_effect=RuntimeError("db")):
            with pytest.raises(LLMUnavailable):
                llm_gateway._gasto_mensual_empresa_usd("e1", "openai")
            assert llm_gateway._gasto_mensual_empresa_usd("e1", "openai", fail_closed=False) == Decimal("0.000000")
        with patch("apps.agentes.models.ProveedorLLMEmpresa.objects.filter", side_effect=RuntimeError("db")):
            assert llm_gateway._cargar_proveedores_empresa("e1") == []

        assert gw._credenciales_env_para("inexistente") == (False, "", "")
        gw_compat = LLMGateway(
            proveedor=llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE, api_key="k", base_url="", allow_tenant_resolution=False
        )
        assert gw_compat._credenciales_env_para(llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE)[0] is False
        with pytest.raises(LLMUnavailable):
            gw._crear_cliente_para("inexistente")
        with pytest.raises(LLMUnavailable):
            gw._crear_cliente_para(llm_gateway.PROVEEDOR_OPENAI, api_key="")
        with pytest.raises(LLMUnavailable):
            gw._crear_cliente_para(llm_gateway.PROVEEDOR_OPENAI_COMPATIBLE, api_key="k", base_url="")

        # Circuito abierto en pool global y _modelos_o_abierto
        monkeypatch.setenv("OPENAI_API_KEY", "ci-only-dummy-key-fict")
        breaker2 = llm_gateway._CircuitBreaker()
        breaker2.registrar_fallo(llm_gateway._clave_circuito(llm_gateway.PROVEEDOR_OPENAI, None))
        gw_open = LLMGateway(proveedor=llm_gateway.PROVEEDOR_OPENAI, breaker=breaker2, allow_tenant_resolution=False)
        with patch.object(breaker2, "permite", return_value=False):
            with pytest.raises(LLMUnavailable):
                gw_open._modelos_o_abierto(None, "agente")
            with pytest.raises(LLMUnavailable):
                gw_open._resolver_rutas(None, "agente", None)

        # OMNI_METERED en tenant config + stream con system como list
        omni_cfg = SimpleNamespace(
            proveedor="openai",
            usos_permitidos=["chat"],
            credenciales={},
            modo_facturacion="OMNI_METERED",
            presupuesto_mensual_usd=None,
            base_url="",
            modelo_defecto="",
            modelo_fallback="",
        )
        gw_omni = LLMGateway(breaker=llm_gateway._CircuitBreaker(), empresa=emp)
        with patch("apps.core.llm_gateway._cargar_proveedores_empresa", return_value=[omni_cfg]):
            rutas = gw_omni._resolver_rutas(None, "chat", emp)
            assert any(r.proveedor == "openai" and r.api_key == "ci-only-dummy-key-fict" for r in rutas)

        assert isinstance(
            gw._preparar_system(llm_gateway.PROVEEDOR_ANTHROPIC, [{"type": "text", "text": "s"}], cache_system=True),
            list,
        )
        assert gw._es_error_disponibilidad(ValueError("x")) is True

        # _extraer_json_de_texto fallback por llaves {..} y fallo
        assert llm_gateway._extraer_json_de_texto('Resultado: {"ok": true} fin') == {"ok": True}
        with pytest.raises(ValueError):
            llm_gateway._extraer_json_de_texto("sin llaves ni json")

        # _crear_cliente_para Anthropic + _get_client + _anotar_fallo no disponibilidad
        class _FakeAPIStatusError(Exception):
            def __init__(self, code):
                self.status_code = code

        fake_sdk = SimpleNamespace(
            Anthropic=MagicMock(return_value="cli_ant"),
            APIStatusError=_FakeAPIStatusError,
            APIConnectionError=type("FakeAPIConn", (Exception,), {}),
            APIError=type("FakeAPIErr", (Exception,), {}),
        )
        with patch("apps.core.llm_gateway._sdk", return_value=fake_sdk):
            monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
            gw_ant = LLMGateway(proveedor=llm_gateway.PROVEEDOR_ANTHROPIC, allow_tenant_resolution=False)
            assert gw_ant._crear_cliente_para(llm_gateway.PROVEEDOR_ANTHROPIC, api_key="custom-key") == "cli_ant"
            assert gw_ant._get_client() == "cli_ant"
            monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
            with pytest.raises(LLMUnavailable):
                gw_ant._crear_cliente_para(llm_gateway.PROVEEDOR_ANTHROPIC, api_key="")

            with patch(
                "apps.core.llm_gateway.LLMGateway.generate",
                side_effect=LLMUnavailable("e", causa=_FakeAPIStatusError(401)),
            ):
                assert (
                    "401"
                    in llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_ANTHROPIC, api_key="k")["mensaje"]
                )
            with patch(
                "apps.core.llm_gateway.LLMGateway.generate",
                side_effect=LLMUnavailable("e", causa=_FakeAPIStatusError(500)),
            ):
                assert (
                    "500"
                    in llm_gateway.test_conexion_proveedor(llm_gateway.PROVEEDOR_ANTHROPIC, api_key="k")["mensaje"]
                )

        sentinel_cli = MagicMock()
        gw_inj = LLMGateway(client=sentinel_cli)
        assert gw_inj._crear_cliente_para("openai") is sentinel_cli

        br_na = llm_gateway._CircuitBreaker()
        gw_na = LLMGateway(breaker=br_na)
        r400 = httpx.Response(400, request=req)
        gw_na._anotar_fallo("openai", "m", httpx.HTTPStatusError("400", request=req, response=r400))
        assert br_na.permite("openai") is True

        with patch("apps.core.llm_gateway.LLMGateway._crear_cliente_para", side_effect=RuntimeError("cli fail")):
            with pytest.raises(LLMUnavailable):
                with gw_omni.stream(messages=[{"role": "user", "content": "x"}]):
                    pass


# ── Superficie: el gateway es el ÚNICO punto de entrada (DoD P2-1) ───────────

_RAIZ_APPS = Path(llm_gateway.__file__).resolve().parents[1]  # …/backend/apps
_RUTA_GATEWAY = Path(llm_gateway.__file__).resolve()


class TestSuperficie:
    def _archivos_apps(self):
        for ruta in sorted(_RAIZ_APPS.rglob("*.py")):
            if ruta != _RUTA_GATEWAY:
                yield ruta

    def test_sdk_no_instanciado_fuera_del_gateway(self):
        patron = re.compile(r"Anthropic\s*\(")
        infractores = [
            str(ruta.relative_to(_RAIZ_APPS))
            for ruta in self._archivos_apps()
            if patron.search(ruta.read_text(encoding="utf-8"))
        ]
        assert infractores == [], (
            "El SDK de anthropic solo se instancia en apps/core/llm_gateway.py; " f"infractores: {infractores}"
        )

    def test_modelos_no_hardcodeados_fuera_del_gateway(self):
        patron = re.compile(r"""["']claude-""")
        infractores = [
            str(ruta.relative_to(_RAIZ_APPS))
            for ruta in self._archivos_apps()
            if patron.search(ruta.read_text(encoding="utf-8"))
        ]
        assert infractores == [], (
            "Los IDs de modelo viven solo en apps/core/llm_gateway.py (por env); " f"infractores: {infractores}"
        )
