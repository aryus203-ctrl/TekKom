# ============================================================
#  CODE GENERATOR - Kompiler Mini Bahasa Sunda
#  Menghasilkan kode Python dari AST yang telah dioptimasi
# ============================================================

from ast_nodes import *
import io


class CodeGenerator:
    """
    Mengubah AST Bahasa Sunda → kode Python siap-jalan.
    """

    def __init__(self, indent_size: int = 4):
        self._buf         = io.StringIO()
        self._indent_lvl  = 0
        self._indent_size = indent_size

    # ── output helper ───────────────────────────────────────

    def _write(self, text: str):
        self._buf.write(text)

    def _writeln(self, text: str = ""):
        self._buf.write(" " * (self._indent_lvl * self._indent_size) + text + "\n")

    def _indent(self):
        self._indent_lvl += 1

    def _dedent(self):
        self._indent_lvl = max(0, self._indent_lvl - 1)

    def generate(self, program: Program) -> str:
        self._write("# === Kode Hasil Kompilasi Bahasa Sunda ===\n\n")
        self._gen_block(program.statements)
        return self._buf.getvalue()

    def _gen_block(self, stmts: list):
        for s in stmts:
            if s:
                self._gen(s)

    # ── dispatcher ──────────────────────────────────────────

    def _gen(self, node: Node):
        method = "gen_" + type(node).__name__
        visitor = getattr(self, method, self._gen_unknown)
        return visitor(node)

    def _gen_unknown(self, node):
        self._writeln(f"# [UNKNOWN NODE: {type(node).__name__}]")

    # ── ekspresi (mengembalikan string) ─────────────────────

    def _expr(self, node: Node) -> str:
        method = "expr_" + type(node).__name__
        visitor = getattr(self, method, None)
        if visitor:
            return visitor(node)
        # fallback: generate sebagai statement
        old_buf = self._buf
        self._buf = io.StringIO()
        self._gen(node)
        result = self._buf.getvalue().strip()
        self._buf = old_buf
        return result

    def expr_IntegerLiteral(self, n):  return str(n.value)
    def expr_FloatLiteral(self, n):    return str(n.value)
    def expr_StringLiteral(self, n):   return repr(n.value)
    def expr_BooleanLiteral(self, n):  return "True" if n.value else "False"
    def expr_NoneLiteral(self, n):     return "None"
    def expr_Identifier(self, n):      return n.name

    def expr_BinaryOp(self, n: BinaryOp) -> str:
        l = self._expr(n.left)
        r = self._expr(n.right)
        op_map = {
            "sareng": "and", "atawa": "or",
            "+": "+", "-": "-", "*": "*", "/": "/",
            "%": "%", "**": "**",
            "==": "==", "!=": "!=",
            "<": "<", ">": ">", "<=": "<=", ">=": ">=",
        }
        op = op_map.get(n.operator, n.operator)
        return f"({l} {op} {r})"

    def expr_UnaryOp(self, n: UnaryOp) -> str:
        operand = self._expr(n.operand)
        if n.operator == "sanes_bool":
            return f"(not {operand})"
        return f"({n.operator}{operand})"

    def expr_FunctionCall(self, n: FunctionCall) -> str:
        callee = self._expr(n.callee)
        args   = ", ".join(self._expr(a) for a in n.args)
        return f"{callee}({args})"

    def expr_IndexAccess(self, n: IndexAccess) -> str:
        return f"{self._expr(n.obj)}[{self._expr(n.index)}]"

    def expr_AttributeAccess(self, n: AttributeAccess) -> str:
        return f"{self._expr(n.obj)}.{n.attr}"

    def expr_ListLiteral(self, n: ListLiteral) -> str:
        elems = ", ".join(self._expr(e) for e in n.elements)
        return f"[{elems}]"

    def expr_DictLiteral(self, n: DictLiteral) -> str:
        pairs = ", ".join(f"{self._expr(k)}: {self._expr(v)}"
                          for k, v in zip(n.keys, n.values))
        return "{" + pairs + "}"

    def expr_AssignOp(self, n: AssignOp) -> str:
        return f"{self._expr(n.target)} {n.operator} {self._expr(n.value)}"

    # ── pernyataan ──────────────────────────────────────────

    def gen_FunctionDef(self, node: FunctionDef):
        params = ", ".join(node.params)
        self._writeln(f"def {node.name}({params}):")
        self._indent()
        if not node.body:
            self._writeln("pass")
        else:
            self._gen_block(node.body)
        self._dedent()
        self._writeln()

    def gen_PrintStatement(self, node: PrintStatement):
        args = ", ".join(self._expr(a) for a in node.args)
        self._writeln(f"print({args})")

    def gen_InputStatement(self, node: InputStatement):
        prompt = self._expr(node.prompt) if node.prompt else '""'
        if node.target:
            self._writeln(f"{self._expr(node.target)} = input({prompt})")
        else:
            self._writeln(f"input({prompt})")

    def gen_Assignment(self, node: Assignment):
        self._writeln(f"{self._expr(node.target)} = {self._expr(node.value)}")

    def gen_AssignOp(self, node: AssignOp):
        self._writeln(f"{self._expr(node.target)} {node.operator} {self._expr(node.value)}")

    def gen_ExprStatement(self, node: ExprStatement):
        self._writeln(self._expr(node.expr))

    def gen_IfStatement(self, node: IfStatement):
        self._writeln(f"if {self._expr(node.condition)}:")
        self._indent()
        if not node.then_body:
            self._writeln("pass")
        else:
            self._gen_block(node.then_body)
        self._dedent()

        for ec, eb in node.elif_clauses:
            self._writeln(f"elif {self._expr(ec)}:")
            self._indent()
            self._gen_block(eb) if eb else self._writeln("pass")
            self._dedent()

        if node.else_body:
            self._writeln("else:")
            self._indent()
            self._gen_block(node.else_body)
            self._dedent()

    def gen_WhileStatement(self, node: WhileStatement):
        self._writeln(f"while {self._expr(node.condition)}:")
        self._indent()
        if not node.body:
            self._writeln("pass")
        else:
            self._gen_block(node.body)
        self._dedent()

    def gen_ForStatement(self, node: ForStatement):
        self._writeln(f"for {self._expr(node.variable)} in {self._expr(node.iterable)}:")
        self._indent()
        if not node.body:
            self._writeln("pass")
        else:
            self._gen_block(node.body)
        self._dedent()

    def gen_ReturnStatement(self, node: ReturnStatement):
        if node.value:
            self._writeln(f"return {self._expr(node.value)}")
        else:
            self._writeln("return")

    def gen_BreakStatement(self, _):
        self._writeln("break")

    def gen_ContinueStatement(self, _):
        self._writeln("continue")

    # Program wrapper
    def gen_Program(self, node: Program):
        self._gen_block(node.statements)
