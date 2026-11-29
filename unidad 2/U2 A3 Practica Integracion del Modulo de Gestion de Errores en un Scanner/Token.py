from dataclasses import dataclass
from typing import Any, Optional
from TokenTypes import TokenType

# =============================================================================
# Catálogos de clasificación (U2 A2)
# Se definen una sola vez y los reutilizan todos los métodos auxiliares,
# para no repetir las mismas listas en cada validador.
# =============================================================================

# --- Operadores ---
OPERADORES_ARITMETICOS = frozenset({
    TokenType.SUMA,  # +
    TokenType.RESTA,  # -
    TokenType.MULTIPLICACION,  # *
    TokenType.DIVISION,  # /
    TokenType.MODULO,  # %
})

OPERADORES_COMPARACION = frozenset({
    TokenType.IGUAL,  # ==
    TokenType.DIFERENTE,  # !=
    TokenType.MENOR,  # <
    TokenType.MAYOR,  # >
    TokenType.MENOR_IGUAL,  # <=
    TokenType.MAYOR_IGUAL,  # >=
})

OPERADORES_LOGICOS = frozenset({
    TokenType.AND,  # y
    TokenType.OR,  # o
    TokenType.NOT,  # !
})

OPERADORES_DOBLE_CARACTER = frozenset({
    TokenType.IGUAL,
    TokenType.DIFERENTE,
    TokenType.MENOR_IGUAL,
    TokenType.MAYOR_IGUAL,
})

# --- Delimitadores y agrupación ---
DELIMITADORES = frozenset({
    TokenType.COMA,  # ,
    TokenType.PUNTO,  # .
    TokenType.PUNTO_COMA,  # ;
    TokenType.DOS_PUNTOS,  # :
})

# Cada símbolo de apertura con su símbolo de cierre
PARES_AGRUPACION = {
    TokenType.PAREN_IZQ: TokenType.PAREN_DER,  # ( )
    TokenType.LLAVE_IZQ: TokenType.LLAVE_DER,  # { }
    TokenType.CORCHETE_IZQ: TokenType.CORCHETE_DER,  # [ ]
}
AGRUPACION_APERTURA = frozenset(PARES_AGRUPACION.keys())
AGRUPACION_CIERRE = frozenset(PARES_AGRUPACION.values())

# --- Palabras clave de cierre ---
# TokenType de cierre -> lexema exacto
PALABRAS_CIERRE = {
    TokenType.FIN_SI: "fin_si",
    TokenType.FIN_MIENTRAS: "fin_mientras",
    TokenType.FIN_PARA: "fin_para",
    TokenType.FIN_REPETIR: "fin_repetir",
}

# TokenType de cierre -> estructura de control que cierra
CIERRE_DE_ESTRUCTURA = {
    TokenType.FIN_SI: TokenType.SI,
    TokenType.FIN_MIENTRAS: TokenType.MIENTRAS,
    TokenType.FIN_PARA: TokenType.PARA,
    TokenType.FIN_REPETIR: TokenType.REPETIR,
}
ESTRUCTURAS_APERTURA = frozenset(CIERRE_DE_ESTRUCTURA.values())


