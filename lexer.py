# ============================================================
#  LEXER / SCANNER - Kompiler Mini Bahasa Sunda
# ============================================================

import re
from enum import Enum, auto

class TokenType(Enum):
    # --- Keyword Bahasa Sunda ---
    CETAK       = auto()   # print
    ASUPKEUN    = auto()   # input
    UPAMI       = auto()   # if
    SANES       = auto()   # else
    SALAMI      = auto()   # while
    KANGGO      = auto()   # for
    DINA        = auto()   # in
    EUREUN      = auto()   # break
    TERASKEUN   = auto()   # continue
    BALIK       = auto()   # return
    FUNGSI      = auto()   # def / function
    LERES       = auto()   # True
    SALAH       = auto()   # False
    TEU_AYA     = auto()   # None
    SARENG      = auto()   # and
    ATAWA       = auto()   # or
    SANES_BOOL  = auto()   # not
    UPAMI_SANES = auto()   # elif

    # --- Tipe Data ---
    INTEGER     = auto()
    FLOAT       = auto()
    STRING      = auto()
    BOOLEAN     = auto()

    # --- Identifier & Simbol ---
    IDENTIFIER  = auto()

    # --- Operator Aritmetika ---
    TAMBAH      = auto()   # +
    KURANG      = auto()   # -
    KALI        = auto()   # *
    BAGI        = auto()   # /
    MODULO      = auto()   # %
    PANGKAT     = auto()   # **

    # --- Operator Perbandingan ---
    SARUA       = auto()   # ==
    TEU_SARUA   = auto()   # !=
    LEUWIH_LEUTIK = auto() # <
    LEUWIH_GEDE   = auto() # >
    LEUTIK_SARUA  = auto() # <=
    GEDE_SARUA    = auto() # >=

    # --- Operator Penugasan ---
    ASSIGN      = auto()   # =
    TAMBAH_ASSIGN = auto() # +=
    KURANG_ASSIGN = auto() # -=
    KALI_ASSIGN   = auto() # *=
    BAGI_ASSIGN   = auto() # /=

    # --- Tanda Baca ---
    LPAREN      = auto()   # (
    RPAREN      = auto()   # )
    LBRACE      = auto()   # {
    RBRACE      = auto()   # }
    LBRACKET    = auto()   # [
    RBRACKET    = auto()   # ]
    TITIK_DUA   = auto()   # :
    KOMA        = auto()   # ,
    TITIK       = auto()   # .
    TITIK_KOMA  = auto()   # ;

    # --- Khusus ---
    NEWLINE     = auto()
    INDENT      = auto()
    DEDENT      = auto()
    EOF         = auto()
    UNKNOWN     = auto()


# Peta keyword → TokenType
KEYWORDS = {
    "cetak":        TokenType.CETAK,
    "asupkeun":     TokenType.ASUPKEUN,
    "upami":        TokenType.UPAMI,
    "sanes":        TokenType.SANES,
    "upami_sanes":  TokenType.UPAMI_SANES,
    "salami":       TokenType.SALAMI,
    "kanggo":       TokenType.KANGGO,
    "dina":         TokenType.DINA,
    "eureun":       TokenType.EUREUN,
    "teraskeun":    TokenType.TERASKEUN,
    "balik":        TokenType.BALIK,
    "fungsi":       TokenType.FUNGSI,
    "leres":        TokenType.LERES,
    "salah":        TokenType.SALAH,
    "teu_aya":      TokenType.TEU_AYA,
    "sareng":       TokenType.SARENG,
    "atawa":        TokenType.ATAWA,
    "sanes_bool":   TokenType.SANES_BOOL,
}


class Token:
    def __init__(self, type_: TokenType, value, line: int, col: int):
        self.type  = type_
        self.value = value
        self.line  = line
        self.col   = col

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, baris={self.line}, kol={self.col})"


class LexerError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"[Lexer] Baris {line}, Kolom {col}: {msg}")
        self.line = line
        self.col  = col


