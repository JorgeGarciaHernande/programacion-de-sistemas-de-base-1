# TopoRed — Analizador Léxico

TopoRed es un lenguaje de dominio específico para describir **topologías de red** de forma declarativa. Este proyecto implementa su **analizador léxico**: lee un programa `.topo` y produce la lista de tokens y la lista de errores léxicos, con línea y columna.

## Información del Curso

- **Materia:** Programación de Sistemas de Base I
- **Institución:** Universidad Autónoma de Tamaulipas — Facultad de Ingeniería Tampico
- **Carrera:** Ingeniería en Sistemas Computacionales
- **Semestre:** 8.° semestre, grupo N (agosto–diciembre 2026)
- **Profesor:** Dante Adolfo Muñoz Quintero

## Integrantes del Equipo

| Nombre | Matrícula |
|---|---|
| García Hernández Jorge Eduardo | 2223330155 |
| Gaytán González Ángel Alejandro | 2183207096 |
| Guzmán Ortega José Emilio | 2223330161 |
| Martínez Azuara Juan Francisco | 2223330157 |

## Descripción del Lenguaje

TopoRed sustituye los diagramas de red hechos a mano por **texto plano versionable**: el usuario declara dispositivos, sus atributos y los enlaces entre ellos. Los verbos van en español (`crear`, `conectar`, `mostrar`) y los equipos con su nombre técnico en inglés (`router`, `switch`, `modem`, `wifi`).

```
# Topologia del Campus Norte escrita en TopoRed
red campus_norte {
    crear router R1 ip "10.0.0.1"
    crear switch SW1 ip "10.0.0.2"
    crear wifi AP1 ssid "FIT_Alumnos" password "uat2026"

    conectar R1 SW1 ancho_de_banda 1 gbps
    conectar SW1 AP1 ancho_de_banda ((1000 / 4) * 2) mbps

    modificar AP1 ssid "FIT_Invitados"
    mostrar dispositivos donde (ancho_de_banda >= 300 mbps y tipo != "pc")
}
```

Reglas principales:
- El bloque `red <nombre> { ... }` agrupa las declaraciones.
- **No distingue mayúsculas de minúsculas**: `CREAR`, `Crear` y `crear` son la misma palabra reservada, y `R1` y `r1` son el mismo dispositivo.
- Las direcciones IP se escriben como cadena: `"10.0.0.1"`.
- Los comentarios empiezan con `#` y llegan hasta el fin de línea (un `#` dentro de una cadena no es comentario).

## Tokens Reconocidos

| Token | Lexemas / patrón |
|---|---|
| `KEYWORD` | Instrucciones `crear conectar eliminar modificar mostrar` · Estructura `red dispositivo dispositivos` · Equipos `router switch modem wifi` · Atributos `ip ssid password ancho_de_banda tipo nombre` · Consulta `donde` · Unidades `kbps mbps gbps` · Lógicos `y o no` |
| `IDENTIFIER` | `[A-Za-z][A-Za-z0-9_]*` que no sea palabra reservada (`R1`, `SW_Piso2`, `servidor_web`) |
| `NUMBER_INT` | `[0-9]+` (`100`, `1024`) |
| `NUMBER_FLOAT` | `[0-9]+\.[0-9]+` (`1.5`, `866.7`) |
| `STRING` | `"[^"\n]*"` (`"10.0.0.1"`, `"FIT_Alumnos"`) |
| `OPERATOR` | Aritméticos `+ - * /` · Relacionales `== != >= <= > <` |
| `DELIMITER` | `{ } ( )` |
| *(se ignoran)* | Comentarios `# ...`, espacios, tabuladores y saltos de línea |

Errores léxicos que detecta:

| Código | Error | Ejemplo |
|---|---|---|
| L001 | Símbolo desconocido | `$`, `;`, `,`, `&` |
| L002 | Identificador inválido | `123abc`, `@R1`, `SW$1`, `AP_Año`, `_pc1` |
| L003 | Número mal formado | `1.2.3`, `100.`, `.5`, `10.0.0.1` sin comillas |
| L004 | Cadena sin cerrar | `"10.0.0.1` |
| L005 | Operador inválido | `=` o `!` sueltos (sugiere `==` / `!=`) |

Las reglas formales están en [`grammar/TopoRed.g4`](grammar/TopoRed.g4) (notación ANTLR 4, como referencia) y en [`src/tokens.py`](src/tokens.py) (expresiones regulares que usa el lexer).

## Estructura

```
proyecto integrador/
├── src/
│   ├── main.py      ← punto de entrada
│   ├── lexer.py     ← lógica central del analizador léxico
│   ├── tokens.py    ← tipos de token, palabras reservadas y regex
│   └── errors.py    ← manejo y reporte de errores léxicos
├── grammar/TopoRed.g4
├── tests/
│   ├── valid/       ← programa1.topo ... programa4.topo
│   ├── invalid/     ← errores1.topo ... errores6.topo (uno por tipo de error)
│   └── salidas/     ← salida .txt generada para cada prueba
├── docs/
│   ├── entregable_final.pdf
│   └── diagrama_automata.png
└── capturas/
```

## Cómo ejecutar

Requisitos: **Python 3.9 o superior**. No usa librerías externas, solo la biblioteca estándar (`re`, `enum`, `dataclasses`, `argparse`).

1. Clonar el repositorio y entrar a la carpeta del proyecto (lleva comillas por el espacio):
   ```
   git clone https://github.com/JorgeGarciaHernande/programacion-de-sistemas-de-base-1.git
   cd programacion-de-sistemas-de-base-1
   cd "proyecto integrador"
   ```
2. Analizar un programa:
   ```
   python src/main.py tests/valid/programa1.topo
   ```
   En Linux o macOS puede ser `python3` en lugar de `python`.
3. Opciones:
   ```
   python src/main.py tests/valid/programa3.topo --detalle           # línea, columna y subcategoría de cada token
   python src/main.py tests/invalid/errores2.topo -o salida.txt       # guarda también la salida en un .txt
   ```

El programa termina con código `0` si no hay errores léxicos, `1` si los hay y `2` si no pudo leer el archivo.

## Ejemplos de uso

**Programa válido** — `python src/main.py tests/valid/programa1.topo`

```
Token List:
1: (KEYWORD, "red")
2: (IDENTIFIER, "campus_norte")
3: (DELIMITER, "{")
4: (KEYWORD, "crear")
5: (KEYWORD, "modem")
...
110: (DELIMITER, "}")

No se encontraron errores léxicos.
```

**Programa con errores** — `python src/main.py tests/invalid/errores2.topo`

```
Token List:
1: (KEYWORD, "red")
2: (DELIMITER, "{")
...

Error List:
Line 2, Column 5: Identificador inválido '2do_piso': un identificador no puede empezar con un dígito.
Line 3, Column 18: Identificador inválido '1R': un identificador no puede empezar con un dígito.
Line 5, Column 42: Identificador inválido '100mbps': un identificador no puede empezar con un dígito (¿quisiste decir '100 mbps', con espacio?).
```

El lexer no se detiene en el primer error: los reporta todos con su línea y columna y sigue analizando. La salida completa de cada prueba está en [`tests/salidas/`](tests/salidas/).

## Documentación

El reporte completo (especificación, implementación, demostración funcional y conclusiones) está en [`docs/entregable_final.pdf`](docs/entregable_final.pdf).

## Licencia

MIT — ver [`LICENSE`](LICENSE).
