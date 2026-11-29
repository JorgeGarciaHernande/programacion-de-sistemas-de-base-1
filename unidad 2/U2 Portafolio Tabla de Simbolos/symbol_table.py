from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from TokenTypes import TokenType
from Token import Token
from error_handler import ErrorHandler
from error_types import ERRORES_SEMANTICOS

# =============================================================================
# Tabla de símbolos
# Sesiones del 29 y 30 de septiembre, 1 y 5 de octubre
# («Incorporación a una tabla de símbolos.pptx»).
#
# 1) TablaSimbolos: traducción a Python del pseudocódigo de las líneas 1 a 83
#    (tabla hash de 101 posiciones con colisiones resueltas por encadenamiento,
#    con crear / buscar / insertar / imprimir).
# 2) Tipo transitorio indefinido (diapositiva 15) y declaración implícita en
#    la primera asignación (diapositiva 14).
# 3) ComprobadorTipos: comprobaciones semánticas de tipos que consultan la
#    tabla (sesión del 5 de octubre).
# 4) PilaAmbitos: capa aparte para ámbitos (sesión del 5 de octubre). No cambia
#    el comportamiento de TablaSimbolos; solo apila varias tablas.
#
# Cada cambio respecto al pseudocódigo lleva un comentario «Ajuste:» o
# «Extensión:» que explica por qué.
# =============================================================================

# Líneas 13-14: tamaño fijo de la tabla
TAMANO_TABLA = 101

# Línea 9: tipo_dato es un carácter. 'e' = entero, 'c' = cadena
TIPO_ENTERO = 'e'
TIPO_CADENA = 'c'
# Extensión: 'f' (real) no está en el pseudocódigo, pero hace falta para la
# conversión implícita x + 3.14 de la sesión del 5 de octubre.
TIPO_REAL = 'f'
# Extensión (diapositiva 15): marcador de tipo transitorio indefinido. El
# pseudocódigo solo contempla 'e' y 'c'.
TIPO_INDEFINIDO = 'i'

TIPOS_VALIDOS = (TIPO_ENTERO, TIPO_CADENA, TIPO_REAL, TIPO_INDEFINIDO)
TIPOS_NUMERICOS = (TIPO_ENTERO, TIPO_REAL)

NOMBRE_TIPO = {
    TIPO_ENTERO: "ENTERO",
    TIPO_CADENA: "CADENA",
    TIPO_REAL: "REAL",
    TIPO_INDEFINIDO: "INDEFINIDO",
}


# -----------------------------------------------------------------------------
# Líneas 1-5: unión TipoValor
# En Python no hay uniones: es una clase con un campo por tipo y solo se llena
# el que corresponde a tipo_dato (igual que en la unión, solo uno tiene sentido).
# -----------------------------------------------------------------------------
@dataclass
class TipoValor:
    valor_entero: Optional[int] = None
    valor_cadena: Optional[str] = None
    valor_real: Optional[float] = None   # Extensión: tipo 'f'


# -----------------------------------------------------------------------------
# Líneas 6-12: estructura simbolo
# -----------------------------------------------------------------------------
@dataclass
class Simbolo:
    nombre: str
    tipo_dato: str
    valor: TipoValor = field(default_factory=TipoValor)
    siguiente: Optional["Simbolo"] = None   # colisión por encadenamiento
    # Extensión: dónde apareció por primera vez (para reportar errores con ^)
    linea: int = 0
    columna: int = 0

    def obtener_valor(self) -> Any:
        """Devuelve el valor guardado según tipo_dato."""
        if self.tipo_dato == TIPO_ENTERO:
            return self.valor.valor_entero
        if self.tipo_dato == TIPO_CADENA:
            return self.valor.valor_cadena
        if self.tipo_dato == TIPO_REAL:
            return self.valor.valor_real
        return None   # indefinido: todavía no tiene valor con significado


def tipo_de_valor(valor: Any) -> str:
    """Diapositiva 14: «Asocia tipo de acuerdo al valor»."""
    if isinstance(valor, bool):
        raise ValueError("La tabla de símbolos no tiene tipo booleano")
    if isinstance(valor, int):
        return TIPO_ENTERO
    if isinstance(valor, float):
        return TIPO_REAL
    if isinstance(valor, str):
        return TIPO_CADENA
    raise ValueError(f"Valor sin tipo en la tabla: {valor!r}")