class Lexer:
    """
    Scanner / Tokenizer untuk Bahasa Sunda.
    Mengubah source code menjadi daftar Token.
    """

    def __init__(self, source: str):
        self.source = source
        self.pos    = 0
        self.line   = 1
        self.col    = 1
        self.tokens: list[Token] = []
        self._indent_stack = [0]

    # ── helper ──────────────────────────────────────────────

    def _peek(self, offset=0) -> str:
        idx = self.pos + offset
        return self.source[idx] if idx < len(self.source) else ""

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col   = 1
        else:
            self.col += 1
        return ch

    def _add(self, type_: TokenType, value, line=None, col=None):
        self.tokens.append(Token(type_, value, line or self.line, col or self.col))

    def _match(self, expected: str) -> bool:
        if self._peek() == expected:
            self._advance()
            return True
        return False

    # ── tokenizer utama ─────────────────────────────────────

    def tokenize(self) -> list[Token]:
        while self.pos < len(self.source):
            self._scan_token()

        # tutup semua indent terbuka
        while len(self._indent_stack) > 1:
            self._indent_stack.pop()
            self._add(TokenType.DEDENT, None)

        self._add(TokenType.EOF, None)
        return self.tokens

    def _scan_token(self):
        # tangani awal baris (indentasi)
        if self.col == 1:
            self._handle_indent()
            if self.pos >= len(self.source):
                return

        ch = self._peek()

        # ── skip spasi & tab (bukan awal baris) ──
        if ch in (" ", "\t"):
            self._advance()
            return

        # ── komentar (#) ──
        if ch == "#":
            while self._peek() and self._peek() != "\n":
                self._advance()
            return

        # ── newline ──
        if ch == "\n":
            ln, cl = self.line, self.col
            self._advance()
            self._add(TokenType.NEWLINE, "\n", ln, cl)
            return

        # ── string ──
        if ch in ('"', "'"):
            self._read_string()
            return

        # ── angka ──
        if ch.isdigit():
            self._read_number()
            return

        # ── identifier / keyword ──
        if ch.isalpha() or ch == "_":
            self._read_identifier()
            return

        # ── operator & tanda baca ──
        self._read_symbol()

    def _handle_indent(self):
        indent = 0
        while self._peek() in (" ", "\t"):
            indent += 4 if self._peek() == "\t" else 1
            self._advance()

        # skip baris kosong atau komentar
        if self._peek() in ("\n", "#", ""):
            return

        prev = self._indent_stack[-1]
        if indent > prev:
            self._indent_stack.append(indent)
            self._add(TokenType.INDENT, indent)
        elif indent < prev:
            while self._indent_stack[-1] > indent:
                self._indent_stack.pop()
                self._add(TokenType.DEDENT, indent)
            if self._indent_stack[-1] != indent:
                raise LexerError("Indentasi teu konsisten", self.line, self.col)

    def _read_string(self):
        ln, cl = self.line, self.col
        quote = self._advance()
        result = []
        while self._peek() and self._peek() != quote:
            if self._peek() == "\\":
                self._advance()
                esc = self._advance()
                result.append({"n": "\n", "t": "\t", "\\": "\\"}.get(esc, esc))
            else:
                result.append(self._advance())
        if not self._peek():
            raise LexerError("String teu ditutup", ln, cl)
        self._advance()  # tutup quote
        self._add(TokenType.STRING, "".join(result), ln, cl)

    def _read_number(self):
        ln, cl = self.line, self.col
        buf = []
        is_float = False
        while self._peek().isdigit():
            buf.append(self._advance())
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            buf.append(self._advance())
            while self._peek().isdigit():
                buf.append(self._advance())
        val = float("".join(buf)) if is_float else int("".join(buf))
        self._add(TokenType.FLOAT if is_float else TokenType.INTEGER, val, ln, cl)

    def _read_identifier(self):
        ln, cl = self.line, self.col
        buf = []
        while self._peek().isalnum() or self._peek() == "_":
            buf.append(self._advance())
        word = "".join(buf)
        ttype = KEYWORDS.get(word, TokenType.IDENTIFIER)
        self._add(ttype, word, ln, cl)

    def _read_symbol(self):
        ln, cl = self.line, self.col
        ch = self._advance()

        if ch == "+":
            ttype = TokenType.TAMBAH_ASSIGN if self._match("=") else TokenType.TAMBAH
        elif ch == "-":
            ttype = TokenType.KURANG_ASSIGN if self._match("=") else TokenType.KURANG
        elif ch == "*":
            if self._match("*"):
                ttype = TokenType.PANGKAT
            elif self._match("="):
                ttype = TokenType.KALI_ASSIGN
            else:
                ttype = TokenType.KALI
        elif ch == "/":
            ttype = TokenType.BAGI_ASSIGN if self._match("=") else TokenType.BAGI
        elif ch == "%":
            ttype = TokenType.MODULO
        elif ch == "=":
            ttype = TokenType.SARUA if self._match("=") else TokenType.ASSIGN
        elif ch == "!":
            ttype = TokenType.TEU_SARUA if self._match("=") else TokenType.UNKNOWN
        elif ch == "<":
            ttype = TokenType.LEUTIK_SARUA if self._match("=") else TokenType.LEUWIH_LEUTIK
        elif ch == ">":
            ttype = TokenType.GEDE_SARUA if self._match("=") else TokenType.LEUWIH_GEDE
        elif ch == "(": ttype = TokenType.LPAREN
        elif ch == ")": ttype = TokenType.RPAREN
        elif ch == "{": ttype = TokenType.LBRACE
        elif ch == "}": ttype = TokenType.RBRACE
        elif ch == "[": ttype = TokenType.LBRACKET
        elif ch == "]": ttype = TokenType.RBRACKET
        elif ch == ":": ttype = TokenType.TITIK_DUA
        elif ch == ",": ttype = TokenType.KOMA
        elif ch == ".": ttype = TokenType.TITIK
        elif ch == ";": ttype = TokenType.TITIK_KOMA
        else:
            raise LexerError(f"Karakter teu dipikawanoh: '{ch}'", ln, cl)

        if ttype == TokenType.UNKNOWN:
            raise LexerError(f"Karakter teu dipikawanoh: '{ch}'", ln, cl)
        self._add(ttype, ch, ln, cl)
