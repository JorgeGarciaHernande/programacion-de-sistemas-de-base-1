from Scanner import Scanner
from TokenTypes import TokenType as T

# =============================================================================
# U2 A2: Práctica Extensión de Validadores Léxicos en Token
# Script de pruebas: todo pasa por Scanner.scan_tokens() y después se
# validan los tokens con los métodos auxiliares de Token.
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

    print("-- Error controlado --")
    try:
        Scanner("avanzar @").scan_tokens()
        verificar("Carácter no reconocido lanza error", False)
    except Exception as e:
        verificar(f"Carácter no reconocido lanza error: {e}", True)


def main():
    demo_clase()
    prueba_operadores()
    prueba_delimitadores()
    prueba_palabras_cierre()
    prueba_integracion()

    total = resultados["ok"] + resultados["fallo"]
    print(f"\n{'=' * 70}")
    print(f"Resultado: {resultados['ok']}/{total} pruebas correctas")
    if resultados["fallo"] == 0:
        print("Análisis léxico completado sin errores.")
    else:
        print("Hay pruebas con fallas, revisa la salida.")


if __name__ == "__main__":
    main()