def crear_valor(tipo: str, valor_int: int = 0, valor_str: str = "",
                valor_real: float = 0.0) -> TipoValor:
    """Llena solo el campo de la unión que corresponde al tipo.
    Ajuste de la línea 56: en el pseudocódigo dice «si» donde debería decir
    «sino si» (al «si» de la línea 54 le falta su «fin si»)."""
    valor = TipoValor()
    if tipo == TIPO_ENTERO:
        valor.valor_entero = valor_int
    elif tipo == TIPO_CADENA:
        valor.valor_cadena = valor_str
    elif tipo == TIPO_REAL:
        valor.valor_real = valor_real
    elif tipo == TIPO_INDEFINIDO:
        # Diapositiva 13: el identificador recién creado empieza en cero
        valor.valor_entero = 0
    return valor


class TablaSimbolos:
    """Tabla hash de TAMANO_TABLA posiciones; cada posición es una lista ligada."""

    def __init__(self):
        self.crear()

    # Diapositiva 11: «Método crear inicia una tabla vacía»
    def crear(self):
        # Línea 15: arreglo [0..TAMANO_TABLA - 1] de puntero a simbolo
        self.tabla_simbolos: List[Optional[Simbolo]] = [None] * TAMANO_TABLA

    # Líneas 16-24: función hash
    @staticmethod
    def funcion_hash(lexema: str) -> int:
        suma = 0
        for i in range(len(lexema)):
            suma = suma + ord(lexema[i])   # CODIGO_ASCII(lexema[i])
        return suma % TAMANO_TABLA

    # Líneas 25-39: 1. Método de búsqueda
    def buscar_simbolo(self, lexema: str) -> Optional[Simbolo]:
        indice = self.funcion_hash(lexema)
        actual = self.tabla_simbolos[indice]
        # Recorrido de la lista enlazada en caso de colisión
        while actual is not None:
            if actual.nombre == lexema:
                return actual   # Símbolo encontrado
            actual = actual.siguiente
        return None   # No encontrado

    # Líneas 40-62: 2. Método de inserción
    def insertar_simbolo(self, lexema: str, tipo: str, valor_int: int = 0,
                         valor_str: str = "", valor_real: float = 0.0,
                         linea: int = 0, columna: int = 0) -> bool:
        """Extensión: devuelve True si se insertó y False si ya existía
        (el pseudocódigo es un procedimiento y no devuelve nada).
        valor_real, linea y columna son parámetros extra con valor por omisión."""
        if tipo not in TIPOS_VALIDOS:
            raise ValueError(f"Tipo de dato no válido: {tipo!r}")

        # Verificar si el símbolo ya existe para evitar duplicados
        if self.buscar_simbolo(lexema) is not None:
            print("Error: El símbolo ya existe.")
            return False

        indice = self.funcion_hash(lexema)
        # Crear y configurar el nuevo nodo
        nuevo_nodo = Simbolo(nombre=lexema, tipo_dato=tipo,
                             valor=crear_valor(tipo, valor_int, valor_str, valor_real),
                             linea=linea, columna=columna)
        # Insertar al inicio de la lista enlazada (manejo de colisiones)
        nuevo_nodo.siguiente = self.tabla_simbolos[indice]
        self.tabla_simbolos[indice] = nuevo_nodo
        return True

    # Líneas 64-83: 3. Método de impresión
    def imprimir_tabla(self):
        """Ajuste de las líneas 75 y 77: el pseudocódigo escribe
        actual^.valor_entero, pero la estructura lo guarda dentro de la unión
        (actual^.valor.valor_entero). La línea 73 quedó cortada en el visor;
        se completó como « | Tipo: », actual^.tipo_dato."""
        for i in range(TAMANO_TABLA):
            actual = self.tabla_simbolos[i]
            if actual is not None:
                print(f"Indice [{i}]:")
                while actual is not None:
                    linea = f" -> Nombre: {actual.nombre} | Tipo: {actual.tipo_dato}"
                    if actual.tipo_dato == TIPO_ENTERO:
                        linea += f" | Valor: {actual.valor.valor_entero}"
                    elif actual.tipo_dato == TIPO_CADENA:
                        linea += f" | Valor: {actual.valor.valor_cadena}"
                    elif actual.tipo_dato == TIPO_REAL:   # Extensión
                        linea += f" | Valor: {actual.valor.valor_real}"
                    print(linea)
                    actual = actual.siguiente

    # -------------------------------------------------------------------------
    # Extensiones (diapositivas 13, 14 y 15)
    # -------------------------------------------------------------------------

    def registrar_identificador(self, lexema: str, linea: int = 0,
                                columna: int = 0) -> Simbolo:
        """Diapositiva 13: el analizador léxico crea el identificador si falta.
        Diapositiva 15: se inserta con tipo transitorio indefinido.
        Si ya existe no hace nada (no imprime el error de duplicado)."""
        simbolo = self.buscar_simbolo(lexema)
        if simbolo is None:
            self.insertar_simbolo(lexema, TIPO_INDEFINIDO, linea=linea, columna=columna)
            simbolo = self.buscar_simbolo(lexema)
        return simbolo

    def asignar(self, lexema: str, valor: Any,
                error_handler: Optional[ErrorHandler] = None,
                linea: int = 0, columna: int = 0, posicion: int = 0) -> bool:
        """Diapositiva 14: declaración implícita en la primera asignación y tipo
        de acuerdo al valor. Diapositiva 15: el tipo indefinido se actualiza tras
        la primera asignación. Si ya tenía otro tipo, es una incompatibilidad
        (E002) y no se cambia nada."""
        tipo = tipo_de_valor(valor)
        simbolo = self.buscar_simbolo(lexema)
        if simbolo is None:
            return self.insertar_simbolo(
                lexema, tipo,
                valor_int=valor if tipo == TIPO_ENTERO else 0,
                valor_str=valor if tipo == TIPO_CADENA else "",
                valor_real=valor if tipo == TIPO_REAL else 0.0,
                linea=linea, columna=columna)

        if simbolo.tipo_dato not in (TIPO_INDEFINIDO, tipo):
            if error_handler is not None:
                error_handler.report(
                    ERRORES_SEMANTICOS["TYPE_MISMATCH"],
                    f"No se puede asignar {NOMBRE_TIPO[tipo]} a '{lexema}', "
                    f"que es {NOMBRE_TIPO[simbolo.tipo_dato]}",
                    linea, columna, posicion)
            return False

        simbolo.tipo_dato = tipo
        simbolo.valor = crear_valor(
            tipo,
            valor_int=valor if tipo == TIPO_ENTERO else 0,
            valor_str=valor if tipo == TIPO_CADENA else "",
            valor_real=valor if tipo == TIPO_REAL else 0.0)
        return True

    def simbolos(self) -> List[Simbolo]:
        """Todos los símbolos, en el mismo orden en que los imprime imprimir_tabla."""
        lista = []
        for cabeza in self.tabla_simbolos:
            actual = cabeza
            while actual is not None:
                lista.append(actual)
                actual = actual.siguiente
        return lista

    def __len__(self) -> int:
        return len(self.simbolos())


