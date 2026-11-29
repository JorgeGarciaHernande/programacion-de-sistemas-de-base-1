from Scanner import Scanner
from TokenTypes import TokenType as T
from error_handler import ErrorHandler
from error_reporter import ErrorReporter
from error_types import (ErrorCode, NivelError, FaseError, ERRORES_LEXICOS,
                         ERRORES_SINTACTICOS, ERRORES_SEMANTICOS)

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


if __name__ == "__main__":
    main()
