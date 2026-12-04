"""Evaluador seguro basado en AST y aritmética Decimal para ``ConceptoNomina.formula_calculo``.

PROHIBIDO usar ``eval()`` o ``exec()``. Solo se permite un subconjunto estricto
de expresiones aritméticas/relacionales/condicionales sobre variables numéricas
declaradas y funciones whitelist (``min``, ``max``, ``round``, ``abs``).
"""

from __future__ import annotations

import ast
import operator
from decimal import Decimal, DivisionByZero, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping

MAX_FORMULA_LEN = 500
MAX_AST_DEPTH = 20
MAX_EXPONENTE = Decimal("20")

VARIABLES_FORMULA_NOMINA: frozenset[str] = frozenset(
    {
        "salario_base",
        "salario_normal",
        "salario_integral",
        "salario_diario",
        "valor_hora",
        "dias_trabajados",
        "horas_trabajadas",
        "horas_extra_diurnas",
        "horas_extra_nocturnas",
        "horas_nocturnas",
        "horas_feriado",
        "minutos_tardanza",
        "ausencias",
        "antiguedad_anios",
        "cestaticket",
        "total_devengado",
        "tasa_bcv",
    }
)


class FormulaInvalidaError(ValueError):
    """Error controlado cuando la fórmula de un concepto es sintáctica o semánticamente inválida."""


_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: lambda x: +x,
    ast.USub: lambda x: -x,
    ast.Not: lambda x: not bool(x),
}

_CMP_OPS: dict[type[ast.cmpop], Any] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}

_ALLOWED_FUNCS: frozenset[str] = frozenset({"min", "max", "round", "abs"})


def _to_decimal(val: Any) -> Decimal:
    if isinstance(val, bool):
        return Decimal("1") if val else Decimal("0")
    if isinstance(val, Decimal):
        if not val.is_finite():
            raise FormulaInvalidaError("Valor numérico no finito en fórmula.")
        return val
    try:
        dec = Decimal(str(val))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise FormulaInvalidaError(f"Valor numérico inválido en fórmula: {val!r}") from exc
    if not dec.is_finite():
        raise FormulaInvalidaError("Valor numérico no finito en fórmula.")
    return dec


def _profundidad_ast(node: ast.AST, nivel: int = 1) -> int:
    if nivel > MAX_AST_DEPTH:
        raise FormulaInvalidaError(f"La fórmula excede la profundidad máxima permitida ({MAX_AST_DEPTH}).")
    hijos = list(ast.iter_child_nodes(node))
    if not hijos:
        return nivel
    return max(_profundidad_ast(h, nivel + 1) for h in hijos)


def _validar_nodo(node: ast.AST, variables_permitidas: frozenset[str]) -> None:
    if isinstance(node, ast.Expression):
        _validar_nodo(node.body, variables_permitidas)
        return

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            return
        if isinstance(node.value, (int, float, Decimal)):
            _to_decimal(node.value)
            return
        raise FormulaInvalidaError(f"Constante no permitida en fórmula: {node.value!r}")

    if isinstance(node, ast.Name):
        if not isinstance(node.ctx, ast.Load):
            raise FormulaInvalidaError("Solo se permite lectura de variables en fórmulas.")
        if node.id.startswith("_"):
            raise FormulaInvalidaError(f"Identificador no permitido en fórmula: {node.id!r}")
        if node.id in {"True", "False"}:
            return
        if node.id not in variables_permitidas:
            raise FormulaInvalidaError(f"Variable desconocida en fórmula: {node.id!r}")
        return

    if isinstance(node, ast.BinOp):
        if type(node.op) not in _BIN_OPS:
            raise FormulaInvalidaError(f"Operador binario no permitido: {type(node.op).__name__}")
        _validar_nodo(node.left, variables_permitidas)
        _validar_nodo(node.right, variables_permitidas)
        return

    if isinstance(node, ast.UnaryOp):
        if type(node.op) not in _UNARY_OPS:
            raise FormulaInvalidaError(f"Operador unario no permitido: {type(node.op).__name__}")
        _validar_nodo(node.operand, variables_permitidas)
        return

    if isinstance(node, ast.BoolOp):
        if not isinstance(node.op, (ast.And, ast.Or)):
            raise FormulaInvalidaError(f"Operador booleano no permitido: {type(node.op).__name__}")
        for val in node.values:
            _validar_nodo(val, variables_permitidas)
        return

    if isinstance(node, ast.Compare):
        _validar_nodo(node.left, variables_permitidas)
        for op in node.ops:
            if type(op) not in _CMP_OPS:
                raise FormulaInvalidaError(f"Operador relacional no permitido: {type(op).__name__}")
        for comp in node.comparators:
            _validar_nodo(comp, variables_permitidas)
        return

    if isinstance(node, ast.IfExp):
        _validar_nodo(node.test, variables_permitidas)
        _validar_nodo(node.body, variables_permitidas)
        _validar_nodo(node.orelse, variables_permitidas)
        return

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
            raise FormulaInvalidaError("Solo se permiten llamadas a min, max, round y abs.")
        if node.keywords:
            raise FormulaInvalidaError("No se permiten argumentos nombrados en llamadas de fórmula.")
        if node.func.id == "abs" and len(node.args) != 1:
            raise FormulaInvalidaError("abs() requiere exactamente 1 argumento.")
        if node.func.id == "round" and len(node.args) not in (1, 2):
            raise FormulaInvalidaError("round() requiere 1 o 2 argumentos.")
        if node.func.id in {"min", "max"} and len(node.args) < 1:
            raise FormulaInvalidaError(f"{node.func.id}() requiere al menos 1 argumento.")
        for arg in node.args:
            _validar_nodo(arg, variables_permitidas)
        return

    raise FormulaInvalidaError(f"Construcción AST no permitida en fórmula: {type(node).__name__}")


