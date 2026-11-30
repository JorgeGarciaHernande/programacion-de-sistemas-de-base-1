# =============================================================================
# lexer.py — Lógica central del analizador léxico de TopoRed
# -----------------------------------------------------------------------------
# Recorre el texto fuente con la expresión maestra de tokens.py. En cada
# posición gana la primera regla que coincide; las palabras se reconocen
# completas (prefijo más largo) y después se clasifican.
#
# Si encuentra un error, lo reporta con línea y columna y CONTINÚA con el
# resto del programa, para mostrar todos los errores en una sola pasada.
# =============================================================================

from dataclasses import dataclass

from errors import ErrorReporter, LexicalError, IdentifierProblem
from tokens import (
    TokenType, KEYWORDS, OPERATORS, DELIMITERS, OPERATOR_SUGGESTIONS,
    MASTER_REGEX, INT_REGEX, FLOAT_REGEX, IDENTIFIER_REGEX, NUMBER_LIKE_REGEX,
    IP_LIKE_REGEX, NUMBER_WITH_UNIT_REGEX, ILLEGAL_CHAR_REGEX,
)


@dataclass
class Token:
    """Unidad léxica reconocida."""
    index: int          # número consecutivo en la Token List (desde 1)
    type: TokenType
    value: str          # lexema tal como lo escribió el usuario
    line: int
    column: int
    category: str = ""  # subcategoría: INSTRUCCION, UNIDAD, RELACIONAL...

    def __str__(self) -> str:
        # Formato de la especificación:  1: (KEYWORD, "crear")
        return f'{self.index}: ({self.type.value}, "{self.value}")'


class Lexer:
    """Convierte un programa TopoRed en una lista de tokens y de errores."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: list[Token] = []
        self.reporter = ErrorReporter()

    # -------------------------------------------------------------------------
    def tokenize(self) -> tuple[list[Token], list[LexicalError]]:
        line, line_start = 1, 0

        for match in MASTER_REGEX.finditer(self.source):
            kind, lexeme = match.lastgroup, match.group()
            column = match.start() - line_start + 1

            if kind == "NEWLINE":
                line, line_start = line + 1, match.end()
            elif kind in ("WHITESPACE", "COMMENT"):
                pass                                   # se descartan
            elif kind == "STRING":
                self._add(TokenType.STRING, lexeme[1:-1], line, column, "CADENA")
            elif kind == "UNTERMINATED_STRING":
                self.reporter.unterminated_string(lexeme, line, column)
            elif kind == "WORD":
                self._classify_word(lexeme, line, column)
            elif kind == "OPERATOR":
                self._add(TokenType.OPERATOR, lexeme, line, column, OPERATORS[lexeme])
            elif kind == "INVALID_OPERATOR":
                self.reporter.invalid_operator(lexeme, line, column,
                                               OPERATOR_SUGGESTIONS[lexeme])
            elif kind == "DELIMITER":
                self._add(TokenType.DELIMITER, lexeme, line, column, DELIMITERS[lexeme])
            else:                                      # UNKNOWN
                self.reporter.unknown_symbol(lexeme, line, column)

        return self.tokens, self.reporter.errors

    # -------------------------------------------------------------------------
    def _classify_word(self, word: str, line: int, column: int) -> None:
        """Decide qué es una palabra reconocida completa.

        Orden de las preguntas:
          1. ¿Es un número válido (entero o flotante)?
          2. ¿Es un identificador válido? Entonces, ¿es palabra reservada?
          3. Si no es nada de lo anterior, ¿qué error es?
        """
        if INT_REGEX.fullmatch(word):
            self._add(TokenType.NUMBER_INT, word, line, column, "ENTERO")
            return
        if FLOAT_REGEX.fullmatch(word):
            self._add(TokenType.NUMBER_FLOAT, word, line, column, "FLOTANTE")
            return
        if IDENTIFIER_REGEX.fullmatch(word):
            # TopoRed no distingue mayúsculas: se consulta en minúsculas
            category = KEYWORDS.get(word.lower())
            if category:
                self._add(TokenType.KEYWORD, word, line, column, category)
            else:
                self._add(TokenType.IDENTIFIER, word, line, column, "NOMBRE_USUARIO")
            return
        self._classify_word_error(word, line, column)

    def _classify_word_error(self, word: str, line: int, column: int) -> None:
        """Elige el error más útil para una palabra que no es válida."""
        rep = self.reporter

        # Solo dígitos y puntos: 1.2.3, 100., .5, 10.0.0.1
        if NUMBER_LIKE_REGEX.fullmatch(word):
            rep.malformed_number(word, line, column,
                                 looks_like_ip=bool(IP_LIKE_REGEX.fullmatch(word)))
            return

        illegal = ILLEGAL_CHAR_REGEX.search(word)
        has_word_char = any(c.isascii() and (c.isalnum() or c == "_") for c in word)

        # Solo símbolos ilegales, sin letras ni dígitos: '$', '&', '@@'
        if not has_word_char:
            for offset, symbol in enumerate(word):
                rep.unknown_symbol(symbol, line, column + offset)
            return

        # Empieza con dígito: 123abc, 1R, 100mbps (este último sugiere '100 mbps')
        if word[0].isdigit():
            unit = NUMBER_WITH_UNIT_REGEX.fullmatch(word)
            suggestion = f"{unit.group(1)} {unit.group(2)}" if unit else ""
            rep.invalid_identifier(word, line, column,
                                   IdentifierProblem.STARTS_WITH_DIGIT,
                                   suggestion=suggestion)
            return

        # Contiene un carácter no permitido: @var, SW$1, AP_Año
        if illegal:
            rep.invalid_identifier(word, line, column,
                                   IdentifierProblem.ILLEGAL_CHARACTER,
                                   char=illegal.group())
            return

        # Empieza con '_': _pc1
        if word[0] == "_":
            rep.invalid_identifier(word, line, column,
                                   IdentifierProblem.STARTS_WITH_UNDERSCORE)
            return

        # Contiene un punto: pc.recepcion
        rep.invalid_identifier(word, line, column,
                               IdentifierProblem.ILLEGAL_CHARACTER, char=".")

    # -------------------------------------------------------------------------
    def _add(self, token_type: TokenType, value: str, line: int, column: int,
             category: str) -> None:
        self.tokens.append(Token(len(self.tokens) + 1, token_type, value,
                                 line, column, category))
