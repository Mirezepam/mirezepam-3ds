#pragma once
// Dibujo por software sobre los framebuffers BGR8 de la 3DS (sin GPU: barato en la Old 3DS).
// Estilo "caja de medicamento": blanco y azules, botones con forma de pastilla.
#include <3ds.h>
#include <stdbool.h>

// Paleta 0xRRGGBB
#define UI_BLANCO     0xffffff
#define UI_AZUL       0x1e5aa8
#define UI_AZUL_OSC   0x123d78
#define UI_MARINO     0x0b2a57
#define UI_AZUL_CLARO 0x3d8bd9
#define UI_CIELO      0x8ec1f2
#define UI_CELESTE    0xcfe3f8
#define UI_CELESTE2   0xeef3f9
#define UI_BLISTER    0xdde5ef
#define UI_BLISTER_BD 0xc5d2e1
#define UI_TINTA      0x14365f
#define UI_GRIS       0x5e7a9c
#define UI_GRIS_CLARO 0xb4c3d6
#define UI_ROJO       0xc8424f
#define UI_ROJO_OSC   0x7e1e29
#define UI_VERDE      0x2f9e62
#define UI_VERDE_OSC  0x1e5f3d
#define UI_AMBAR      0xf2b632
#define UI_SOMBRA     0xbccbdd
#define UI_TRANSPARENTE 0xff00ff   // solo para ui_parche

void ui_destino(gfxScreen_t pantalla);        // a partir de aqui se dibuja en esa pantalla
int  ui_ancho(void);                          // 400 (arriba) o 320 (abajo)
void ui_rect(int x, int y, int w, int h, u32 c);
void ui_borde(int x, int y, int w, int h, u32 c);
void ui_redondeado(int x, int y, int w, int h, int r, u32 c);
void ui_rayas_v(int x, int y, int w, int h, u32 c1, u32 c2, int paso);   // franjas verticales
void ui_punteada(int x, int y, int w, u32 c);                            // linea discontinua (perforacion)
void ui_triangulo(int x, int y, int alto, bool derecha, u32 c);          // > o <
void ui_flecha_v(int x, int y, int alto, bool arriba, u32 c);            // ^ o v

// Texto UTF-8 (latino, espanol y japones). escala 1 = 16 px de alto.
void ui_texto(int x, int y, const char *s, u32 c, int escala);
int  ui_ancho_texto(const char *s, int escala);
void ui_texto_centrado(int x, int y, int w, int h, const char *s, u32 c, int escala);
void ui_texto_der(int xder, int y, const char *s, u32 c, int escala);
// Texto partido en lineas que caben en 'w'. Devuelve cuantas lineas uso.
int  ui_parrafo(int x, int y, int w, const char *s, u32 c, int max_lineas, int interlineado);
int  ui_parrafo_centrado(int x, int y, int w, const char *s, u32 c, int max_lineas, int interlineado);

// ---- piezas del estilo
// Pastilla de dos colores: 'parte' px a la izquierda en color 'ci', el resto en 'cd'.
void ui_capsula(int x, int y, int w, int h, int parte, u32 ci, u32 cd, u32 borde, int grosor);
void ui_blister(int x, int y, int w, int h);
// sombra suave de 2 px debajo de una pastilla (relieve)
void ui_capsula_sombra(int x, int y, int w, int h);
void ui_pastilla_pixel(int x, int y, int escala);       // icono de pastilla pixelada (18x10 * escala)
void ui_interruptor(int x, int y, bool on);             // 40x20, pastilla mitad azul
// Mini 3DS con la(s) pantalla(s) donde se ve el PC rellenas. modo: 0 arriba, 1 abajo, 2 ambas
void ui_icono_pantallas(int cx, int cy, int modo, u32 c);
// Selector por segmentos (una opcion que empieza por el byte 1, 2 o 3 dibuja ui_icono_pantallas) en forma de pastilla. Devuelve nada; usar ui_segmento_en() para el toque.
void ui_segmentos(int x, int y, int w, int h, const char *const *ops, int n, int sel);
int  ui_segmento_en(int x, int w, int n, int tx);
// Selector - valor +   (ancho total w)
void ui_pasos(int x, int y, int w, int h, const char *valor);
// Pasa lo dibujado a las pantallas (solo lo que cambio). Sin parpadeo.
void ui_presentar(void);
// si: la UI es duena de esa pantalla (doble bufer, sin parpadeo).
// no: la pantalla es del video del PC (sin doble bufer) y ui_presentar() no la toca.
void ui_doble(gfxScreen_t pantalla, bool si);
void ui_todo_sucio(gfxScreen_t pantalla);
// Copia un trozo de lo dibujado abajo directamente a la pantalla (encima del video)
void ui_parche(int x, int y, int w, int h);
void ui_parche_en(u8 *destino, int x, int y, int w, int h);   // igual, en un bufer 240x320 propio
