# =============================================================================
# tokens.py — Tipos de token, palabras reservadas y reglas léxicas de TopoRed
# -----------------------------------------------------------------------------
# Este módulo es la "fuente de verdad" del analizador léxico:
#   1. TokenType: las categorías de token que produce el lexer (en inglés,
#      como pide la especificación del proyecto).
#   2. Palabras reservadas agrupadas por subcategoría (ESPECIFICACION.docx).
#   3. Operadores y delimitadores válidos.
#   4. Las expresiones regulares (reglas léxicas) que usa lexer.py.
# =============================================================================

import re
from enum import Enum


class TokenType(Enum):
    """Categorías de token que aparecen en la Token List."""
    KEYWORD = "KEYWORD"            # palabra reservada: crear, router, mbps, donde...
    IDENTIFIER = "IDENTIFIER"      # nombre de dispositivo o red: R1, SW1, campus_norte
    NUMBER_INT = "NUMBER_INT"      # entero sin signo: 100, 1024
    NUMBER_FLOAT = "NUMBER_FLOAT"  # flotante: 1.5, 0.75
    STRING = "STRING"              # cadena entre comillas dobles: "10.0.0.1"
    OPERATOR = "OPERATOR"          # + - * /  == != > < >= <=
    DELIMITER = "DELIMITER"        # { } ( )


# -----------------------------------------------------------------------------
# Palabras reservadas, agrupadas por la función que cumplen en el lenguaje.
# TopoRed NO distingue mayúsculas de minúsculas: CREAR, Crear y crear son la
# misma palabra reservada. Por eso todas se guardan en minúsculas y el lexer
# consulta la tabla con lexema.lower().
# -----------------------------------------------------------------------------
RESERVED_WORDS = {
    "INSTRUCCION": ("crear", "conectar", "eliminar", "modificar", "mostrar"),
    "ESTRUCTURA": ("red", "dispositivo", "dispositivos"),
    "TIPO_EQUIPO": ("router", "switch", "modem", "wifi"),
    "ATRIBUTO": ("ip", "ssid", "password", "ancho_de_banda", "tipo", "nombre"),
    "CONSULTA": ("donde",),
    "UNIDAD": ("kbps", "mbps", "gbps"),
    "OPERADOR_LOGICO": ("y", "o", "no"),
}

# Índice inverso: palabra -> subcategoría (búsqueda O(1) en el lexer)
KEYWORDS = {palabra: categoria
            for categoria, palabras in RESERVED_WORDS.items()
            for palabra in palabras}

# Operadores válidos y su subcategoría
OPERATORS = {
    "+": "ARITMETICO", "-": "ARITMETICO", "*": "ARITMETICO", "/": "ARITMETICO",
    "==": "RELACIONAL", "!=": "RELACIONAL", ">=": "RELACIONAL",
    "<=": "RELACIONAL", ">": "RELACIONAL", "<": "RELACIONAL",
}

# Delimitadores válidos y su función
DELIMITERS = {
    "{": "INICIO_BLOQUE", "}": "FIN_BLOQUE",
    "(": "ABRE_PARENTESIS", ")": "CIERRA_PARENTESIS",
}

# Operadores que el usuario suele escribir por costumbre de otros lenguajes,
# pero que TopoRed no tiene. Se sugiere el operador correcto en el error.
OPERATOR_SUGGESTIONS = {"=": "==", "!": "!="}


# -----------------------------------------------------------------------------
# Reglas léxicas (expresiones regulares)
# -----------------------------------------------------------------------------
# Caracteres que nunca forman parte de un token válido, pero que, pegados a
# letras o dígitos, convierten la palabra completa en un identificador
# inválido (@var, SW$1, AP_Año). Incluye cualquier carácter no ASCII, porque los
# identificadores de TopoRed solo admiten letras sin acento.
ILLEGAL_CHAR = r"[@$%&?~^|`'\\]|[^\x00-\x7F]"
WORD_CHAR = r"[A-Za-z0-9_]"

# Una "palabra" es la secuencia más larga (prefijo más largo) de letras,
# dígitos, '_', '.' y caracteres ilegales. Se reconoce completa y después
# lexer.py la clasifica: entero, flotante, palabra reservada, identificador o
# alguno de los errores. Así '123abc' es UN solo lexema (y un solo error) en
# lugar de partirse en '123' + 'abc'.
WORD_PATTERN = (rf"(?:{WORD_CHAR}|{ILLEGAL_CHAR}|\.(?=[A-Za-z0-9_]))"
                rf"(?:{WORD_CHAR}|{ILLEGAL_CHAR}|\.)*")

# El ORDEN importa: se prueba de arriba hacia abajo y gana la primera regla
# que coincide en la posición actual.
#   - STRING antes que COMMENT no es necesario porque una cadena empieza con
#     comillas; pero STRING debe ir antes que UNTERMINATED_STRING.
#   - Los operadores de 2 caracteres (==, !=, >=, <=) van antes que los de 1.
#   - UNKNOWN es la última regla: cualquier carácter que no coincidió con nada.
TOKEN_RULES = [
    ("NEWLINE",             r"\n"),
    ("WHITESPACE",          r"[ \t\r\f\v]+"),
    ("COMMENT",             r"\#[^\n]*"),
    ("STRING",              r'"[^"\n]*"'),
    ("UNTERMINATED_STRING", r'"[^"\n]*'),
    ("WORD",                WORD_PATTERN),
    ("OPERATOR",            r"==|!=|>=|<=|[<>+\-*/]"),
    ("INVALID_OPERATOR",    r"[=!]"),
    ("DELIMITER",           r"[{}()]"),
    ("UNKNOWN",             r"."),
]

# Expresión maestra: une todas las reglas en una sola regex con grupos con
# nombre. m.lastgroup indica qué regla coincidió.
MASTER_REGEX = re.compile("|".join(f"(?P<{nombre}>{patron})"
                                   for nombre, patron in TOKEN_RULES))

# Patrones para clasificar una WORD (se aplican con fullmatch)
INT_REGEX = re.compile(r"[0-9]+")
FLOAT_REGEX = re.compile(r"[0-9]+\.[0-9]+")
IDENTIFIER_REGEX = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
NUMBER_LIKE_REGEX = re.compile(r"[0-9.]*[0-9][0-9.]*")        # solo dígitos y puntos
IP_LIKE_REGEX = re.compile(r"[0-9]{1,3}(?:\.[0-9]{1,3}){3}")  # 10.0.0.1 sin comillas
NUMBER_WITH_UNIT_REGEX = re.compile(r"([0-9]+(?:\.[0-9]+)?)(kbps|mbps|gbps)",
                                    re.IGNORECASE)            # 100mbps sin espacio
ILLEGAL_CHAR_REGEX = re.compile(ILLEGAL_CHAR)
