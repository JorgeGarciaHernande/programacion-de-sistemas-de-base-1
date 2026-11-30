# =============================================================================
# errors.py — Manejo y reporte de errores léxicos de TopoRed
# -----------------------------------------------------------------------------
# Cada error guarda su tipo, la línea y columna donde empieza el lexema
# problemático y una descripción clara en español. El ErrorReporter acumula
# los errores para que el lexer NO se detenga en el primero: reporta y sigue.
#
# Todos los textos de los mensajes están en este archivo, para poder
# cambiarlos sin tocar la lógica del lexer.
#
# Formato de cada línea de la Error List (según la especificación):
#   Line <línea>, Column <columna>: <descripción>
# =============================================================================

from dataclasses import dataclass
from enum import Enum


class ErrorType(Enum):
    """Tipos de error léxico con un código para identificarlos."""
    UNKNOWN_SYMBOL = "L001"       # símbolo que no pertenece al lenguaje: $ ; ,
    INVALID_IDENTIFIER = "L002"   # 123abc, @var, SW$1, _pc1
    MALFORMED_NUMBER = "L003"     # 1.2.3, 100., .5
    UNTERMINATED_STRING = "L004"  # "10.0.0.1   (sin comilla de cierre)
    INVALID_OPERATOR = "L005"     # = o ! sueltos


class IdentifierProblem(Enum):
    """Motivo por el que un identificador es inválido."""
    STARTS_WITH_DIGIT = "empieza con dígito"
    ILLEGAL_CHARACTER = "carácter no permitido"
    STARTS_WITH_UNDERSCORE = "empieza con guion bajo"


@dataclass
class LexicalError:
    """Un error léxico con su ubicación exacta (línea y columna desde 1)."""
    type: ErrorType
    line: int
    column: int
    lexeme: str
    message: str

    def __str__(self) -> str:
        return f"Line {self.line}, Column {self.column}: {self.message}"


class ErrorReporter:
    """Acumula los errores léxicos encontrados durante el análisis."""

    def __init__(self) -> None:
        self.errors: list[LexicalError] = []

    # --- Un método por tipo de error, cada uno con su mensaje descriptivo ---

    def unknown_symbol(self, symbol: str, line: int, column: int) -> None:
        self._add(ErrorType.UNKNOWN_SYMBOL, line, column, symbol,
                  f"Símbolo desconocido '{symbol}' detectado.")

    def invalid_identifier(self, lexeme: str, line: int, column: int,
                           problem: IdentifierProblem, char: str = "",
                           suggestion: str = "") -> None:
        if problem is IdentifierProblem.STARTS_WITH_DIGIT:
            reason = "un identificador no puede empezar con un dígito"
        elif problem is IdentifierProblem.ILLEGAL_CHARACTER:
            reason = f"el carácter '{char}' no está permitido en identificadores"
        else:
            reason = "un identificador debe empezar con una letra"
        if suggestion:
            reason += f" (¿quisiste decir '{suggestion}', con espacio?)"
        self._add(ErrorType.INVALID_IDENTIFIER, line, column, lexeme,
                  f"Identificador inválido '{lexeme}': {reason}.")

    def malformed_number(self, lexeme: str, line: int, column: int,
                         looks_like_ip: bool = False) -> None:
        if looks_like_ip:
            detail = f'las direcciones IP se escriben como cadena, por ejemplo "{lexeme}"'
        else:
            detail = ("un número son dígitos, opcionalmente seguidos de '.' "
                      "y más dígitos (por ejemplo 100 o 1.5)")
        self._add(ErrorType.MALFORMED_NUMBER, line, column, lexeme,
                  f"Número mal formado '{lexeme}': {detail}.")

    def unterminated_string(self, lexeme: str, line: int, column: int) -> None:
        self._add(ErrorType.UNTERMINATED_STRING, line, column, lexeme,
                  f"Cadena sin cerrar '{lexeme}': falta la comilla de cierre "
                  f"(\") antes del fin de línea.")

    def invalid_operator(self, operator: str, line: int, column: int,
                         suggestion: str) -> None:
        self._add(ErrorType.INVALID_OPERATOR, line, column, operator,
                  f"Operador inválido '{operator}': TopoRed no tiene el operador "
                  f"'{operator}', ¿quisiste decir '{suggestion}'?")

    # --- Utilidades ---

    def _add(self, error_type: ErrorType, line: int, column: int,
             lexeme: str, message: str) -> None:
        self.errors.append(LexicalError(error_type, line, column, lexeme, message))

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)

    def format(self) -> str:
        """Devuelve la Error List lista para imprimir."""
        if not self.errors:
            return "No se encontraron errores léxicos."
        return "\n".join(["Error List:"] + [str(e) for e in self.errors])
