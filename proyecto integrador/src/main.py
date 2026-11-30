# =============================================================================
# main.py — Punto de entrada del analizador léxico de TopoRed
# -----------------------------------------------------------------------------
# Uso (desde la carpeta "proyecto integrador"):
#   python src/main.py <archivo.topo>                 Token List y Error List
#   python src/main.py <archivo.topo> --detalle       agrega línea:columna y
#                                                     subcategoría de cada token
#   python src/main.py <archivo.topo> -o salida.txt   además guarda la salida
#
# Código de salida: 0 si no hay errores léxicos, 1 si los hay, 2 si no se pudo
# leer el archivo.
# =============================================================================

import argparse
import sys
from pathlib import Path

from lexer import Lexer, Token


def format_token(token: Token, detail: bool) -> str:
    """Una línea de la Token List."""
    if not detail:
        return str(token)
    return (f"{str(token):<34} línea {token.line:>3}, col {token.column:>3}"
            f"  [{token.category}]")


def build_report(source_path: str, detail: bool = False) -> tuple[str, bool]:
    """Analiza el archivo y devuelve (texto del reporte, hubo_errores)."""
    source = Path(source_path).read_text(encoding="utf-8")
    lexer = Lexer(source)
    tokens, errors = lexer.tokenize()

    lines = ["Token List:"]
    lines += [format_token(t, detail) for t in tokens] or ["(sin tokens)"]
    lines.append("")
    lines.append(lexer.reporter.format())      # Error List o "sin errores"
    return "\n".join(lines), bool(errors)


def main() -> int:
    # En Windows la consola puede no usar UTF-8 (acentos en cadenas o errores)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        prog="python src/main.py",
        description="Analizador léxico de TopoRed (topologías de red).")
    parser.add_argument("archivo", help="programa TopoRed a analizar (.topo)")
    parser.add_argument("-d", "--detalle", action="store_true",
                        help="mostrar línea, columna y subcategoría de cada token")
    parser.add_argument("-o", "--salida", metavar="ARCHIVO.txt",
                        help="guardar también la salida en un archivo de texto")
    args = parser.parse_args()

    try:
        report, has_errors = build_report(args.archivo, args.detalle)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"No se pudo leer '{args.archivo}': {exc}", file=sys.stderr)
        return 2

    print(report)

    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(
            f"Entrada: {Path(args.archivo).as_posix()}\n\n{report}\n",
            encoding="utf-8")
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
