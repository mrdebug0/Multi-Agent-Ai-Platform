import ast
import operator
from typing import Any

from app.tools.base_tool import BaseTool, ToolResult

_BINARY_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_eval_node(node: ast.AST) -> float:
    """Recursively evaluate only numeric literals and basic arithmetic AST nodes."""
    if isinstance(node, ast.Expression):
        return _safe_eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left = _safe_eval_node(node.left)
        right = _safe_eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent too large.")
        return float(_BINARY_OPS[type(node.op)](left, right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_safe_eval_node(node.operand)))
    raise ValueError(f"Unsupported or unsafe expression element: {type(node).__name__}")


class CalculatorTool(BaseTool):
    """Evaluates arithmetic expressions safely without Python eval()."""

    name = "calculator"
    description = "Safely evaluate basic arithmetic expressions like '(12 + 8) * 3'."

    async def run(self, expression: str = "", **_: Any) -> ToolResult:
        cleaned = expression.strip()
        if not cleaned:
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error="Expression cannot be empty.",
            )
        tree = ast.parse(cleaned, mode="eval")
        value = _safe_eval_node(tree)
        formatted = str(int(value)) if value.is_integer() else f"{value:.6g}"
        return ToolResult(tool_name=self.name, success=True, output=formatted)