@dataclass
class Token:
    type: TokenType
    value: Any
    linea: int
    columna: int = 1
    posicion: int = 0

    def __str__(self) -> str:
        return f"Token({self.type}, {repr(self.value)}, linea={self.linea}, col={self.columna})"

    def __repr__(self) -> str:
        return (f"Token(type={self.type}, value={self.value!r}, "
                f"linea={self.linea}, columna={self.columna}, "
                f"posicion={self.posicion})")

    def __eq__(self, other) -> bool:
        if not isinstance(other, Token):
            return False
        return self.type == other.type and self.value == other.value

    # -------------------------------------------------------------------------
    # Métodos base (sesión del 9 de septiembre)
    # -------------------------------------------------------------------------

    #token.is_type(TokenType.NUMERO)
    def is_type(self, token_type: TokenType) -> bool:
        return self.type == token_type

    #token.has_value("avanzar")
    def has_value(self, expected_value: Any) -> bool:
        return self.value == expected_value

    #token.matches(TokenType.NUMERO,100)
    def matches(self, token_type: TokenType, value: Any = None) -> bool:
        if value is None:
            return self.is_type(token_type)
        return self.is_type(token_type) and self.has_value(value)

    # Métodos específicos para tipos comunes
    def is_sentence(self) -> bool:
        return self.is_type(TokenType.SENTENCIA)

    def is_numeric(self) -> bool:
        return self.is_type(TokenType.NUMERO)

    def is_identifier(self) -> bool:
        return self.is_type(TokenType.ID)

    def is_string(self) -> bool:
        return self.is_type(TokenType.CADENA)

    def is_boolean(self) -> bool:
        return self.is_type(TokenType.BOOLEANO)

    def is_keyword(self) -> bool:
        return self.type in [
            TokenType.SI,
            TokenType.ENTONCES,
            TokenType.SINO,
            TokenType.FIN_SI,
            TokenType.MIENTRAS,
            TokenType.FIN_MIENTRAS,
            TokenType.PARA,
            TokenType.FIN_PARA,
            TokenType.REPETIR,
            TokenType.FIN_REPETIR,
            TokenType.FUNCION,
        ]

    # -------------------------------------------------------------------------
    # Métodos base (sesión del 10 de septiembre)
    # -------------------------------------------------------------------------

    def is_color(self) -> bool:
        return self.is_type(TokenType.COLOR)

    def is_direction(self) -> bool:
        return self.is_type(TokenType.DIRECCION)

    def is_eof(self) -> bool:
        return self.is_type(TokenType.EOF)

    def is_comment(self) -> bool:
        return self.is_type(TokenType.COMENTARIO)

    # Métodos adicionales para estructuras de control específicas
    def is_if(self) -> bool:
        return self.matches(TokenType.SI, "si")

    def is_else(self) -> bool:
        return self.matches(TokenType.SINO, "sino")

    def is_while(self) -> bool:
        return self.matches(TokenType.MIENTRAS, "mientras")

    def is_for(self) -> bool:
        return self.matches(TokenType.PARA, "para")

    def is_repeat(self) -> bool:
        return self.matches(TokenType.REPETIR, "repetir")

    # =========================================================================
    # U2 A2 - 1) OPERADORES
    # =========================================================================

    def is_arithmetic_operator(self) -> bool:
        """+  -  *  /  %   (la asignación '=' ya no se cuenta como aritmético)"""
        return self.type in OPERADORES_ARITMETICOS

    def is_comparison_operator(self) -> bool:
        """==  !=  <  >  <=  >="""
        return self.type in OPERADORES_COMPARACION

    def is_logical_operator(self) -> bool:
        """y  o  !"""
        return self.type in OPERADORES_LOGICOS

    def is_assignment(self) -> bool:
        """="""
        return self.is_type(TokenType.ASIGNACION)

    def is_operator(self) -> bool:
        """Cualquier operador: aritmético, de comparación, lógico o asignación."""
        return (self.is_arithmetic_operator()
                or self.is_comparison_operator()
                or self.is_logical_operator()
                or self.is_assignment())

    def is_double_char_operator(self) -> bool:
        """Operadores formados por dos caracteres: ==  !=  <=  >="""
        return self.type in OPERADORES_DOBLE_CARACTER

    # Validadores individuales de los operadores lógicos
    def is_and(self) -> bool:
        return self.matches(TokenType.AND, "y")

    def is_or(self) -> bool:
        return self.matches(TokenType.OR, "o")

    def is_not(self) -> bool:
        # Acepta el símbolo '!' y la palabra 'no' (definida en clase)
        return self.is_type(TokenType.NOT) and self.value in ("!", "no")

    def operator_category(self) -> Optional[str]:
        """Clasifica el operador; devuelve None si el token no es operador."""
        if self.is_arithmetic_operator():
            return "aritmetico"
        if self.is_comparison_operator():
            return "comparacion"
        if self.is_logical_operator():
            return "logico"
        if self.is_assignment():
            return "asignacion"
        return None

    # =========================================================================
    # U2 A2 - 2) SÍMBOLOS DELIMITADORES Y DE AGRUPACIÓN
    # =========================================================================

    def is_delimiter(self) -> bool:
        """,  .  ;  :"""
        return self.type in DELIMITADORES

    def is_grouping(self) -> bool:
        """(  )  {  }  [  ]"""
        return self.is_opening_grouping() or self.is_closing_grouping()

    def is_opening_grouping(self) -> bool:
        """(  {  ["""
        return self.type in AGRUPACION_APERTURA

    def is_closing_grouping(self) -> bool:
        """)  }  ]"""
        return self.type in AGRUPACION_CIERRE

    def is_parenthesis(self) -> bool:
        return self.type in (TokenType.PAREN_IZQ, TokenType.PAREN_DER)

    def is_brace(self) -> bool:
        return self.type in (TokenType.LLAVE_IZQ, TokenType.LLAVE_DER)

    def is_bracket(self) -> bool:
        return self.type in (TokenType.CORCHETE_IZQ, TokenType.CORCHETE_DER)

    def closes_grouping(self, apertura: "Token") -> bool:
        """True si este token cierra el símbolo de apertura dado. Ej: ')' cierra '('."""
        return PARES_AGRUPACION.get(apertura.type) == self.type

    def symbol_category(self) -> Optional[str]:
        """Clasifica el símbolo; devuelve None si no es delimitador ni agrupación."""
        if self.is_delimiter():
            return "delimitador"
        if self.is_opening_grouping():
            return "agrupacion_apertura"
        if self.is_closing_grouping():
            return "agrupacion_cierre"
        return None

    # =========================================================================
    # U2 A2 - 3) PALABRAS CLAVE DE CIERRE
    # =========================================================================

    def is_end_if(self) -> bool:
        return self.matches(TokenType.FIN_SI, "fin_si")

    def is_end_while(self) -> bool:
        return self.matches(TokenType.FIN_MIENTRAS, "fin_mientras")

    def is_end_for(self) -> bool:
        return self.matches(TokenType.FIN_PARA, "fin_para")

    def is_end_repeat(self) -> bool:
        return self.matches(TokenType.FIN_REPETIR, "fin_repetir")

    def is_closing_keyword(self) -> bool:
        """fin_si, fin_mientras, fin_para o fin_repetir (tipo y lexema correctos)."""
        return (self.is_end_if()
                or self.is_end_while()
                or self.is_end_for()
                or self.is_end_repeat())

    def is_opening_structure(self) -> bool:
        """si, mientras, para o repetir."""
        return self.type in ESTRUCTURAS_APERTURA

    def closed_structure(self) -> Optional[TokenType]:
        """Estructura que cierra este token. Ej: FIN_SI -> SI. None si no es cierre."""
        return CIERRE_DE_ESTRUCTURA.get(self.type)

    def closes_structure(self, apertura: "Token") -> bool:
        """True si este token cierra la estructura dada. Ej: fin_para cierra para."""
        return self.is_closing_keyword() and self.closed_structure() == apertura.type

    # =========================================================================
    # Clasificación general
    # =========================================================================

    def category(self) -> str:
        """Categoría léxica del token, usando los métodos auxiliares anteriores."""
        operador = self.operator_category()
        if operador:
            return f"operador_{operador}"
        simbolo = self.symbol_category()
        if simbolo:
            return simbolo
        if self.is_closing_keyword():
            return "palabra_cierre"
        if self.is_keyword():
            return "palabra_clave"
        return self.type.name.lower()
