from TokenTypes import TokenType
from Token import Token, PALABRAS_CIERRE
from typing import List, Dict, Any, Optional
from error_handler import ErrorHandler
from symbol_table import TablaSimbolos  # Tabla de símbolos (29 sep - 5 oct)
# from . import Token, TokenType

class Scanner:
    def __init__(self, fuente: str, error_handler: Optional[ErrorHandler] = None,
                 tabla_simbolos=None):
        self.fuente = fuente
        self.tokens: List[Token] = []
        self.inicio = 0
        self.actual = 0
        self.linea = 1
        self.columna = 1
        self.posicion = 0

        # Inyección del manejador de errores (U2 A3, sesión del 28 de septiembre)
        self.error_handler = error_handler if error_handler is not None else ErrorHandler()

        # Tabla de símbolos: se inyecta igual que el error_handler. Puede ser una
        # TablaSimbolos o una PilaAmbitos; si no se pasa ninguna, se crea una.
        self.tabla_simbolos = tabla_simbolos if tabla_simbolos is not None else TablaSimbolos()

        # Palabras clave y sus correspondientes tipos de token
        self.keywords: Dict[str, TokenType] = {
            'si': TokenType.SI,
            'sino': TokenType.SINO,
            'entonces': TokenType.ENTONCES,
            'fin_si': TokenType.FIN_SI,
            'mientras': TokenType.MIENTRAS,
            'fin_mientras': TokenType.FIN_MIENTRAS,
            'para': TokenType.PARA,
            'fin_para': TokenType.FIN_PARA,
            'repetir': TokenType.REPETIR,
            'fin_repetir': TokenType.FIN_REPETIR,
            'funcion': TokenType.FUNCION,
            'verdadero': TokenType.BOOLEANO,
            'falso': TokenType.BOOLEANO,
            'y': TokenType.AND,
            'o': TokenType.OR,
            'no': TokenType.NOT,
        }

        # Instrucciones específicas de turtle
        self.turtle_instructions = {
            'avanzar', 'retroceder', 'derecha', 'izquierda', 'posicionar', 'poner_x', 'poner_y', 'circulo', 'velocidad',
            'bajar_lapiz', 'levantar_lapiz', 'grosor_lapiz', 'color_lapiz', 'rellenar_color', 'comenzar_relleno',
            'terminar_relleno', 'reiniciar', 'limpiar', 'escribir', 'mostrar_tortuga', 'ocultar_tortuga', 'forma',
            'posicion', 'coord_x', 'coord_y', 'direccion', 'distancia', 'grados', 'radianes', 'esta_bajado', 'color',
            'es_visible', 'girar', 'grosor'
        }

        # Colores predefinidos
        self.colors = {
            'rojo', 'azul', 'verde', 'amarillo', 'negro', 'blanco', 'naranja', 'morado', 'rosa', 'gris', 'marron', 'cyan'
        }

        # Direcciones predefinidas
        self.directions = {
            'norte', 'sur', 'este', 'oeste'
        }

    def scan_tokens(self) -> List[Token]:
        """Escanea todo el código fuente y devuelve una lista de tokens"""
        while not self.is_at_end():
            self.inicio = self.actual
            self.scan_token()

        # Añadir token de fin de archivo
        self.inicio = self.actual
        self.add_token(TokenType.EOF, '')
        return self.tokens

    def scan_token(self):
        """Procesa el siguiente símbolo"""
        c = self.advance()

        # Símbolos de agrupación
        if c == '(':
            self.add_token(TokenType.PAREN_IZQ)
        elif c == ')':
            self.add_token(TokenType.PAREN_DER)
        elif c == '{':
            self.add_token(TokenType.LLAVE_IZQ)
        elif c == '}':
            self.add_token(TokenType.LLAVE_DER)
        elif c == '[':
            self.add_token(TokenType.CORCHETE_IZQ)
        elif c == ']':
            self.add_token(TokenType.CORCHETE_DER)

        # Delimitadores
        elif c == ',':
            self.add_token(TokenType.COMA)
        elif c == '.':
            self.add_token(TokenType.PUNTO)
        elif c == ';':
            self.add_token(TokenType.PUNTO_COMA)
        elif c == ':':
            self.add_token(TokenType.DOS_PUNTOS)
        elif c == '?':
            self.add_token(TokenType.PREGUNTA)
        elif c == '&':
            self.add_token(TokenType.AMPERSAND)

        # Operadores de uno o dos caracteres
        elif c == '=':
            self.add_token(TokenType.IGUAL if self.match('=') else TokenType.ASIGNACION)
        elif c == '!':
            self.add_token(TokenType.DIFERENTE if self.match('=') else TokenType.NOT)
        elif c == '<':
            self.add_token(TokenType.MENOR_IGUAL if self.match('=') else TokenType.MENOR)
        elif c == '>':
            self.add_token(TokenType.MAYOR_IGUAL if self.match('=') else TokenType.MAYOR)

        # Operadores aritméticos
        elif c == '+':
            self.add_token(TokenType.SUMA)
        elif c == '-':
            self.add_token(TokenType.RESTA)
        elif c == '*':
            self.add_token(TokenType.MULTIPLICACION)
        elif c == '/':
            self.add_token(TokenType.DIVISION)
        elif c == '%':
            self.add_token(TokenType.MODULO)

        # Comentarios de una línea: # hasta el fin de línea
        elif c == '#':
            self.comment()

        # Espacios en blanco
        elif c in ' \t\r':
            pass  # Ignorar espacios en blanco

        # Nueva línea
        elif c == '\n':
            self.add_token(TokenType.NUEVA_LINEA)
            self.linea += 1
            self.columna = 1

        # Cadenas de texto
        elif c == '"':
            self.string()

        # Números
        elif c.isdigit():
            self.number()

        # Identificadores y palabras clave
        elif c.isalpha() or c == '_':
            self.identifier()

        else:
            # U2 A3: en lugar de lanzar una excepción, se reporta al error_handler
            # y el escaneo continúa con el siguiente carácter
            col_error = max(1, self.columna - 1)
            self.error_handler.report_unknown_char(c, self.linea, col_error, self.inicio)

    # -------------------------------------------------------------------------
    # Métodos auxiliares de lectura (U2 A2: faltaban en la versión de clase)
    # -------------------------------------------------------------------------

    def peek(self) -> str:
        """Devuelve el carácter actual sin avanzar"""
        if self.is_at_end():
            return '\0'
        return self.fuente[self.actual]

    def peek_next(self) -> str:
        """Devuelve el carácter siguiente al actual sin avanzar"""
        if self.actual + 1 >= len(self.fuente):
            return '\0'
        return self.fuente[self.actual + 1]

    def match(self, esperado: str) -> bool:
        """Avanza solo si el carácter actual es el esperado (operadores de dos caracteres)"""
        if self.is_at_end() or self.fuente[self.actual] != esperado:
            return False
        self.advance()
        return True

    def string(self):
        """Lee una cadena entre comillas dobles; el valor del token no incluye las comillas"""
        # Posición exacta de la comilla de apertura (")
        linea_inicio = self.linea
        columna_inicio = max(1, self.columna - 1)
        pos_inicio = self.inicio
        while self.peek() != '"' and not self.is_at_end():
            if self.peek() == '\n':
                self.linea += 1
                self.columna = 0
            self.advance()

        if self.is_at_end():
            # U2 A3: se reporta con la línea y columna donde se abrió la cadena
            self.error_handler.report_unterminated_string(
                linea=linea_inicio,
                columna=columna_inicio,
                posicion=pos_inicio
            )
            return

        self.advance()  # comilla de cierre
        valor = self.fuente[self.inicio + 1:self.actual - 1]
        self.tokens.append(Token(
            type=TokenType.CADENA,
            value=valor,
            linea=linea_inicio,
            columna=columna_inicio,
            posicion=self.inicio
        ))

    def number(self):
        """Lee un número entero o decimal. El '.' solo es decimal si le sigue un dígito"""
        while self.peek().isdigit():
            self.advance()

        es_decimal = False
        if self.peek() == '.' and self.peek_next().isdigit():
            es_decimal = True
            self.advance()  # consumir el '.'
            while self.peek().isdigit():
                self.advance()

        lexema = self.fuente[self.inicio:self.actual]
        self.add_token(TokenType.NUMERO, float(lexema) if es_decimal else int(lexema))

    def identifier(self):
        """Lee una palabra (letras, dígitos y '_') y la clasifica"""
        while self.peek().isalnum() or self.peek() == '_':
            self.advance()

        texto = self.fuente[self.inicio:self.actual]

        if texto in self.keywords:
            # Palabras clave: estructuras, cierres (fin_si...), booleanos, y / o / no
            self.add_token(self.keywords[texto])
        elif texto in self.turtle_instructions:
            self.add_token(TokenType.SENTENCIA)
        elif texto in self.colors:
            self.add_token(TokenType.COLOR)
        elif texto in self.directions:
            self.add_token(TokenType.DIRECCION)
        else:
            self.add_token(TokenType.ID)
            # Diapositiva 13: el analizador léxico crea el identificador si falta
            # (con tipo transitorio indefinido, diapositiva 15)
            self.tabla_simbolos.registrar_identificador(
                texto, self.tokens[-1].linea, self.tokens[-1].columna)

    def comment(self):
        """Lee un comentario desde '#' hasta el fin de la línea"""
        while self.peek() != '\n' and not self.is_at_end():
            self.advance()
        self.add_token(TokenType.COMENTARIO)

    def verificar_palabras_cierre(self) -> Dict[str, bool]:
        """Verifica que cada palabra de cierre esté registrada en `keywords`
        y vinculada a su TokenType correcto. Devuelve {lexema: correcto}."""
        return {
            lexema: self.keywords.get(lexema) == tipo
            for tipo, lexema in PALABRAS_CIERRE.items()
        }

    # -------------------------------------------------------------------------
    # Métodos base de la sesión del 15 de septiembre
    # -------------------------------------------------------------------------

    def add_token(self, token_type: TokenType, value: Any = None):
        """Añade un nuevo token a la lista"""
        if value is None:
            value = self.fuente[self.inicio:self.actual]

        # Calcular la columna exacta de inicio del lexema
        columna = self.columna - (self.actual - self.inicio)

        self.tokens.append(Token(
            type=token_type,
            value=value,
            linea=self.linea,
            columna=columna,
            posicion=self.inicio
        ))

    def advance(self) -> str:
        """Devuelve el siguiente carácter a analizar y avanza la posición"""
        if self.is_at_end():
            return '\0'

        c = self.fuente[self.actual]
        self.actual += 1
        self.columna += 1
        self.posicion += 1
        return c

    def is_at_end(self) -> bool:
        """Verifica si se ha llegado al final del código fuente"""
        return self.actual >= len(self.fuente)