# =============================================================================
# Comprobaciones semánticas de tipos (sesión del 5 de octubre)
# «El validador consulta la tabla de símbolos y verifica la compatibilidad
#  operador-operando». Reporta con el catálogo ERRORES_SEMANTICOS de U2 A3.
# Solo cubre operadores aritméticos (+ - * / %), que son los de los ejemplos.
# =============================================================================
class ComprobadorTipos:
    def __init__(self, tabla, error_handler: Optional[ErrorHandler] = None):
        # tabla puede ser una TablaSimbolos o una PilaAmbitos (misma interfaz)
        self.tabla = tabla
        self.error_handler = error_handler if error_handler is not None else ErrorHandler()

    def _reportar(self, clave: str, mensaje: str, token: Token):
        self.error_handler.report(ERRORES_SEMANTICOS[clave], mensaje,
                                  token.linea, token.columna, token.posicion, token=token)

    def tipo_operando(self, token: Token) -> Tuple[Optional[str], Any]:
        """Devuelve (tipo, valor) del operando, o (None, None) si no se puede usar."""
        if token.is_type(TokenType.NUMERO):
            return tipo_de_valor(token.value), token.value
        if token.is_type(TokenType.CADENA):
            return TIPO_CADENA, token.value
        if token.is_type(TokenType.ID):
            simbolo = self.tabla.buscar_simbolo(token.value)
            if simbolo is None:
                self._reportar("UNDEFINED_VARIABLE",
                               f"Variable no definida: '{token.value}'", token)
                return None, None
            if simbolo.tipo_dato == TIPO_INDEFINIDO:
                self._reportar("USE_BEFORE_INITIALIZATION",
                               f"'{token.value}' se usa sin haberle asignado un valor", token)
                return None, None
            return simbolo.tipo_dato, simbolo.obtener_valor()
        self._reportar("TYPE_MISMATCH",
                       f"Operando no válido en una operación aritmética: {token.value!r}", token)
        return None, None

    @staticmethod
    def tipo_resultado(operador: TokenType, izq: str, der: str) -> Optional[str]:
        """Tipo del resultado, o None si los tipos son incompatibles."""
        if izq not in TIPOS_NUMERICOS or der not in TIPOS_NUMERICOS:
            return None   # p. ej. CADENA + ENTERO (PRINT b + 7)
        if operador == TokenType.MODULO:
            return TIPO_ENTERO if izq == der == TIPO_ENTERO else None
        if operador == TokenType.DIVISION:
            return TIPO_REAL
        if izq == der == TIPO_ENTERO:
            return TIPO_ENTERO
        return TIPO_REAL   # conversión implícita de entero a real

    def comprobar(self, izq: Token, operador: Token, der: Token) -> Optional[str]:
        """Comprueba izq <op> der. Devuelve el tipo del resultado o None."""
        if not operador.is_arithmetic_operator():
            self._reportar("TYPE_MISMATCH",
                           f"Se esperaba un operador aritmético: {operador.value!r}", operador)
            return None
        tipo_izq, _ = self.tipo_operando(izq)
        tipo_der, _ = self.tipo_operando(der)
        if tipo_izq is None or tipo_der is None:
            return None
        tipo = self.tipo_resultado(operador.type, tipo_izq, tipo_der)
        if tipo is None:
            self._reportar("TYPE_MISMATCH",
                           f"Operación '{operador.value}' inválida entre "
                           f"{NOMBRE_TIPO[tipo_izq]} y {NOMBRE_TIPO[tipo_der]}", operador)
        return tipo

    def evaluar(self, izq: Token, operador: Token, der: Token) -> Optional[Tuple[str, Any]]:
        """Como comprobar(), y además calcula el valor (p. ej. 10 + 3.14 -> 13.14).
        Una división entre cero es E003 (FATAL): el ErrorHandler lanza excepción."""
        tipo = self.comprobar(izq, operador, der)
        if tipo is None:
            return None
        _, a = self.tipo_operando(izq)
        _, b = self.tipo_operando(der)
        op = operador.type
        if op in (TokenType.DIVISION, TokenType.MODULO) and b == 0:
            self._reportar("DIVISION_BY_ZERO", "División por cero", operador)
        if op == TokenType.SUMA:
            valor = a + b
        elif op == TokenType.RESTA:
            valor = a - b
        elif op == TokenType.MULTIPLICACION:
            valor = a * b
        elif op == TokenType.DIVISION:
            valor = a / b
        else:
            valor = a % b
        if tipo == TIPO_REAL:
            valor = round(float(valor), 10)   # 10 + 3.14 -> 13.14, sin ruido de flotante
        return tipo, valor


