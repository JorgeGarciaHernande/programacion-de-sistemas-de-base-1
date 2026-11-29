from Scanner import Scanner
from TokenTypes import TokenType as T
from error_handler import ErrorHandler
from error_reporter import ErrorReporter
from error_types import (ErrorCode, NivelError, FaseError, ERRORES_LEXICOS,
                         ERRORES_SINTACTICOS, ERRORES_SEMANTICOS)
import io
from contextlib import redirect_stdout
from symbol_table import (TablaSimbolos, ComprobadorTipos, PilaAmbitos,
                          TAMANO_TABLA, TIPO_ENTERO, TIPO_CADENA, TIPO_REAL,
                          TIPO_INDEFINIDO)

# =============================================================================
# U2 A3: Práctica Integración del Módulo de Gestión de Errores en un Scanner
# (sesión del 28 de septiembre)
#
# Secciones 0 a 4: pruebas de U2 A2 (validadores léxicos en Token).
# Sección 5: pruebas del módulo de errores (catálogo, ErrorHandler,
#            ErrorReporter con puntero ^ y Scanner sin excepciones).
# Sección 6: integración final de la sesión del 28 de septiembre:
#            ErrorHandler -> Scanner -> tokens -> errores con contexto ->
#            validación del estado para detener la ejecución.
# Sección 7: tabla de símbolos (sesiones del 29 y 30 de septiembre, 1 y 5 de
#            octubre). Lleva su propio conteo, aparte del de U2 A3.
# =============================================================================

resultados = {"ok": 0, "fallo": 0}


def escanear(fuente):
    """Escanea la fuente y quita NUEVA_LINEA y EOF para comparar más fácil."""
    tokens = Scanner(fuente).scan_tokens()
    return [t for t in tokens if t.type not in (T.NUEVA_LINEA, T.EOF)]


def verificar(descripcion, condicion):
    if condicion:
        resultados["ok"] += 1
        print(f"  [OK]    {descripcion}")
    else:
        resultados["fallo"] += 1
        print(f"  [FALLO] {descripcion}")


def probar_tipos(descripcion, fuente, esperados):
    tipos = [t.type for t in escanear(fuente)]
    verificar(f"{descripcion}: {fuente!r}", tipos == esperados)
    if tipos != esperados:
        print(f"          esperado: {[e.name for e in esperados]}")
        print(f"          obtenido: {[t.name for t in tipos]}")


def seccion(titulo):
    print(f"\n{'=' * 70}\n{titulo}\n{'=' * 70}")


def demo_clase():
    """Ejemplo original de main.py (sesión del 21 de septiembre)."""
    seccion("0. Ejemplo de clase")
    pseudocode = """
avanzar 100
girar 90
si verdadero entonces
    rotulo "Hola Mundo"
fin_si
"""
    for token in Scanner(pseudocode).scan_tokens():
        print(f"  {token}")


def prueba_operadores():
    seccion("1. Operadores aritméticos, de comparación y lógicos")

    print("-- Aritméticos --")
    probar_tipos("+ - * / %", "a + b - c * d / e % f",
                 [T.ID, T.SUMA, T.ID, T.RESTA, T.ID, T.MULTIPLICACION,
                  T.ID, T.DIVISION, T.ID, T.MODULO, T.ID])
    tokens = escanear("+ - * / %")
    verificar("is_arithmetic_operator() en + - * / %",
              all(t.is_arithmetic_operator() for t in tokens))
    verificar("'=' es asignación, no aritmético",
              escanear("=")[0].is_assignment()
              and not escanear("=")[0].is_arithmetic_operator())

    print("-- Comparación (incluye los de doble carácter) --")
    probar_tipos("== != < > <= >=", "== != < > <= >=",
                 [T.IGUAL, T.DIFERENTE, T.MENOR, T.MAYOR,
                  T.MENOR_IGUAL, T.MAYOR_IGUAL])
    tokens = escanear("== != < > <= >=")
    verificar("is_comparison_operator() en los 6",
              all(t.is_comparison_operator() for t in tokens))
    verificar("is_double_char_operator() solo en == != <= >=",
              [t.is_double_char_operator() for t in tokens]
              == [True, True, False, False, True, True])
    probar_tipos("Sin espacios: a<=b", "a<=b", [T.ID, T.MENOR_IGUAL, T.ID])

    print("-- Lógicos --")
    probar_tipos("y o !", "a y b o !c",
                 [T.ID, T.AND, T.ID, T.OR, T.NOT, T.ID])
    tokens = escanear("y o !")
    verificar("is_logical_operator() en y o !",
              all(t.is_logical_operator() for t in tokens))
    verificar("is_and(), is_or(), is_not()",
              tokens[0].is_and() and tokens[1].is_or() and tokens[2].is_not())
    probar_tipos("'!' solo vs '!='", "!a != b", [T.NOT, T.ID, T.DIFERENTE, T.ID])
    probar_tipos("'yo' y 'oso' son identificadores, no y/o", "yo oso",
                 [T.ID, T.ID])

    print("-- Clasificación --")
    categorias = [t.operator_category() for t in escanear("+ == y =")]
    verificar(f"operator_category(): {categorias}",
              categorias == ["aritmetico", "comparacion", "logico", "asignacion"])


