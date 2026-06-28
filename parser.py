# ============================================================
#  PARSER - Kompiler Mini Bahasa Sunda
#  Membangun AST dari daftar token hasil Lexer
# ============================================================

from lexer import Token, TokenType
from ast_nodes import *


class ParseError(Exception):
    def __init__(self, msg, line=0, col=0):
        super().__init__(f"[Parser] Baris {line}, Kolom {col}: {msg}")


class Parser:
    def __init__(self, tokens: list[Token]):
        # buang token NEWLINE & UNKNOWN yang tidak diperlukan untuk parsing
        self.tokens = [t for t in tokens if t.type not in (TokenType.NEWLINE,)]
        self.pos = 0

    # ── helper ──────────────────────────────────────────────

    def _peek(self, offset=0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]  # EOF

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def _check(self, *types: TokenType) -> bool:
        return self._peek().type in types

    def _match(self, *types: TokenType) -> bool:
        if self._check(*types):
            self._advance()
            return True
        return False

    def _expect(self, type_: TokenType, msg: str = "") -> Token:
        if self._check(type_):
            return self._advance()
        tok = self._peek()
        raise ParseError(msg or f"Ekspektasi {type_.name}, meunang '{tok.value}'",
                         tok.line, tok.col)

    # ── entry point ─────────────────────────────────────────

    def parse(self) -> Program:
        stmts = self._parse_block_until(TokenType.EOF)
        return Program(statements=stmts)

    # ── blok & pernyataan ───────────────────────────────────

    def _parse_block_until(self, *stop: TokenType) -> list:
        stmts = []
        while not self._check(*stop):
            if self._check(TokenType.DEDENT, TokenType.EOF):
                break
            s = self._parse_statement()
            if s:
                stmts.append(s) 
        return stmts

    def _parse_indented_block(self) -> list:
        self._expect(TokenType.INDENT, "Indentasi diperlukeun saatos ':'")
        stmts = self._parse_block_until(TokenType.DEDENT, TokenType.EOF)
        self._match(TokenType.DEDENT)
        return stmts

    def _parse_statement(self) -> Node:
        tok = self._peek()

        if tok.type == TokenType.FUNGSI:
            return self._parse_function_def()
        if tok.type == TokenType.UPAMI:
            return self._parse_if()
        if tok.type == TokenType.SALAMI:
            return self._parse_while()
        if tok.type == TokenType.KANGGO:
            return self._parse_for()
        if tok.type == TokenType.CETAK:
            return self._parse_print()
        if tok.type == TokenType.ASUPKEUN:
            return self._parse_input()
        if tok.type == TokenType.BALIK:
            return self._parse_return()
        if tok.type == TokenType.EUREUN:
            self._advance()
            return BreakStatement(line=tok.line, col=tok.col)
        if tok.type == TokenType.TERASKEUN:
            self._advance()
            return ContinueStatement(line=tok.line, col=tok.col)

        return self._parse_expr_or_assign()

    # ── fungsi ──────────────────────────────────────────────

    def _parse_function_def(self) -> FunctionDef:
        tok = self._expect(TokenType.FUNGSI)
        name_tok = self._expect(TokenType.IDENTIFIER, "Ngaran fungsi diperlukeun")
        self._expect(TokenType.LPAREN, "Ekspektasi '('")
        params = []
        if not self._check(TokenType.RPAREN):
            params.append(self._expect(TokenType.IDENTIFIER).value)
            while self._match(TokenType.KOMA):
                params.append(self._expect(TokenType.IDENTIFIER).value)
        self._expect(TokenType.RPAREN, "Ekspektasi ')'")
        self._expect(TokenType.TITIK_DUA, "Ekspektasi ':' saatos parameter")
        body = self._parse_indented_block()
        return FunctionDef(name=name_tok.value, params=params, body=body,
                           line=tok.line, col=tok.col)

    # ── if / upami ──────────────────────────────────────────

    def _parse_if(self) -> IfStatement:
        tok = self._expect(TokenType.UPAMI)
        cond = self._parse_expression()
        self._expect(TokenType.TITIK_DUA)
        then_body = self._parse_indented_block()

        elif_clauses = []
        else_body = []

        while self._check(TokenType.UPAMI_SANES):
            self._advance()
            ec = self._parse_expression()
            self._expect(TokenType.TITIK_DUA)
            eb = self._parse_indented_block()
            elif_clauses.append((ec, eb))

        if self._match(TokenType.SANES):
            self._expect(TokenType.TITIK_DUA)
            else_body = self._parse_indented_block()

        return IfStatement(condition=cond, then_body=then_body,
                           elif_clauses=elif_clauses, else_body=else_body,
                           line=tok.line, col=tok.col)

    # ── while / salami ──────────────────────────────────────

    def _parse_while(self) -> WhileStatement:
        tok = self._expect(TokenType.SALAMI)
        cond = self._parse_expression()
        self._expect(TokenType.TITIK_DUA)
        body = self._parse_indented_block()
        return WhileStatement(condition=cond, body=body, line=tok.line, col=tok.col)

    # ── for / kanggo ────────────────────────────────────────

    def _parse_for(self) -> ForStatement:
        tok = self._expect(TokenType.KANGGO)
        var = Identifier(name=self._expect(TokenType.IDENTIFIER).value)
        self._expect(TokenType.DINA, "Ekspektasi 'dina' saatos variabel for")
        iterable = self._parse_expression()
        self._expect(TokenType.TITIK_DUA)
        body = self._parse_indented_block()
        return ForStatement(variable=var, iterable=iterable, body=body,
                            line=tok.line, col=tok.col)

    # ── cetak / print ───────────────────────────────────────

    def _parse_print(self) -> PrintStatement:
        tok = self._expect(TokenType.CETAK)
        self._expect(TokenType.LPAREN)
        args = []
        if not self._check(TokenType.RPAREN):
            args.append(self._parse_expression())
            while self._match(TokenType.KOMA):
                args.append(self._parse_expression())
        self._expect(TokenType.RPAREN)
        return PrintStatement(args=args, line=tok.line, col=tok.col)

    # ── asupkeun / input ────────────────────────────────────

    def _parse_input(self) -> InputStatement:
        tok = self._expect(TokenType.ASUPKEUN)
        self._expect(TokenType.LPAREN)
        prompt = None
        if not self._check(TokenType.RPAREN):
            prompt = self._parse_expression()
        self._expect(TokenType.RPAREN)
        return InputStatement(prompt=prompt, target=None, line=tok.line, col=tok.col)

    # ── balik / return ──────────────────────────────────────

    def _parse_return(self) -> ReturnStatement:
        tok = self._expect(TokenType.BALIK)
        value = None
        if not self._check(TokenType.EOF, TokenType.DEDENT, TokenType.NEWLINE):
            value = self._parse_expression()
        return ReturnStatement(value=value, line=tok.line, col=tok.col)

    # ── ekspresi & penugasan ────────────────────────────────

    def _parse_expr_or_assign(self) -> Node:
        expr = self._parse_expression()
        tok = self._peek()

        if tok.type == TokenType.ASSIGN:
            self._advance()
            value = self._parse_expression()
            return Assignment(target=expr, value=value, line=tok.line, col=tok.col)

        aug_map = {
            TokenType.TAMBAH_ASSIGN: "+=",
            TokenType.KURANG_ASSIGN: "-=",
            TokenType.KALI_ASSIGN:   "*=",
            TokenType.BAGI_ASSIGN:   "/=",
        }
        if tok.type in aug_map:
            self._advance()
            value = self._parse_expression()
            return AssignOp(target=expr, operator=aug_map[tok.type], value=value,
                            line=tok.line, col=tok.col)

        return ExprStatement(expr=expr, line=expr.line, col=expr.col)

    # ── ekspresi (precedence climbing) ──────────────────────

    def _parse_expression(self) -> Node:
        return self._parse_or()

    def _parse_or(self) -> Node:
        left = self._parse_and()
        while self._check(TokenType.ATAWA):
            op = self._advance().value
            right = self._parse_and()
            left = BinaryOp(left=left, operator=op, right=right,
                            line=left.line, col=left.col)
        return left

    def _parse_and(self) -> Node:
        left = self._parse_not()
        while self._check(TokenType.SARENG):
            op = self._advance().value
            right = self._parse_not()
            left = BinaryOp(left=left, operator=op, right=right,
                            line=left.line, col=left.col)
        return left

    def _parse_not(self) -> Node:
        if self._check(TokenType.SANES_BOOL):
            tok = self._advance()
            operand = self._parse_not()
            return UnaryOp(operator="sanes_bool", operand=operand,
                           line=tok.line, col=tok.col)
        return self._parse_comparison()

    def _parse_comparison(self) -> Node:
        left = self._parse_addition()
        cmp_ops = {
            TokenType.SARUA:         "==",
            TokenType.TEU_SARUA:     "!=",
            TokenType.LEUWIH_LEUTIK: "<",
            TokenType.LEUWIH_GEDE:   ">",
            TokenType.LEUTIK_SARUA:  "<=",
            TokenType.GEDE_SARUA:    ">=",
        }
        while self._peek().type in cmp_ops:
            op = cmp_ops[self._advance().type]
            right = self._parse_addition()
            left = BinaryOp(left=left, operator=op, right=right,
                            line=left.line, col=left.col)
        return left

    def _parse_addition(self) -> Node:
        left = self._parse_multiplication()
        while self._check(TokenType.TAMBAH, TokenType.KURANG):
            op = self._advance().value
            right = self._parse_multiplication()
            left = BinaryOp(left=left, operator=op, right=right,
                            line=left.line, col=left.col)
        return left

    def _parse_multiplication(self) -> Node:
        left = self._parse_unary()
        while self._check(TokenType.KALI, TokenType.BAGI, TokenType.MODULO, TokenType.PANGKAT):
            op = self._advance().value
            right = self._parse_unary()
            left = BinaryOp(left=left, operator=op, right=right,
                            line=left.line, col=left.col)
        return left

    def _parse_unary(self) -> Node:
        if self._check(TokenType.KURANG):
            tok = self._advance()
            return UnaryOp(operator="-", operand=self._parse_unary(),
                           line=tok.line, col=tok.col)
        return self._parse_postfix()

    def _parse_postfix(self) -> Node:
        expr = self._parse_primary()
        while True:
            if self._check(TokenType.LPAREN):       # function call
                expr = self._parse_call(expr)
            elif self._check(TokenType.LBRACKET):   # index access
                tok = self._advance()
                idx = self._parse_expression()
                self._expect(TokenType.RBRACKET)
                expr = IndexAccess(obj=expr, index=idx, line=tok.line, col=tok.col)
            elif self._check(TokenType.TITIK):      # attribute access
                tok = self._advance()
                attr = self._expect(TokenType.IDENTIFIER).value
                expr = AttributeAccess(obj=expr, attr=attr, line=tok.line, col=tok.col) 
            else:
                break
        return expr

    def _parse_call(self, callee: Node) -> FunctionCall:
        tok = self._expect(TokenType.LPAREN)
        args = []
        if not self._check(TokenType.RPAREN):
            args.append(self._parse_expression())
            while self._match(TokenType.KOMA):
                args.append(self._parse_expression())
        self._expect(TokenType.RPAREN)
        return FunctionCall(callee=callee, args=args, line=tok.line, col=tok.col)

    def _parse_primary(self) -> Node: 
        tok = self._peek()

        if tok.type == TokenType.INTEGER:
            self._advance()
            return IntegerLiteral(value=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.FLOAT:
            self._advance()
            return FloatLiteral(value=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.STRING:
            self._advance()
            return StringLiteral(value=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.LERES:
            self._advance()
            return BooleanLiteral(value=True, line=tok.line, col=tok.col)

        if tok.type == TokenType.SALAH:
            self._advance()
            return BooleanLiteral(value=False, line=tok.line, col=tok.col)

        if tok.type == TokenType.TEU_AYA:
            self._advance()
            return NoneLiteral(line=tok.line, col=tok.col)

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(name=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expression()
            self._expect(TokenType.RPAREN)
            return expr

        if tok.type == TokenType.LBRACKET:
            return self._parse_list()

        raise ParseError(f"Token teu dipikawanoh: '{tok.value}'", tok.line, tok.col)

    def _parse_list(self) -> ListLiteral:
        tok = self._expect(TokenType.LBRACKET)
        elems = []
        if not self._check(TokenType.RBRACKET):
            elems.append(self._parse_expression())
            while self._match(TokenType.KOMA):
                if self._check(TokenType.RBRACKET):
                    break
                elems.append(self._parse_expression())
        self._expect(TokenType.RBRACKET)
        return ListLiteral(elements=elems, line=tok.line, col=tok.col)
