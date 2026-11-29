from enum import Enum, auto

# =============================================================================
# Catálogo de tipos de token
# U2 A2: Extensión de validadores léxicos (base: sesiones de septiembre)
#
# Verificación de la práctica:
#   - Operadores aritméticos (+ - * / %), de comparación (== != < > <= >=)
#     y lógicos (y o !) tienen cada uno su TokenType.
#   - Delimitadores ( , . ; : ) y agrupación ( () {} [] ) tienen cada uno
#     su TokenType.
#   - Palabras clave de cierre: fin_si, fin_mientras, fin_para, fin_repetir
#     están registradas (FIN_SI, FIN_MIENTRAS, FIN_PARA, FIN_REPETIR) y
#     vinculadas a su lexema en el diccionario `keywords` de Scanner.py.
# =============================================================================


class TokenType(Enum):
    # Instrucciones de Turtle
    SENTENCIA = auto()

    # Tipos de datos primitivos
    NUMERO = auto()
    CADENA = auto()
    BOOLEANO = auto()

    # Delimitadores
    COMA = auto()  # ,
    DOS_PUNTOS = auto()  # :
    PUNTO = auto()  # .
    PUNTO_COMA = auto()  # ;

    # Operadores aritméticos
    SUMA = auto()  # +
    RESTA = auto()  # -
    MULTIPLICACION = auto()  # *
    DIVISION = auto()  # /
    MODULO = auto()  # %
    ASIGNACION = auto()  # =

    # Operadores de comparación
    IGUAL = auto()  # ==
    DIFERENTE = auto()  # !=
    MENOR = auto()  # <
    MAYOR = auto()  # >
    MENOR_IGUAL = auto()  # <=
    MAYOR_IGUAL = auto()  # >=

    # Operadores lógicos
    AND = auto()  # y
    OR = auto()  # o
    NOT = auto()  # !  (también la palabra "no")

    # Estructuras de control (apertura y su palabra clave de cierre)
    SI = auto()
    ENTONCES = auto()
    SINO = auto()
    FIN_SI = auto()  # fin_si
    MIENTRAS = auto()
    FIN_MIENTRAS = auto()  # fin_mientras
    PARA = auto()
    FIN_PARA = auto()  # fin_para
    REPETIR = auto()
    FIN_REPETIR = auto()  # fin_repetir

    # Símbolos de agrupación
    LLAVE_IZQ = auto()  # {
    LLAVE_DER = auto()  # }
    CORCHETE_IZQ = auto()  # [
    CORCHETE_DER = auto()  # ]
    PAREN_IZQ = auto()  # (
    PAREN_DER = auto()  # )

    # Identificadores y funciones
    ID = auto()
    FUNCION = auto()

    # Literales especiales
    COLOR = auto()
    DIRECCION = auto()

    # Especiales
    COMENTARIO = auto()
    NUEVA_LINEA = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()

    # Tokens adicionales
    PREGUNTA = auto()
    AMPERSAND = auto()