# =============================================================================
# Ámbitos: pila de tablas de símbolos (sesión del 5 de octubre)
# Capa aparte: cada ámbito es una TablaSimbolos normal, sin cambios. La búsqueda
# sube desde el ámbito local hasta la tabla global.
# =============================================================================
class PilaAmbitos:
    def __init__(self):
        self.pila: List[Tuple[str, TablaSimbolos]] = [("global", TablaSimbolos())]

    @property
    def global_(self) -> TablaSimbolos:
        return self.pila[0][1]

    @property
    def actual(self) -> TablaSimbolos:
        return self.pila[-1][1]

    @property
    def nombre_actual(self) -> str:
        return self.pila[-1][0]

    @property
    def profundidad(self) -> int:
        return len(self.pila)

    def entrar_ambito(self, nombre: str):
        self.pila.append((nombre, TablaSimbolos()))

    def salir_ambito(self) -> str:
        if len(self.pila) == 1:
            raise ValueError("No se puede salir del ámbito global")
        nombre, _ = self.pila.pop()
        return nombre

    # Misma interfaz que TablaSimbolos, para que el Scanner y el
    # ComprobadorTipos puedan usar cualquiera de las dos.
    def insertar_simbolo(self, lexema: str, tipo: str, *args, **kwargs) -> bool:
        """Inserta en el ámbito actual. El duplicado solo se revisa en ese
        ámbito, así que un local puede ocultar a uno global con el mismo nombre."""
        return self.actual.insertar_simbolo(lexema, tipo, *args, **kwargs)

    def buscar_con_ambito(self, lexema: str) -> Tuple[Optional[Simbolo], Optional[str]]:
        for nombre, tabla in reversed(self.pila):
            simbolo = tabla.buscar_simbolo(lexema)
            if simbolo is not None:
                return simbolo, nombre
        return None, None

    def buscar_simbolo(self, lexema: str) -> Optional[Simbolo]:
        return self.buscar_con_ambito(lexema)[0]

    def registrar_identificador(self, lexema: str, linea: int = 0,
                                columna: int = 0) -> Simbolo:
        simbolo = self.buscar_simbolo(lexema)
        if simbolo is None:
            self.actual.insertar_simbolo(lexema, TIPO_INDEFINIDO, linea=linea, columna=columna)
            simbolo = self.actual.buscar_simbolo(lexema)
        return simbolo

    def imprimir(self):
        for nivel, (nombre, tabla) in enumerate(self.pila):
            print(f"== Ámbito {nivel}: {nombre} ==")
            tabla.imprimir_tabla()
