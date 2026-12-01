#pragma once
#include <3ds.h>
#include <stddef.h>

void video_iniciar(void);
void video_fin(void);
// Ambas pantallas en BGR8; la de arriba sin doble bufer (video directo). ancho800: 800x240 (HD)
void video_modo_stream(bool ancho800);
// Pantalla de abajo = video del PC (sin doble bufer, en negro hasta que llegue imagen)
void video_abajo_directo(void);
// Decodifica una banda JPEG (240 x filas) en la fila 'fila' del framebuffer rotado.
int  video_decodificar(gfxScreen_t pantalla, int fila, int filas, const u8 *jpg, size_t n);
// Igual, solo el recorte [x0, x0+ancho) de esas filas, y en el bufer que se diga con el mismo formato que el framebuffer (240 x h, BGR)
int  video_decodificar_en(u8 *destino, int h, int fila, int filas, int x0, int ancho, const u8 *jpg, size_t n);
// Muestra lo decodificado. abajo: tambien la pantalla de abajo (modo Ver PC)
void video_presentar(bool abajo);