def prueba_delimitadores():
    seccion("2. Símbolos delimitadores y de agrupación")
    probar_tipos("Agrupación", "( ) { } [ ]",
                 [T.PAREN_IZQ, T.PAREN_DER, T.LLAVE_IZQ, T.LLAVE_DER,
                  T.CORCHETE_IZQ, T.CORCHETE_DER])
    probar_tipos("Delimitadores", ", . ; :",
                 [T.COMA, T.PUNTO, T.PUNTO_COMA, T.DOS_PUNTOS])

    agrupacion = escanear("( ) { } [ ]")
    verificar("is_grouping() en ( ) { } [ ]",
              all(t.is_grouping() for t in agrupacion))
    verificar("is_parenthesis(), is_brace(), is_bracket()",
              agrupacion[0].is_parenthesis() and agrupacion[2].is_brace()
              and agrupacion[4].is_bracket())
    verificar("')' cierra '(' y ']' no cierra '{'",
              agrupacion[1].closes_grouping(agrupacion[0])
              and not agrupacion[5].closes_grouping(agrupacion[2]))

    delimitadores = escanear(", . ; :")
    verificar("is_delimiter() en , . ; :",
              all(t.is_delimiter() for t in delimitadores))
    verificar("Ningún delimitador se confunde con agrupación",
              not any(t.is_grouping() for t in delimitadores))

    probar_tipos("'.' decimal vs '.' delimitador", "3.14 x.",
                 [T.NUMERO, T.ID, T.PUNTO])
    probar_tipos("Lista con agrupación", "[1, 2, 3];",
                 [T.CORCHETE_IZQ, T.NUMERO, T.COMA, T.NUMERO, T.COMA,
                  T.NUMERO, T.CORCHETE_DER, T.PUNTO_COMA])


def prueba_palabras_cierre():
    seccion("3. Palabras clave de cierre y diccionario")

    for lexema, correcto in Scanner("").verificar_palabras_cierre().items():
        verificar(f"'{lexema}' registrada y vinculada a su TokenType", correcto)

    probar_tipos("Cierres", "fin_si fin_mientras fin_para fin_repetir",
                 [T.FIN_SI, T.FIN_MIENTRAS, T.FIN_PARA, T.FIN_REPETIR])
    cierres = escanear("fin_si fin_mientras fin_para fin_repetir")
    verificar("is_end_if(), is_end_while(), is_end_for(), is_end_repeat()",
              cierres[0].is_end_if() and cierres[1].is_end_while()
              and cierres[2].is_end_for() and cierres[3].is_end_repeat())
    verificar("is_closing_keyword() en los 4",
              all(t.is_closing_keyword() for t in cierres))
    verificar("'fin' solo es identificador, no cierre",
              not escanear("fin")[0].is_closing_keyword())

    aperturas = escanear("si mientras para repetir")
    verificar("Cada cierre cierra su estructura (fin_si -> si, ...)",
              all(c.closes_structure(a) for c, a in zip(cierres, aperturas)))
    verificar("fin_si NO cierra mientras",
              not cierres[0].closes_structure(aperturas[1]))