def validar_formula_nomina(
    formula: str,
    *,
    variables_permitidas: frozenset[str] | None = None,
) -> ast.Expression:
    """Parsea y valida estáticamente una fórmula de nómina contra la whitelist AST."""
    texto = str(formula or "").strip()
    if not texto:
        raise FormulaInvalidaError("La fórmula no puede estar vacía.")
    if len(texto) > MAX_FORMULA_LEN:
        raise FormulaInvalidaError(f"La fórmula excede el máximo de {MAX_FORMULA_LEN} caracteres.")
    try:
        tree = ast.parse(texto, mode="eval")
    except SyntaxError as exc:
        raise FormulaInvalidaError(f"Sintaxis inválida en fórmula: {exc.msg}") from exc
    _profundidad_ast(tree)
    permitidas = variables_permitidas if variables_permitidas is not None else VARIABLES_FORMULA_NOMINA
    _validar_nodo(tree, permitidas)
    return tree


def _eval_node(node: ast.AST, env: Mapping[str, Decimal]) -> Decimal | bool:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, env)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            return node.value
        return _to_decimal(node.value)

    if isinstance(node, ast.Name):
        if node.id == "True":
            return True
        if node.id == "False":
            return False
        if node.id not in env:
            raise FormulaInvalidaError(f"Variable sin valor al evaluar fórmula: {node.id!r}")
        return _to_decimal(env[node.id])

    if isinstance(node, ast.UnaryOp):
        val = _eval_node(node.operand, env)
        if isinstance(node.op, ast.Not):
            return not bool(val)
        return _UNARY_OPS[type(node.op)](_to_decimal(val))

    if isinstance(node, ast.BinOp):
        left = _to_decimal(_eval_node(node.left, env))
        right = _to_decimal(_eval_node(node.right, env))
        op_cls = type(node.op)
        if op_cls in (ast.Div, ast.FloorDiv, ast.Mod) and right == Decimal("0"):
            raise FormulaInvalidaError("División entre cero al evaluar la fórmula.")
        if op_cls is ast.Pow:
            if abs(right) > MAX_EXPONENTE or right != right.to_integral_value():
                raise FormulaInvalidaError("Exponente no permitido en fórmula (debe ser entero en [-20, 20]).")
        try:
            res = _BIN_OPS[op_cls](left, right)
        except (ZeroDivisionError, DivisionByZero) as exc:
            raise FormulaInvalidaError("División entre cero al evaluar la fórmula.") from exc
        except (InvalidOperation, ArithmeticError, OverflowError) as exc:
            raise FormulaInvalidaError("Error aritmético al evaluar la fórmula.") from exc
        return _to_decimal(res)

    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            for v in node.values:
                if not bool(_eval_node(v, env)):
                    return False
            return True
        for v in node.values:
            if bool(_eval_node(v, env)):
                return True
        return False

    if isinstance(node, ast.Compare):
        left = _to_decimal(_eval_node(node.left, env))
        for op, comp_node in zip(node.ops, node.comparators, strict=True):
            right = _to_decimal(_eval_node(comp_node, env))
            if not _CMP_OPS[type(op)](left, right):
                return False
            left = right
        return True

    if isinstance(node, ast.IfExp):
        cond = bool(_eval_node(node.test, env))
        return _eval_node(node.body if cond else node.orelse, env)

    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        args = [_to_decimal(_eval_node(a, env)) for a in node.args]
        if fn == "abs":
            return abs(args[0])
        if fn == "min":
            return min(args)
        if fn == "max":
            return max(args)
        if fn == "round":
            ndigits = int(args[1]) if len(args) == 2 else 2
            if ndigits < 0 or ndigits > 6:
                raise FormulaInvalidaError("round() solo admite entre 0 y 6 decimales.")
            q_exp = Decimal("1") if ndigits == 0 else Decimal(f"1e-{ndigits}")
            try:
                return args[0].quantize(q_exp, rounding=ROUND_HALF_UP)
            except (InvalidOperation, ArithmeticError, OverflowError) as exc:
                raise FormulaInvalidaError("Resultado fuera de rango al redondear la fórmula.") from exc

    raise FormulaInvalidaError(f"Nodo no soportado al evaluar fórmula: {type(node).__name__}")


def evaluar_formula_nomina(
    formula: str,
    variables: Mapping[str, Any],
    *,
    permitir_variables_extra: bool = False,
) -> Decimal:
    """Evalúa una fórmula de nómina de forma segura usando AST y Decimal."""
    env = {str(k): _to_decimal(v) for k, v in variables.items()}
    permitidas = (
        VARIABLES_FORMULA_NOMINA | frozenset(env.keys()) if permitir_variables_extra else VARIABLES_FORMULA_NOMINA
    )
    tree = validar_formula_nomina(formula, variables_permitidas=permitidas)
    res = _eval_node(tree, env)
    try:
        return _to_decimal(res).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ArithmeticError, OverflowError) as exc:
        raise FormulaInvalidaError("Resultado fuera de rango al evaluar la fórmula.") from exc
