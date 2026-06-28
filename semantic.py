# ============================================================
#  SEMANTIC ANALYZER - Kompiler Mini Bahasa Sunda
#  Memeriksa kebenaran semantik: variabel, tipe, scope
# ============================================================

from ast_nodes import *


class SemanticError(Exception):
    def __init__(self, msg, line=0, col=0):
        super().__init__(f"[Semantik] Baris {line}, Kolom {col}: {msg}")


class SymbolTable:
    """Tabel simbol bertingkat (scope)."""

    def __init__(self, parent=None, name="global"):
        self.symbols: dict[str, dict] = {}
        self.parent   = parent
        self.name     = name

    def define(self, name: str, info: dict):
        self.symbols[name] = info

    def lookup(self, name: str) -> dict | None:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.lookup(name)
        return None

    def __repr__(self):
        return f"SymbolTable({self.name}, {list(self.symbols.keys())})"


class SemanticAnalyzer:
    """
    Visitor untuk analisis semantik AST.
    Memeriksa:
    - Variabel digunakan sebelum dideklarasikan
    - Fungsi dipanggil dengan jumlah argumen yang benar
    - break / continue hanya di dalam loop
    - return hanya di dalam fungsi
    """

    def __init__(self):
        self.global_scope = SymbolTable(name="global")
        self.current_scope = self.global_scope
        self.in_loop     = 0   # counter loop bersarang
        self.in_function = 0   # counter fungsi bersarang
        self.errors: list[str] = []
        self.warnings: list[str] = []

        # Fungsi bawaan (built-in)
        for fn in ("cetak", "asupkeun", "panjang", "rentang", "int", "float", "str"):
            self.global_scope.define(fn, {"type": "builtin"})

    # ── helper ──────────────────────────────────────────────

    def _error(self, msg, node=None):
        line = getattr(node, "line", 0)
        col  = getattr(node, "col",  0)
        self.errors.append(f"[Semantik] Baris {line}, Kolom {col}: {msg}")

    def _warn(self, msg, node=None):
        line = getattr(node, "line", 0)
        self.warnings.append(f"[Peringatan] Baris {line}: {msg}")

    def _push_scope(self, name=""):
        self.current_scope = SymbolTable(parent=self.current_scope, name=name)

    def _pop_scope(self):
        self.current_scope = self.current_scope.parent

    # ── entry ───────────────────────────────────────────────

    def analyze(self, program: Program) -> bool:
        for stmt in program.statements:
            self._visit(stmt)
        return len(self.errors) == 0

    def _visit(self, node: Node):
        if node is None:
            return
        method = "visit_" + type(node).__name__
        visitor = getattr(self, method, self._generic_visit)
        return visitor(node)

    def _generic_visit(self, node: Node):
        pass

    # ── visitors ────────────────────────────────────────────

    def visit_Program(self, node: Program):
        for s in node.statements:
            self._visit(s)

    def visit_FunctionDef(self, node: FunctionDef):
        if self.current_scope.lookup(node.name) and \
           self.current_scope.symbols.get(node.name, {}).get("type") != "builtin":
            self._warn(f"Fungsi '{node.name}' ditetepkeun deui", node)
        self.current_scope.define(node.name, {
            "type": "function",
            "params": node.params,
            "arity": len(node.params),
        })
        self._push_scope(node.name)
        self.in_function += 1
        for p in node.params:
            self.current_scope.define(p, {"type": "param"})
        for stmt in node.body:
            self._visit(stmt)
        self.in_function -= 1
        self._pop_scope()

    def visit_Assignment(self, node: Assignment):
        self._visit(node.value)
        name = None
        if isinstance(node.target, Identifier):
            name = node.target.name
        elif isinstance(node.target, IndexAccess):
            self._visit(node.target)
        if name:
            self.current_scope.define(name, {"type": "variable"})

    def visit_AssignOp(self, node: AssignOp):
        if isinstance(node.target, Identifier):
            if not self.current_scope.lookup(node.target.name):
                self._error(f"Variabel '{node.target.name}' can't augment-assign before definition", node)
        self._visit(node.value)

    def visit_Identifier(self, node: Identifier):
        if not self.current_scope.lookup(node.name):
            self._error(f"Variabel '{node.name}' can't dipakékeun saméméh ditetepkeun", node)

    def visit_FunctionCall(self, node: FunctionCall):
        if isinstance(node.callee, Identifier):
            info = self.current_scope.lookup(node.callee.name)
            if not info:
                self._error(f"Fungsi / variabel '{node.callee.name}' can't dipikawanoh", node)
            elif info.get("type") == "function":
                expected = info.get("arity", -1)
                if expected >= 0 and len(node.args) != expected:
                    self._error(
                        f"Fungsi '{node.callee.name}' merlukeun {expected} argumen, "
                        f"meunang {len(node.args)}", node)
        for a in node.args:
            self._visit(a)

    def visit_PrintStatement(self, node: PrintStatement):
        for a in node.args:
            self._visit(a)

    def visit_InputStatement(self, node: InputStatement):
        if node.prompt:
            self._visit(node.prompt)

    def visit_IfStatement(self, node: IfStatement):
        self._visit(node.condition)
        self._push_scope("if")
        for s in node.then_body:
            self._visit(s)
        self._pop_scope()
        for ec, eb in node.elif_clauses:
            self._visit(ec)
            self._push_scope("elif")
            for s in eb:
                self._visit(s)
            self._pop_scope()
        if node.else_body:
            self._push_scope("else")
            for s in node.else_body:
                self._visit(s)
            self._pop_scope()

    def visit_WhileStatement(self, node: WhileStatement):
        self._visit(node.condition)
        self._push_scope("salami")
        self.in_loop += 1
        for s in node.body:
            self._visit(s)
        self.in_loop -= 1
        self._pop_scope()

    def visit_ForStatement(self, node: ForStatement):
        self._visit(node.iterable)
        self._push_scope("kanggo")
        self.in_loop += 1
        if isinstance(node.variable, Identifier):
            self.current_scope.define(node.variable.name, {"type": "variable"})
        for s in node.body:
            self._visit(s)
        self.in_loop -= 1
        self._pop_scope()

    def visit_BreakStatement(self, node: BreakStatement):
        if self.in_loop == 0:
            self._error("'eureun' ngan bisa dipakékeun di jero loop", node)

    def visit_ContinueStatement(self, node: ContinueStatement):
        if self.in_loop == 0:
            self._error("'teraskeun' ngan bisa dipakékeun di jero loop", node)

    def visit_ReturnStatement(self, node: ReturnStatement):
        if self.in_function == 0:
            self._error("'balik' ngan bisa dipakékeun di jero fungsi", node)
        if node.value:
            self._visit(node.value)

    def visit_BinaryOp(self, node: BinaryOp):
        self._visit(node.left)
        self._visit(node.right)

    def visit_UnaryOp(self, node: UnaryOp):
        self._visit(node.operand)

    def visit_ExprStatement(self, node: ExprStatement):
        self._visit(node.expr)

    def visit_IndexAccess(self, node: IndexAccess):
        self._visit(node.obj)
        self._visit(node.index)

    def visit_AttributeAccess(self, node: AttributeAccess):
        self._visit(node.obj)

    def visit_ListLiteral(self, node: ListLiteral):
        for e in node.elements:
            self._visit(e)

    def visit_DictLiteral(self, node: DictLiteral):
        for k, v in zip(node.keys, node.values):
            self._visit(k)
            self._visit(v)

    # literal → tidak perlu cek
    def visit_IntegerLiteral(self, node): pass
    def visit_FloatLiteral(self, node):   pass
    def visit_StringLiteral(self, node):  pass
    def visit_BooleanLiteral(self, node): pass
    def visit_NoneLiteral(self, node):    pass