def prueba_integracion():
    seccion("4. Integración con el Scanner: programa completo")
    programa = """# Dibuja una figura
velocidad 5
color_lapiz rojo
lados = 4
para i = 1 : lados
    avanzar 100
    girar 90
fin_para
contador = 0
mientras contador < 3 y !terminado
    si contador % 2 == 0 entonces
        avanzar 10.5
    sino
        retroceder (contador * 2)
    fin_si
    contador = contador + 1
fin_mientras
repetir
    girar 45
fin_repetir
escribir "Listo", norte
"""
    tokens = Scanner(programa).scan_tokens()
    for token in tokens:
        if token.type != T.NUEVA_LINEA:
            print(f"  {token.category():<22} {token}")

    verificar("El último token es EOF", tokens[-1].is_eof())
    verificar("Se reconoció el comentario", tokens[0].is_comment())

    # Emparejar estructuras de control con una pila
    pila, emparejadas, errores = [], 0, 0
    for token in tokens:
        if token.is_opening_structure():
            pila.append(token)
        elif token.is_closing_keyword():
            if pila and token.closes_structure(pila[-1]):
                pila.pop()
                emparejadas += 1
            else:
                errores += 1
    verificar(f"Estructuras emparejadas con su cierre: {emparejadas} de 4",
              emparejadas == 4 and errores == 0 and not pila)

    numero = next((t for t in tokens if t.matches(T.NUMERO, 10.5)), None)
    verificar("10.5 se leyó como un solo NUMERO decimal", numero is not None)
    cadena = next((t for t in tokens if t.is_string()), None)
    verificar("La cadena se leyó sin comillas: 'Listo'", cadena is not None and cadena.value == "Listo")
    print(f"  Token NUMERO 10.5 en linea {numero.linea}, "
          f"columna {numero.columna}")

    print("-- Error controlado (U2 A3: ya no lanza excepción, se reporta) --")
    handler = ErrorHandler()
    try:
        tokens_error = Scanner("avanzar @", handler).scan_tokens()
        sin_excepcion = True
    except Exception:
        tokens_error, sin_excepcion = [], False
    verificar("Carácter no reconocido NO lanza excepción", sin_excepcion)
    verificar("Carácter no reconocido se registra en error_handler (has_errores)",
              handler.has_errores and handler.get_error_count() == 1)
    verificar("El escaneo continúa hasta EOF después del error",
              bool(tokens_error) and tokens_error[-1].is_eof())


def errores_de(fuente):
    """Escanea con un ErrorHandler nuevo y lo devuelve junto con los tokens."""
    handler = ErrorHandler()
    tokens = Scanner(fuente, handler).scan_tokens()
    return handler, tokens


