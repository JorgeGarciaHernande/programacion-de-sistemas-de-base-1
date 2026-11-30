// =============================================================================
// TopoRed.g4 — Gramática léxica de TopoRed (notación ANTLR 4)
// -----------------------------------------------------------------------------
// Documento de referencia de las reglas léxicas. El analizador se implementó
// a mano en Python (src/tokens.py y src/lexer.py) con las mismas reglas; este
// archivo las expresa en la notación estándar de ANTLR y no se usa para
// generar código.
//
// Correspondencia con las categorías de la Token List:
//   KEYWORD      <- palabras reservadas (INSTRUCCION ... OPERADOR_LOGICO)
//   IDENTIFIER   <- IDENTIFIER
//   NUMBER_INT   <- NUMBER_INT
//   NUMBER_FLOAT <- NUMBER_FLOAT
//   STRING       <- STRING
//   OPERATOR     <- OP_ARITMETICO, OP_RELACIONAL
//   DELIMITER    <- LLAVE_ABRE ... PAR_CIERRA
//
// TopoRed no distingue mayúsculas de minúsculas: cada palabra reservada se
// escribe con fragmentos de una letra ([cC][rR]...). ANTLR resuelve los
// conflictos con dos reglas, igual que el lexer en Python:
//   1. Prefijo más largo: gana la coincidencia más larga.
//   2. A igual longitud, gana la regla que aparece primero; por eso las
//      palabras reservadas van ANTES que IDENTIFIER.
// =============================================================================

lexer grammar TopoRed;

// ---------------------------------------------------------------- Reservadas
// Instrucciones
CREAR           : C R E A R ;
CONECTAR        : C O N E C T A R ;
ELIMINAR        : E L I M I N A R ;
MODIFICAR       : M O D I F I C A R ;
MOSTRAR         : M O S T R A R ;

// Estructura
RED             : R E D ;
DISPOSITIVOS    : D I S P O S I T I V O S ;
DISPOSITIVO     : D I S P O S I T I V O ;

// Tipos de equipo
ROUTER          : R O U T E R ;
SWITCH          : S W I T C H ;
MODEM           : M O D E M ;
WIFI            : W I F I ;

// Atributos
IP              : I P ;
SSID            : S S I D ;
PASSWORD        : P A S S W O R D ;
ANCHO_DE_BANDA  : A N C H O '_' D E '_' B A N D A ;
TIPO            : T I P O ;
NOMBRE          : N O M B R E ;

// Consulta
DONDE           : D O N D E ;

// Unidades de ancho de banda
KBPS            : K B P S ;
MBPS            : M B P S ;
GBPS            : G B P S ;

// Operadores lógicos
Y_LOGICO        : Y ;
O_LOGICO        : O ;
NO_LOGICO       : N O ;

// ------------------------------------------------------------- Constantes
NUMBER_FLOAT    : DIGITO+ '.' DIGITO+ ;          // 1.5  866.7
NUMBER_INT      : DIGITO+ ;                      // 100  1024
STRING          : '"' ~["\r\n]* '"' ;            // "10.0.0.1"  "FIT_Alumnos"

// ---------------------------------------------------------- Identificadores
// Letra inicial seguida de letras, dígitos o '_'. Sin acentos ni ñ.
IDENTIFIER      : LETRA (LETRA | DIGITO | '_')* ;

// --------------------------------------------------------------- Operadores
OP_RELACIONAL   : '==' | '!=' | '>=' | '<=' | '>' | '<' ;
OP_ARITMETICO   : '+' | '-' | '*' | '/' ;

// ------------------------------------------------------------ Delimitadores
LLAVE_ABRE      : '{' ;
LLAVE_CIERRA    : '}' ;
PAR_ABRE        : '(' ;
PAR_CIERRA      : ')' ;

// -------------------------------------------------- Elementos que se ignoran
COMENTARIO      : '#' ~[\r\n]* -> skip ;
ESPACIOS        : [ \t\r\n\f]+ -> skip ;

// --------------------------------------------------- Errores léxicos (L001-L005)
// Se reconocen como tokens propios para poder reportarlos con línea y columna.
// Van al final: solo ganan cuando son más largos que cualquier token válido.
IDENTIFICADOR_INVALIDO                          // L002: 123abc, @R1, SW$1, _pc1
                : DIGITO+ ('.' DIGITO+)? (LETRA | '_') (LETRA | DIGITO | '_')*
                | (LETRA | DIGITO | '_')* ILEGAL (LETRA | DIGITO | '_' | ILEGAL)*
                | '_' (LETRA | DIGITO | '_')*
                ;
NUMERO_MAL_FORMADO                              // L003: 1.2.3  100.  .5
                : DIGITO+ '.' DIGITO+ ('.' DIGITO*)+
                | DIGITO+ '.'
                | '.' DIGITO+
                ;
CADENA_SIN_CERRAR : '"' ~["\r\n]* ;             // L004: "10.0.0.1
OPERADOR_INVALIDO : '=' | '!' ;                 // L005: = o ! sueltos
SIMBOLO_DESCONOCIDO : . ;                       // L001: $ ; , & [ ]

// ---------------------------------------------------------------- Fragmentos
fragment LETRA  : [a-zA-Z] ;
fragment DIGITO : [0-9] ;
fragment ILEGAL : [@$%&?~^|`'\\] | ~[\u0000-\u007F] ;   // incluye á, é, ñ...

fragment A : [aA] ; fragment B : [bB] ; fragment C : [cC] ; fragment D : [dD] ;
fragment E : [eE] ; fragment F : [fF] ; fragment G : [gG] ; fragment H : [hH] ;
fragment I : [iI] ; fragment K : [kK] ; fragment L : [lL] ; fragment M : [mM] ;
fragment N : [nN] ; fragment O : [oO] ; fragment P : [pP] ; fragment R : [rR] ;
fragment S : [sS] ; fragment T : [tT] ; fragment U : [uU] ; fragment V : [vV] ;
fragment W : [wW] ; fragment Y : [yY] ;
