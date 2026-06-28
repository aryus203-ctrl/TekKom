#!/usr/bin/env python3
# ============================================================
#  KOMPILER MINI BAHASA SUNDA - Entry Point
#  Penggunaan:
#    python compiler.py program.sunda           # compile & run
#    python compiler.py program.sunda --tokens  # tampilkan tokens
#    python compiler.py program.sunda --ast     # tampilkan AST
#    python compiler.py program.sunda --py      # tampilkan kode Python
#    python compiler.py program.sunda --opt     # tampilkan log optimasi
# ============================================================

import sys, os
from lexer     import Lexer,    LexerError
from parser    import Parser,   ParseError
from semantic  import SemanticAnalyzer
from optimizer import Optimizer
from codegen   import CodeGenerator

# ─── Built-in Bahasa Sunda (dipetakan ke Python) ────────────
BUILTINS_SUNDA = {
    'rentang' : range,
    'panjang' : len,
    'str'     : str,
    'int'     : int,
    'float'   : float,
    'input'   : input,
    'print'   : print,
    '__builtins__': __builtins__,
}

# ─── Warna Terminal ─────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

def banner():
    print(f"""{C.CYAN}{C.BOLD}
╔══════════════════════════════════════════╗
║    KOMPILER MINI BAHASA SUNDA  v1.0      ║
║    Kompiler Bahasa Daérah → Python       ║
╚══════════════════════════════════════════╝
{C.RESET}""")

def ph(label): print(f"\n{C.BLUE}▶ {label}{C.RESET}")
def ok(msg):   print(f"  {C.GREEN}✔ {msg}{C.RESET}")
def err(msg):  print(f"  {C.RED}✖ {msg}{C.RESET}")
def warn(msg): print(f"  {C.YELLOW}⚠ {msg}{C.RESET}")

# ─── Printer AST ────────────────────────────────────────────
def print_ast(node, prefix=""):
    name  = type(node).__name__
    extra = ""
    if hasattr(node, "name"):     extra = f" ({node.name!r})"
    elif hasattr(node, "value"):  extra = f" = {node.value!r}"
    elif hasattr(node, "operator"): extra = f" [{node.operator}]"
    print(f"{prefix}{C.CYAN}{name}{C.RESET}{extra}")
    for k, v in vars(node).items():
        if k in ("line","col"): continue
        if isinstance(v, list):
            if v:
                print(f"{prefix}  {C.YELLOW}{k}{C.RESET}:")
                for item in v:
                    if hasattr(item, "__dict__"): print_ast(item, prefix+"    ")
                    elif isinstance(item, tuple):
                        for sub in item:
                            if hasattr(sub, "__dict__"): print_ast(sub, prefix+"    ")
        elif hasattr(v, "__dict__"):
            print(f"{prefix}  {C.YELLOW}{k}{C.RESET}:")
            print_ast(v, prefix+"    ")

# ─── Pipeline Utama ─────────────────────────────────────────
def compile_file(source: str, flags: set) -> str | None:

    # ── FASE 1: LEXER ──
    ph("Fase 1 · Lexer / Scanner")
    try:
        tokens = Lexer(source).tokenize()
        ok(f"{len(tokens)} token dihasilkeun")
    except LexerError as e:
        err(str(e)); return None

    if "--tokens" in flags:
        print()
        for t in tokens: print(f"    {t}")

    # ── FASE 2: PARSER ──
    ph("Fase 2 · Parser → AST")
    try:
        program = Parser(tokens).parse()
        ok(f"{len(program.statements)} pernyataan di-parse")
    except ParseError as e:
        err(str(e)); return None

    if "--ast" in flags:
        print()
        print_ast(program, "  ")

    # ── FASE 3: ANALISIS SEMANTIK ──
    ph("Fase 3 · Analisis Semantik")
    analyzer = SemanticAnalyzer()
    passed   = analyzer.analyze(program)
    for w in analyzer.warnings: warn(w)
    if not passed:
        for e in analyzer.errors: err(e)
        return None
    ok("Teu aya kasalahan semantik")

    # ── FASE 4: OPTIMASI ──
    ph("Fase 4 · Optimasi Kode")
    optimizer = Optimizer()
    optimized = optimizer.optimize(program)
    if optimizer.optimizations:
        if "--opt" in flags:
            for o in optimizer.optimizations: ok(o)
        else:
            ok(f"{len(optimizer.optimizations)} optimasi diterapkeun")
    else:
        ok("Teu aya optimasi tambahan")

    # ── FASE 5: CODE GENERATION ──
    ph("Fase 5 · Generasi Kode Python")
    py_code = CodeGenerator().generate(optimized)
    ok("Kode Python dihasilkeun")

    if "--py" in flags:
        print()
        for i, line in enumerate(py_code.splitlines(), 1):
            print(f"  {C.YELLOW}{i:3d}{C.RESET}  {line}")

    return py_code

# ─── Main ───────────────────────────────────────────────────
def main():
    banner()

    flags = set(sys.argv[2:])

    if len(sys.argv) < 2:
        # Mode interaktif
        print(f"{C.CYAN}Mode interaktif — ketik kode Bahasa Sunda.")
        print(f"Akhiri dengan dua baris kosong.{C.RESET}\n")
        lines, empty = [], 0
        while empty < 2:
            try:
                line = input()
                lines.append(line)
                empty = empty + 1 if line == "" else 0
            except EOFError:
                break
        source   = "\n".join(lines)
        out_base = "output"
    else:
        filepath = sys.argv[1]
        if not os.path.exists(filepath):
            print(f"{C.RED}File '{filepath}' teu kapendak.{C.RESET}")
            sys.exit(1)
        with open(filepath, encoding="utf-8") as f:
            source = f.read()
        print(f"{C.BOLD}File:{C.RESET} {filepath}")
        out_base = filepath.replace(".sunda", "")

    py_code = compile_file(source, flags)
    if py_code is None:
        print(f"\n{C.RED}{C.BOLD}✖ Kompilasi gagal.{C.RESET}")
        sys.exit(1)

    # Simpan file Python hasil kompilasi
    out_path = out_base + "_hasil.py"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(py_code)

    print(f"\n{C.GREEN}{C.BOLD}✔ Kompilasi suksés!{C.RESET}")
    print(f"  Kode Python disimpen di: {C.CYAN}{out_path}{C.RESET}")

    if "--no-run" not in flags:
        print(f"\n{'─'*50}")
        print(f"{C.BOLD}Output Program:{C.RESET}")
        print(f"{'─'*50}")
        try:
            exec(compile(py_code, out_path, "exec"), dict(BUILTINS_SUNDA))
        except Exception as e:
            print(f"\n{C.RED}Runtime error: {e}{C.RESET}")
            sys.exit(1)
        print(f"{'─'*50}")

if __name__ == "__main__":
    main()
