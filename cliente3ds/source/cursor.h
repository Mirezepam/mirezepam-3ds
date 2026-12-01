#pragma once
#include <3ds.h>
#include <stdbool.h>

// Cursor del PC dibujado por la 3DS encima del video de arriba (se mueve al instante).
void cursor_reiniciar(bool ancho800);   // tras limpiar/cambiar el modo de la pantalla de arriba
void cursor_poner(int x, int y);        // posicion en pixeles de arriba; x <= -1000 = oculto
void cursor_ocultar(void);
// Alrededor de cada banda de video de arriba: si la banda pisa el cursor, se borra antes
// y se repinta despues (asi lo que hay "debajo" siempre esta al dia).
bool cursor_banda_antes(int fila, int filas, int x0, int ancho);
void cursor_banda_despues(void);
