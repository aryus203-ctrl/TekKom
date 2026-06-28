# ============================================================
#  CODE OPTIMIZER - Kompiler Mini Bahasa Sunda
#  Optimasi AST sebelum code generation
# ============================================================

from ast_nodes import *


class Optimizer:
    """
    Melakukan optimasi pada AST:
    1. Constant Folding  – evaluasi ekspresi konstan saat compile time
    2. Dead Code Elimination – buang cabang yang tidak mungkin dieksekusi
    3. Constant Propagation  – ganti variabel yang nilainya tetap
    4. Strength Reduction    – sederhanakan operasi mahal (x**2 → x*x)
    """

    def __init__(self):
        self.constants: dict[str, object] = {}   # variabel → nilai konstan
        self.optimizations: list[str] = []       # log optimasi

    def optimize(self, program: Program) -> Program:
        stmts = [s for s in (self._opt(s) for s in program.statements) if s]
        return Program(statements=stmts, line=program.line, col=program.col)

    # ── dispatcher ──────────────────────────────────────────

    def _opt(self, node: Node) -> Node | None:
        if node is None:
            return None
        method = "opt_" + type(node).__name__
        visitor = getattr(self, method, lambda n: n)
        return visitor(node)

    # ── helper evaluasi konstan ─────────────────────────────

    def _eval_binop(self, op: str, l, r):
        try:
            if op == "+":   return l + r
            if op == "-":   return l - r
            if op == "*":   return l * r
            if op == "/":   return l / r if r != 0 else None
            if op == "%":   return l % r if r != 0 else None
            if op == "**":  return l ** r
            if op == "==":  return l == r
            if op == "!=":  return l != r
            if op == "<":   return l < r
            if op == ">":   return l > r
            if op == "<=":  return l <= r
            if op == ">=":  return l >= r
        except Exception:
            pass
        return None

    def _literal(self, val, node: Node) -> Node:
        if isinstance(val, bool):
            return BooleanLiteral(value=val, line=node.line, col=node.col)
        if isinstance(val, int):
            return IntegerLiteral(value=val, line=node.line, col=node.col)
        if isinstance(val, float):
            return FloatLiteral(value=val, line=node.line, col=node.col)
        if isinstance(val, str):
            return StringLiteral(value=val, line=node.line, col=node.col)
        return node

    def _const_val(self, node: Node):
        if isinstance(node, IntegerLiteral):  return node.value
        if isinstance(node, FloatLiteral):    return node.value
        if isinstance(node, StringLiteral):   return node.value
        if isinstance(node, BooleanLiteral):  return node.value
        return None

    # ── optimasi per node ───────────────────────────────────

    def opt_BinaryOp(self, node: BinaryOp) -> Node:
        left  = self._opt(node.left)
        right = self._opt(node.right)

        # Strength reduction: x ** 2 → x * x
        if node.operator == "**":
            rv = self._const_val(right)
            if rv == 2:
                self.optimizations.append(
                    f"Baris {node.line}: x**2 → x*x (strength reduction)")
                return BinaryOp(left=left, operator="*", right=left,
                                line=node.line, col=node.col)

        lv = self._const_val(left)
        rv = self._const_val(right)

        # Constant folding
        if lv is not None and rv is not None:
            result = self._eval_binop(node.operator, lv, rv)
            if result is not None:
                self.optimizations.append(
                    f"Baris {node.line}: {lv} {node.operator} {rv} → {result} (constant folding)")
                return self._literal(result, node)

        # Identity rules: x + 0, x * 1, x * 0
        if node.operator == "+" and rv == 0:
            return left
        if node.operator == "+" and lv == 0:
            return right
        if node.operator == "*" and rv == 1:
            return left
        if node.operator == "*" and lv == 1:
            return right
        if node.operator == "*" and (rv == 0 or lv == 0):
            return IntegerLiteral(value=0, line=node.line, col=node.col)

        return BinaryOp(left=left, operator=node.operator, right=right,
                        line=node.line, col=node.col)

    def opt_UnaryOp(self, node: UnaryOp) -> Node:
        operand = self._opt(node.operand)
        val = self._const_val(operand)
        if val is not None and node.operator == "-":
            self.optimizations.append(f"Baris {node.line}: unary minus folded")
            return self._literal(-val, node)
        return UnaryOp(operator=node.operator, operand=operand,
                       line=node.line, col=node.col)

    def opt_Assignment(self, node: Assignment) -> Assignment:
        val = self._opt(node.value)
        cv  = self._const_val(val)
        if isinstance(node.target, Identifier):
            if cv is not None:
                self.constants[node.target.name] = cv
            else:
                self.constants.pop(node.target.name, None)
        return Assignment(target=node.target, value=val, line=node.line, col=node.col)

    def opt_Identifier(self, node: Identifier) -> Node:
        # Constant propagation
        if node.name in self.constants:
            val = self.constants[node.name]
            self.optimizations.append(
                f"Baris {node.line}: '{node.name}' → {val!r} (constant propagation)")
            return self._literal(val, node)
        return node

    def opt_IfStatement(self, node: IfStatement) -> Node | None:
        cond = self._opt(node.condition)
        cv   = self._const_val(cond)

        # Dead code elimination hanya jika:
        # 1. Kondisi adalah literal boolean konstan
        # 2. TIDAK ada elif_clauses — karena elif membentuk satu kesatuan
        #    logika yang tidak boleh dipecah-pecah
        if cv is not None and isinstance(cond, BooleanLiteral) and not node.elif_clauses:
            if cv:
                self.optimizations.append(
                    f"Baris {node.line}: kondisi selalu leres → cabang 'sanes' dihapus")
                return self._opt_block(node.then_body)
            else:
                self.optimizations.append(
                    f"Baris {node.line}: kondisi selalu salah → cabang 'upami' dihapus")
                if node.else_body:
                    return self._opt_block(node.else_body)
                return None

        then  = [self._opt(s) for s in node.then_body]
        elifs = [(self._opt(ec), [self._opt(s) for s in eb]) for ec, eb in node.elif_clauses]
        else_ = [self._opt(s) for s in node.else_body]
        return IfStatement(condition=cond, then_body=then,
                           elif_clauses=elifs, else_body=else_,
                           line=node.line, col=node.col)

    def _opt_block(self, stmts: list) -> Node:
        """Bungkus blok sebagai Program sementara (untuk dead code elim)."""
        optimized = [self._opt(s) for s in stmts]
        return Program(statements=[s for s in optimized if s])

    def opt_WhileStatement(self, node: WhileStatement) -> Node | None:
        cond = self._opt(node.condition)
        cv   = self._const_val(cond)
        if cv is not None and not cv:
            self.optimizations.append(f"Baris {node.line}: while(salah) dihapus")
            return None
        # Simpan state constants sebelum loop
        old_consts = self.constants.copy()
        # Jalankan body sekali untuk mengetahui variabel apa yang diubah
        body_consts_before = self.constants.copy()
        body = [self._opt(s) for s in node.body]
        # Hapus semua variabel yang mungkin berubah di dalam loop
        changed = set(body_consts_before.keys()) - set(self.constants.keys())
        changed |= {k for k in body_consts_before if body_consts_before.get(k) != self.constants.get(k)}
        # Restore tapi tanpa variabel yang berubah
        self.constants = {k: v for k, v in old_consts.items() if k not in changed}
        # Re-optimize condition dengan constants yang sudah diperbaiki
        cond = self._opt(node.condition)
        body = [self._opt(s) for s in node.body]
        self.constants = {k: v for k, v in old_consts.items() if k not in changed}
        return WhileStatement(condition=cond, body=body, line=node.line, col=node.col)

    def opt_ForStatement(self, node: ForStatement) -> ForStatement:
        iterable = self._opt(node.iterable)
        body     = [self._opt(s) for s in node.body]
        return ForStatement(variable=node.variable, iterable=iterable,
                            body=body, line=node.line, col=node.col)

    def opt_PrintStatement(self, node: PrintStatement) -> PrintStatement:
        return PrintStatement(args=[self._opt(a) for a in node.args],
                              line=node.line, col=node.col)

    def opt_InputStatement(self, node: InputStatement) -> InputStatement:
        return InputStatement(prompt=self._opt(node.prompt),
                              target=node.target,
                              line=node.line, col=node.col)

    def opt_ReturnStatement(self, node: ReturnStatement) -> ReturnStatement:
        return ReturnStatement(value=self._opt(node.value),
                               line=node.line, col=node.col)

    def opt_FunctionCall(self, node: FunctionCall) -> FunctionCall:
        return FunctionCall(callee=self._opt(node.callee),
                            args=[self._opt(a) for a in node.args],
                            line=node.line, col=node.col)

    def opt_ExprStatement(self, node: ExprStatement) -> ExprStatement:
        return ExprStatement(expr=self._opt(node.expr),
                             line=node.line, col=node.col)

    def opt_FunctionDef(self, node: FunctionDef) -> FunctionDef:
        old_consts = self.constants.copy()
        body = [self._opt(s) for s in node.body]
        self.constants = old_consts   # restore (fungsi punya scope sendiri)
        return FunctionDef(name=node.name, params=node.params, body=body,
                           line=node.line, col=node.col)

    # Literal & identifier lewat tanpa perubahan
    def opt_IntegerLiteral(self, n): return n
    def opt_FloatLiteral(self, n):   return n
    def opt_StringLiteral(self, n):  return n
    def opt_BooleanLiteral(self, n): return n
    def opt_NoneLiteral(self, n):    return n
    def opt_ListLiteral(self, n):
        return ListLiteral(elements=[self._opt(e) for e in n.elements],
                           line=n.line, col=n.col)
    def opt_IndexAccess(self, n):
        return IndexAccess(obj=self._opt(n.obj), index=self._opt(n.index),
                           line=n.line, col=n.col)
    def opt_AttributeAccess(self, n): return n
    def opt_AssignOp(self, n):
        if isinstance(n.target, Identifier):
            self.constants.pop(n.target.name, None)
        return AssignOp(target=n.target, operator=n.operator,
                        value=self._opt(n.value), line=n.line, col=n.col)
    def opt_BreakStatement(self, n):    return n
    def opt_ContinueStatement(self, n): return n