def prueba_modulo_errores():
    seccion("5. Módulo de gestión de errores")

    print("-- 5.1 Catálogo y estructuras (error_types.py) --")
    verificar("NivelError tiene WARNING, ERROR y FATAL",
              [n.name for n in NivelError] == ["WARNING", "ERROR", "FATAL"])
    verificar("FaseError tiene Léxico, Sintáctico, Semántico y Ejecución",
              [f.value for f in FaseError] == ["Léxico", "Sintáctico", "Semántico", "Ejecución"])
    verificar("Todos los códigos léxicos son L00x y de fase LEXICO",
              all(e.codigo.startswith("L") and e.fase == FaseError.LEXICO
                  for e in ERRORES_LEXICOS.values()))
    verificar("Todos los códigos sintácticos son S00x y de fase SINTAXIS (S003 corregido)",
              all(e.codigo.startswith("S") and e.fase == FaseError.SINTAXIS
                  for e in ERRORES_SINTACTICOS.values()))
    verificar("Todos los códigos semánticos son E00x y de fase SEMANTICO",
              all(e.codigo.startswith("E") and e.fase == FaseError.SEMANTICO
                  for e in ERRORES_SEMANTICOS.values()))

    print("-- 5.2 ErrorHandler --")
    h = ErrorHandler()
    verificar("Un ErrorHandler nuevo no tiene errores ni advertencias",
              not h.has_errores and not h.has_warnings and h.get_error_count() == 0)
    h.report_unknown_char("@", 1, 5, 4)
    h.report_unterminated_string(2, 1, 10)
    h.report_invalid_number("1.2.3", 3, 1, 20)
    h.report_invalid_escape("\\q", 4, 2, 30)
    verificar("Los 4 métodos report_* registran un error cada uno",
              h.has_errores and h.get_error_count() == 4)
    verificar("Los códigos registrados son L001, L002, L003 y L004",
              [e.error_codigo.codigo for e in h.errores] == ["L001", "L002", "L003", "L004"])
    h.report(ErrorCode(
        "W001", "Advertencia de prueba", NivelError.WARNING, FaseError.LEXICO),
        "Advertencia de prueba", 1, 1)
    verificar("Un código de nivel WARNING va a la lista de advertencias",
              h.has_warnings and h.get_warning_count() == 1 and h.get_error_count() == 4)
    try:
        h.report(ERRORES_SEMANTICOS["DIVISION_BY_ZERO"], "x / 0", 5, 3)
        fatal = False
    except Exception as e:
        fatal = True
        print(f"          FATAL detiene la ejecución: {e}")
    verificar("Un error FATAL se registra y detiene la ejecución",
              fatal and h.get_error_count() == 5)
    h.clear()
    verificar("clear() deja el manejador vacío",
              not h.has_errores and not h.has_warnings and h.get_error_count() == 0)

    print("-- 5.3 Scanner adaptado: reportes con línea y columna exactas --")
    h, tokens = errores_de("avanzar 10\ngirar $ 90")
    e = h.errores[0]
    verificar("Carácter '$' reportado como L001 en línea 2, columna 7",
              e.error_codigo.codigo == "L001" and (e.linea, e.columna) == (2, 7))
    verificar("La posición del error es el índice del '$' en el fuente",
              "avanzar 10\ngirar $ 90"[e.posicion] == "$")
    h, tokens = errores_de('escribir "hola\navanzar 10')
    e = h.errores[0]
    verificar("Cadena sin cerrar reportada como L002 donde abre la comilla (línea 1, col 10)",
              e.error_codigo.codigo == "L002" and (e.linea, e.columna) == (1, 10))
    verificar("Después de la cadena sin cerrar se agrega EOF", tokens[-1].is_eof())
    h, tokens = errores_de("a = 1 @ 2\nb = $\nc = 3 ~ 4")
    verificar("Varios errores se acumulan sin detener el escaneo (3 errores)",
              h.get_error_count() == 3 and tokens[-1].is_eof())
    h, tokens = errores_de("avanzar 100\ngirar 90")
    verificar("Un fuente correcto no genera errores", not h.has_errores)

    print("-- 5.4 ErrorReporter: línea de contexto y puntero ^ --")
    fuente = "avanzar 10\n\tgirar 9 @ 0\r\nfin"
    h, _ = errores_de(fuente)
    salida = ErrorReporter.format_error_with_context(h.errores[0], fuente).split("\n")
    print("\n".join("          " + l for l in salida))
    verificar("La línea de contexto es la línea exacta del fuente (sin \\r)",
              salida[1] == "\tgirar 9 @ 0")
    verificar("El puntero conserva el tabulador y queda bajo el '@'",
              salida[2].startswith("\t") and salida[2].index("^") == salida[1].index("@"))
    reporte = ErrorReporter.generate_error_report(h.errores, h.warnings)
    verificar("generate_error_report incluye el error y el total",
              "[ERROR]" in reporte and "Total: 1 error(es)" in reporte)


def analizar(code, titulo):
    """Integración final de la sesión del 28 de septiembre.
    Devuelve True si el análisis léxico terminó sin errores."""
    seccion(titulo)
    print("--- INICIANDO ANÁLISIS LÉXICO ---")

    # 1. Instanciar el manejador de errores
    error_handler = ErrorHandler()

    # 2. Instanciar el Scanner pasando (inyectando) el error_handler
    scanner = Scanner(code, error_handler)

    # 3. Escanear tokens (try/except solo para errores FATAL, que sí lanzan)
    try:
        tokens = scanner.scan_tokens()
    except Exception as e:
        print(f"\n✗ Error FATAL, el análisis se interrumpió: {e}")
        return False

    # 4. Mostrar tokens reconocidos
    print("\n=== TOKENS GENERADOS ===")
    for token in tokens:
        if token.type != T.NUEVA_LINEA:
            print(f"  {token}")

    # 5. Imprimir errores y advertencias formateados con contexto de código
    ErrorReporter.print_errors(
        error_handler.errores,
        error_handler.warnings,
        source_code=code
    )

    # 6. Resumen de estado: si hay errores se detiene la ejecución posterior
    if error_handler.has_errores:
        print("\n⚠ El análisis léxico encontró errores. La ejecución posterior se ha detenido.")
        return False

    print("\n✓ Análisis léxico completado sin errores.")
    print("  -> Se podría continuar con la fase sintáctica.")
    return True


