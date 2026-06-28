# ============================================================
#  AST (Abstract Syntax Tree) - Kompiler Mini Bahasa Sunda
# ============================================================

from typing import Optional


# ── Base ──────────────────────────────────────────────────────

class Node:
    """Base class semua node AST."""
    def __init__(self, line=0, col=0):
        self.line = line
        self.col  = col

    def accept(self, visitor):
        method = "visit_" + type(self).__name__
        return getattr(visitor, method)(self)


# ── Literal ───────────────────────────────────────────────────

class IntegerLiteral(Node):
    def __init__(self, value, line=0, col=0):
        super().__init__(line, col); self.value = value

class FloatLiteral(Node):
    def __init__(self, value, line=0, col=0):
        super().__init__(line, col); self.value = value

class StringLiteral(Node):
    def __init__(self, value, line=0, col=0):
        super().__init__(line, col); self.value = value

class BooleanLiteral(Node):
    def __init__(self, value, line=0, col=0):
        super().__init__(line, col); self.value = value

class NoneLiteral(Node):
    pass


# ── Ekspresi ─────────────────────────────────────────────────

class Identifier(Node):
    def __init__(self, name, line=0, col=0):
        super().__init__(line, col); self.name = name

class BinaryOp(Node):
    def __init__(self, left, operator, right, line=0, col=0):
        super().__init__(line, col)
        self.left = left; self.operator = operator; self.right = right 

class UnaryOp(Node):
    def __init__(self, operator, operand, line=0, col=0):
        super().__init__(line, col)
        self.operator = operator; self.operand = operand

class AssignOp(Node):
    def __init__(self, target, operator, value, line=0, col=0):
        super().__init__(line, col)
        self.target = target; self.operator = operator; self.value = value

class Assignment(Node):
    def __init__(self, target, value, line=0, col=0):
        super().__init__(line, col)
        self.target = target; self.value = value

class FunctionCall(Node):
    def __init__(self, callee, args, line=0, col=0):
        super().__init__(line, col)
        self.callee = callee; self.args = args

class IndexAccess(Node):
    def __init__(self, obj, index, line=0, col=0):
        super().__init__(line, col)
        self.obj = obj; self.index = index

class AttributeAccess(Node):
    def __init__(self, obj, attr, line=0, col=0):
        super().__init__(line, col)
        self.obj = obj; self.attr = attr

class ListLiteral(Node):
    def __init__(self, elements, line=0, col=0):
        super().__init__(line, col); self.elements = elements

class DictLiteral(Node):
    def __init__(self, keys, values, line=0, col=0):
        super().__init__(line, col)
        self.keys = keys; self.values = values


# ── Pernyataan (Statement) ───────────────────────────────────

class ExprStatement(Node):
    def __init__(self, expr, line=0, col=0):
        super().__init__(line, col); self.expr = expr

class PrintStatement(Node):
    def __init__(self, args, line=0, col=0):
        super().__init__(line, col); self.args = args

class InputStatement(Node):
    def __init__(self, prompt=None, target=None, line=0, col=0):
        super().__init__(line, col)
        self.prompt = prompt; self.target = target

class IfStatement(Node):
    def __init__(self, condition, then_body, elif_clauses, else_body, line=0, col=0):
        super().__init__(line, col)
        self.condition = condition; self.then_body = then_body
        self.elif_clauses = elif_clauses; self.else_body = else_body

class WhileStatement(Node):
    def __init__(self, condition, body, line=0, col=0):
        super().__init__(line, col)
        self.condition = condition; self.body = body

class ForStatement(Node):
    def __init__(self, variable, iterable, body, line=0, col=0):
        super().__init__(line, col)
        self.variable = variable; self.iterable = iterable; self.body = body

class BreakStatement(Node):
    pass

class ContinueStatement(Node):
    pass

class ReturnStatement(Node):
    def __init__(self, value=None, line=0, col=0):
        super().__init__(line, col); self.value = value

class FunctionDef(Node):
    def __init__(self, name, params, body, line=0, col=0):
        super().__init__(line, col)
        self.name = name; self.params = params; self.body = body

class Program(Node):
    def __init__(self, statements, line=0, col=0):
        super().__init__(line, col); self.statements = statements
