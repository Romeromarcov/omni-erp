"""Pruebas unitarias exhaustivas para el evaluador AST seguro de nómina y ramas auxiliares."""

from __future__ import annotations

import ast
from decimal import Decimal
from types import SimpleNamespace

import pytest

from apps.nomina import formula_ast
from apps.nomina.exportadores_ve import _limpiar_cuenta
from apps.nomina.serializers import ConceptoNominaSerializer, _contexto_empresa_nomina
from apps.nomina.services_dual import NominaDualError


def test_to_decimal_y_profundidad_ast():
    assert formula_ast._to_decimal(True) == Decimal("1")
    assert formula_ast._to_decimal(False) == Decimal("0")
    assert formula_ast._to_decimal(Decimal("12.50")) == Decimal("12.50")

    for bad in (Decimal("Infinity"), float("inf"), "Infinity", "NaN", object()):
        with pytest.raises(formula_ast.FormulaInvalidaError):
            formula_ast._to_decimal(bad)

    profunda = "1" + (" + 1" * (formula_ast.MAX_AST_DEPTH + 3))
    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast.validar_formula_nomina(profunda)


@pytest.mark.parametrize(
    "expr",
    [
        "",
        "   ",
        "1 + " + " + ".join(["1"] * 300),
        "1 + * 2",
        '"texto"',
        "_oculto + 1",
        "VAR_DESCONOCIDA + 1",
        "[1, 2]",
        "len(1)",
        "1 | 2",
        "~1",
        "1 in (1, 2)",
        "min(1, a=2)",
        "abs(1, 2)",
        "round(1, 2, 3)",
        "min()",
        "abs(1) if not (1 and 2) else round(1, 7)",
    ],
)
def test_validar_formula_nomina_rechaza_entradas_invalidas(expr: str):
    if "not (1 and 2)" in expr:
        with pytest.raises(formula_ast.FormulaInvalidaError):
            formula_ast.evaluar_formula_nomina(expr, {})
    else:
        with pytest.raises(formula_ast.FormulaInvalidaError):
            formula_ast.validar_formula_nomina(expr)


def test_validar_y_evaluar_nodos_ast_completos():
    assert formula_ast.evaluar_formula_nomina("10 if True and not False else 5", {}) == Decimal("10.00")
    assert formula_ast.evaluar_formula_nomina("10 if (True and False) or (False and True) else 5", {}) == Decimal(
        "5.00"
    )
    assert formula_ast.evaluar_formula_nomina("10 if False or True else 0", {}) == Decimal("10.00")
    assert formula_ast.evaluar_formula_nomina("abs(-15) if 10 < 5 else round(3.456, 2)", {}) == Decimal("3.46")
    assert formula_ast.evaluar_formula_nomina("abs(-15)", {}) == Decimal("15.00")
    assert formula_ast.evaluar_formula_nomina("min(10, 20) + max(5, 12) + 10 ** 2", {}) == Decimal("122.00")
    assert formula_ast.evaluar_formula_nomina(
        "dias_trabajados * 10 + 1", {"dias_trabajados": Decimal("15")}
    ) == Decimal("151.00")
    assert formula_ast.evaluar_formula_nomina("100 if 1 < 2 < 3 else 0", {}) == Decimal("100.00")

    for overflow_expr in ("10**20 * 10**10", "round(10**20 * 10**10, 2)", "10**20 * 10**20"):
        with pytest.raises(formula_ast.FormulaInvalidaError):
            formula_ast.evaluar_formula_nomina(overflow_expr, {})

    bad_store = ast.Name(id="SALARIO_BASE", ctx=ast.Store())
    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._validar_nodo(bad_store, formula_ast.VARIABLES_FORMULA_NOMINA)

    for bool_id, esperado in (("True", True), ("False", False)):
        bool_name = ast.Name(id=bool_id, ctx=ast.Load())
        formula_ast._validar_nodo(bool_name, formula_ast.VARIABLES_FORMULA_NOMINA)
        assert formula_ast._eval_node(bool_name, {}) is esperado

    fake_bool = ast.BoolOp(op=ast.AST(), values=[ast.Constant(True)])  # type: ignore[arg-type]
    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._validar_nodo(fake_bool, formula_ast.VARIABLES_FORMULA_NOMINA)

    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._eval_node(ast.Name(id="X_AUSENTE", ctx=ast.Load()), {})

    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._eval_node(ast.BinOp(left=ast.Constant(10), op=ast.Pow(), right=ast.Constant(25)), {})
    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._eval_node(ast.BinOp(left=ast.Constant(10), op=ast.Mod(), right=ast.Constant(0)), {})
    with pytest.raises(formula_ast.FormulaInvalidaError):
        formula_ast._eval_node(ast.Tuple(elts=[], ctx=ast.Load()), {})


def test_exportador_cuenta_sin_empleado_y_serializer_ramas():
    with pytest.raises(NominaDualError):
        _limpiar_cuenta("00000000000000000000")

    ser = ConceptoNominaSerializer()
    assert ser.validate_formula_calculo("   ") == "   "
    assert ser.validate_formula_calculo(None) is None

    fake_anon = SimpleNamespace(
        instance=None,
        context={"request": SimpleNamespace(user=SimpleNamespace(is_authenticated=False))},
    )
    emp_id, visibles = _contexto_empresa_nomina(fake_anon, {}, empresa_field="id_empresa")
    assert emp_id is None
    assert not visibles