def demo_integracion():
    # Caso con errores a propósito para ver el puntero ^
    code_con_errores = """# Programa con errores léxicos a propósito
velocidad 5
lados = 4 @ 2
para i = 1 : lados
\tavanzar 100 $
\tgirar 90
fin_para
escribir "Figura terminada
"""
    ok_errores = analizar(code_con_errores, "6.1 Integración final: programa CON errores")

    # Caso correcto: el análisis termina y la ejecución puede continuar
    code_correcto = """# Programa correcto
velocidad 5
para i = 1 : 4
    avanzar 100
    girar 90
fin_para
escribir "Figura terminada"
"""
    ok_correcto = analizar(code_correcto, "6.2 Integración final: programa SIN errores")

    seccion("6.3 Validación del estado final")
    verificar("El programa con errores detuvo la ejecución", ok_errores is False)
    verificar("El programa correcto terminó sin errores", ok_correcto is True)


# =============================================================================
# Sección 7: tabla de símbolos
# =============================================================================

def capturar(funcion, *args, **kwargs):
    """Ejecuta la función y devuelve (resultado, lo que imprimió)."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        resultado = funcion(*args, **kwargs)
    return resultado, buffer.getvalue()


def tokens_de(fuente, tabla, handler=None):
    """Escanea con una tabla compartida y quita NUEVA_LINEA y EOF."""
    tokens = Scanner(fuente, handler, tabla).scan_tokens()
    return [t for t in tokens if t.type not in (T.NUEVA_LINEA, T.EOF)]


def prueba_tabla_simbolos():
    seccion("7. Tabla de símbolos (29 sep - 5 oct)")

    print("-- 7.1 Pseudocódigo base: crear, hash, buscar, insertar, imprimir --")
    tabla = TablaSimbolos()
    verificar("crear: tabla vacía de 101 posiciones",
              TAMANO_TABLA == 101 and len(tabla.tabla_simbolos) == 101
              and all(p is None for p in tabla.tabla_simbolos))
    verificar("funcion_hash = suma de códigos ASCII mod 101 ('x' -> 19, 'abc' -> 92)",
              TablaSimbolos.funcion_hash("x") == 19 and TablaSimbolos.funcion_hash("abc") == 92)

    tabla.insertar_simbolo("x", TIPO_ENTERO, 10, "")
    tabla.insertar_simbolo("saludo", TIPO_CADENA, 0, "hola")
    x = tabla.buscar_simbolo("x")
    verificar("insertar 'e' y buscar: x es entero con valor 10",
              x is not None and x.nombre == "x" and x.tipo_dato == TIPO_ENTERO
              and x.valor.valor_entero == 10)
    s = tabla.buscar_simbolo("saludo")
    verificar("insertar 'c': solo se llena valor_cadena de la unión (ajuste línea 56)",
              s.valor.valor_cadena == "hola" and s.valor.valor_entero is None
              and x.valor.valor_cadena is None)
    verificar("buscar un símbolo que no existe devuelve None",
              tabla.buscar_simbolo("no_existe") is None)

    insertado, salida = capturar(tabla.insertar_simbolo, "x", TIPO_ENTERO, 99, "")
    verificar("Duplicado: imprime 'Error: El símbolo ya existe.' y no lo cambia",
              not insertado and salida.strip() == "Error: El símbolo ya existe."
              and tabla.buscar_simbolo("x").valor.valor_entero == 10 and len(tabla) == 2)

    # 'ab' y 'ba' suman lo mismo -> misma posición (colisión)
    indice = TablaSimbolos.funcion_hash("ab")
    tabla.insertar_simbolo("ab", TIPO_ENTERO, 1, "")
    tabla.insertar_simbolo("ba", TIPO_ENTERO, 2, "")
    cabeza = tabla.tabla_simbolos[indice]
    verificar("Colisión 'ab'/'ba': misma posición, el nuevo queda al inicio de la lista",
              TablaSimbolos.funcion_hash("ba") == indice and cabeza.nombre == "ba"
              and cabeza.siguiente.nombre == "ab")
    verificar("Con colisión se encuentran los dos símbolos con su valor",
              tabla.buscar_simbolo("ab").valor.valor_entero == 1
              and tabla.buscar_simbolo("ba").valor.valor_entero == 2)

    _, salida = capturar(tabla.imprimir_tabla)
    print("\n".join("          " + l for l in salida.rstrip().split("\n")))
    verificar("imprimir_tabla: 'Indice [i]:' y una línea '-> Nombre' por símbolo",
              "Indice [19]:" in salida and " -> Nombre: x | Tipo: e | Valor: 10" in salida
              and " -> Nombre: saludo | Tipo: c | Valor: hola" in salida
              and salida.count(" -> Nombre: ") == 4)
    verificar("imprimir_tabla recorre la lista ligada en orden ('ba' antes que 'ab')",
              salida.index("Nombre: ba") < salida.index("Nombre: ab"))
    try:
        tabla.insertar_simbolo("z", "q")
        tipo_invalido = False
    except ValueError:
        tipo_invalido = True
    verificar("Un tipo de dato que no es 'e', 'c', 'f' ni 'i' se rechaza", tipo_invalido)

    print("-- 7.2 El Scanner registra los identificadores (diapositivas 13 y 15) --")
    tabla = TablaSimbolos()
    fuente = "lados = 4\navanzar lados\nsi lados > 2 entonces\n    color_lapiz rojo\nfin_si\nx = lados"
    (_, salida) = capturar(tokens_de, fuente, tabla)
    nombres = sorted(s.nombre for s in tabla.simbolos())
    verificar("Solo los ID entran a la tabla: ['lados', 'x']", nombres == ["lados", "x"])
    verificar("Palabras clave, sentencias y colores no se registran",
              all(tabla.buscar_simbolo(p) is None
                  for p in ("si", "entonces", "avanzar", "color_lapiz", "rojo", "fin_si")))
    lados = tabla.buscar_simbolo("lados")
    verificar("Se crea con tipo transitorio indefinido 'i' y valor inicial 0",
              lados.tipo_dato == TIPO_INDEFINIDO and lados.valor.valor_entero == 0)
    verificar("Se guarda dónde apareció por primera vez (línea 1, columna 1)",
              (lados.linea, lados.columna) == (1, 1))
    verificar("Repetir un identificador no imprime el error de duplicado", salida == "")
    capturar(tokens_de, "z = x", tabla)   # ojo: 'y' no sirve, es la palabra clave AND
    verificar("Una tabla compartida entre dos escaneos conserva los símbolos",
              sorted(s.nombre for s in tabla.simbolos()) == ["lados", "x", "z"])

    print("-- 7.3 Primera asignación: declaración implícita y tipo por valor --")
    h = ErrorHandler()
    verificar("asignar(lados, 4): el tipo 'i' pasa a 'e' con valor 4",
              tabla.asignar("lados", 4, h) and lados.tipo_dato == TIPO_ENTERO
              and lados.valor.valor_entero == 4)
    verificar("asignar a un nombre nuevo lo declara (nombre = \"Ana\" -> 'c')",
              tabla.asignar("nombre", "Ana", h)
              and tabla.buscar_simbolo("nombre").tipo_dato == TIPO_CADENA)
    verificar("asignar un real: 'f'",
              tabla.asignar("radio", 2.5, h) and tabla.buscar_simbolo("radio").tipo_dato == TIPO_REAL)
    ok = tabla.asignar("lados", "hola", h, linea=7, columna=1)
    verificar("Asignar CADENA a un ENTERO: E002, no cambia el tipo ni el valor",
              not ok and h.get_error_count() == 1
              and h.errores[0].error_codigo.codigo == "E002"
              and lados.tipo_dato == TIPO_ENTERO and lados.valor.valor_entero == 4)

    print("-- 7.4 Comprobaciones semánticas de tipos (5 de octubre) --")
    tabla = TablaSimbolos()
    h = ErrorHandler()
    fuente = "escribir b + 7"
    t = tokens_de(fuente, tabla, h)           # el Scanner registra 'b' como 'i'
    tabla.asignar("b", "texto")               # b = CADENA
    comprobador = ComprobadorTipos(tabla, h)
    tipo = comprobador.comprobar(t[1], t[2], t[3])
    e = h.errores[0] if h.errores else None
    verificar("escribir b + 7 (CADENA + ENTERO): E002 en el '+' (línea 1, columna 12)",
              tipo is None and e is not None and e.error_codigo.codigo == "E002"
              and "CADENA y ENTERO" in e.mensaje and (e.linea, e.columna) == (1, 12))
    contexto = ErrorReporter.format_error_with_context(e, fuente).split("\n")
    print("\n".join("          " + l for l in contexto))
    verificar("El ErrorReporter pone el ^ bajo el '+'",
              contexto[2].index("^") == contexto[1].index("+"))

    h = ErrorHandler()
    comprobador = ComprobadorTipos(tabla, h)
    t = tokens_de("x + 3.14", tabla, h)
    tabla.asignar("x", 10)
    verificar("x + 3.14 con x = 10: conversión implícita a real -> 13.14",
              comprobador.evaluar(*t) == (TIPO_REAL, 13.14) and not h.has_errores)
    t = tokens_de("x * 2", tabla, h)
    verificar("x * 2 entre enteros se queda entero -> 20",
              comprobador.evaluar(*t) == (TIPO_ENTERO, 20) and not h.has_errores)
    t = tokens_de("x % 2.5", tabla, h)
    verificar("El módulo solo acepta enteros: x % 2.5 es E002",
              comprobador.comprobar(*t) is None and h.errores[-1].error_codigo.codigo == "E002")
    t = tokens_de("contador + 1", tabla, h)
    verificar("Usar un ID registrado pero sin asignar: E004",
              comprobador.comprobar(*t) is None and h.errores[-1].error_codigo.codigo == "E004")
    otra = ComprobadorTipos(TablaSimbolos(), h)
    verificar("Usar un ID que no está en la tabla: E001",
              otra.comprobar(*t) is None and h.errores[-1].error_codigo.codigo == "E001")
    t = tokens_de("x / 0", tabla, h)
    try:
        comprobador.evaluar(*t)
        fatal = False
    except Exception:
        fatal = True
    verificar("x / 0: E003 es FATAL, se registra y detiene con excepción",
              fatal and h.errores[-1].error_codigo.codigo == "E003")

    print("-- 7.5 Ámbitos: pila de tablas (capa aparte) --")
    pila = PilaAmbitos()
    pila.insertar_simbolo("x", TIPO_ENTERO, 1, "")
    pila.insertar_simbolo("total", TIPO_ENTERO, 100, "")
    pila.entrar_ambito("funcion_dibujar")
    pila.insertar_simbolo("x", TIPO_CADENA, 0, "local")
    simbolo, ambito = pila.buscar_con_ambito("x")
    verificar("Dentro de la función, x es la local (oculta a la global)",
              ambito == "funcion_dibujar" and simbolo.valor.valor_cadena == "local")
    simbolo, ambito = pila.buscar_con_ambito("total")
    verificar("La búsqueda sube hasta la tabla global si no está en la local",
              ambito == "global" and simbolo.valor.valor_entero == 100)
    _, salida = capturar(pila.insertar_simbolo, "x", TIPO_ENTERO, 5, "")
    verificar("El duplicado se revisa solo en el ámbito actual",
              salida.strip() == "Error: El símbolo ya existe.")
    capturar(tokens_de, "radio = 3", pila)
    verificar("El Scanner con una PilaAmbitos registra en el ámbito actual",
              pila.actual.buscar_simbolo("radio") is not None
              and pila.global_.buscar_simbolo("radio") is None)
    pila.salir_ambito()
    simbolo, ambito = pila.buscar_con_ambito("x")
    verificar("Al salir de la función, x vuelve a ser la global (entero 1)",
              ambito == "global" and simbolo.valor.valor_entero == 1
              and pila.buscar_simbolo("radio") is None)
    try:
        pila.salir_ambito()
        protegido = False
    except ValueError:
        protegido = True
    verificar("No se puede salir del ámbito global", protegido and pila.profundidad == 1)


def main():
    demo_clase()
    prueba_operadores()
    prueba_delimitadores()
    prueba_palabras_cierre()
    prueba_integracion()
    prueba_modulo_errores()
    demo_integracion()

    total = resultados["ok"] + resultados["fallo"]
    print(f"\n{'=' * 70}")
    print(f"Resultado: {resultados['ok']}/{total} pruebas correctas")
    if resultados["fallo"] == 0:
        print("Todas las pruebas pasaron.")
    else:
        print("Hay pruebas con fallas, revisa la salida.")

    # Sección 7 con su propio conteo, para que el de U2 A3 no cambie
    ok_antes, fallo_antes = resultados["ok"], resultados["fallo"]
    prueba_tabla_simbolos()
    ok_ts = resultados["ok"] - ok_antes
    total_ts = ok_ts + resultados["fallo"] - fallo_antes
    print(f"\n{'=' * 70}")
    print(f"Tabla de símbolos: {ok_ts}/{total_ts} pruebas correctas")
    print(f"Total general: {resultados['ok']}/{total + total_ts} pruebas correctas")


if __name__ == "__main__":
    main()
