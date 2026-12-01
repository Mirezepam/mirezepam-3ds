// Cursor local: la 3DS dibuja el puntero del PC encima del video de la pantalla de arriba.
// El PC solo manda su posicion (5 bytes, ~60 veces/s) en vez de redibujarlo en la imagen:
// se mueve al instante (sin esperar captura + JPEG + Wi-Fi + decodificar) y no gasta video.
//
// "Guardar debajo": antes de pintar el cursor se guardan los pixeles que tapa. Si llega una
// banda de video que pisa el cursor, se borra justo antes y se vuelve a pintar justo despues.
#include <3ds.h>
#include <string.h>

#include "cursor.h"

#define CW 11
#define CH 17
static const char *const FLECHA[CH] = {
	"B..........",
	"BB.........",
	"BWB........",
	"BWWB.......",
	"BWWWB......",
	"BWWWWB.....",
	"BWWWWWB....",
	"BWWWWWWB...",
	"BWWWWWWWB..",
	"BWWWWWWWWB.",
	"BWWWWWBBBBB",
	"BWWBWWB....",
	"BWB.BWWB...",
	"BB..BWWB...",
	"B....BWWB..",
	".....BWWB..",
	"......BB...",
};

static bool activo;             // hay que mostrarlo
static bool pintado;            // esta pintado ahora en el framebuffer
static bool ancho800;
static int cx, cy;              // posicion pedida (pixeles de la pantalla de arriba)
static int px, py, pw;          // donde esta pintado y su ancho real
static u8 debajo[CW * 2 * CH * 3];

static u8 *fb_arriba(int *alto)
{
	u16 w, h;
	u8 *fb = gfxGetFramebuffer(GFX_TOP, GFX_LEFT, &w, &h);
	*alto = h;                  // 400 o 800 (ancho visible)
	return fb;
}

static void borrar(void)
{
	if (!pintado) return;
	int ancho;
	u8 *fb = fb_arriba(&ancho);
	const u8 *s = debajo;
	for (int i = 0; i < pw; i++) {
		int x = px + i;
		if ((unsigned)x >= (unsigned)ancho) { s += CH * 3; continue; }
		for (int j = 0; j < CH; j++, s += 3) {
			int y = py + j;
			if ((unsigned)y >= 240) continue;
			u8 *p = fb + ((x * 240) + (239 - y)) * 3;
			p[0] = s[0]; p[1] = s[1]; p[2] = s[2];
		}
	}
	pintado = false;
}

static void pintar(void)
{
	if (!activo || pintado) return;
	int ancho;
	u8 *fb = fb_arriba(&ancho);
	int ex = ancho800 ? 2 : 1;      // en HD los pixeles son la mitad de anchos
	px = cx; py = cy; pw = CW * ex;
	u8 *s = debajo;
	for (int i = 0; i < pw; i++) {
		int x = px + i;
		if ((unsigned)x >= (unsigned)ancho) { s += CH * 3; continue; }
		for (int j = 0; j < CH; j++, s += 3) {
			int y = py + j;
			if ((unsigned)y >= 240) continue;
			u8 *p = fb + ((x * 240) + (239 - y)) * 3;
			s[0] = p[0]; s[1] = p[1]; s[2] = p[2];
			char c = FLECHA[j][i / ex];
			if (c == 'W') { p[0] = p[1] = p[2] = 0xff; }
			else if (c == 'B') { p[0] = p[1] = p[2] = 0x00; }
		}
	}
	pintado = true;
}

void cursor_reiniciar(bool hd)
{
	pintado = false;            // la pantalla se limpio: lo de "debajo" ya no vale
	ancho800 = hd;
}

void cursor_poner(int x, int y)
{
	bool vis = x > -1000;
	if (vis == activo && x == cx && y == cy && pintado == vis) return;
	int a = pintado ? px : 1 << 30, b = pintado ? px + pw : -1;
	borrar();
	activo = vis;
	cx = x; cy = y;
	pintar();
	if (pintado) { if (px < a) a = px; if (px + pw > b) b = px + pw; }
	if (b > a) {                            // vaciar la cache solo de las columnas tocadas
		int ancho;
		u8 *fb = fb_arriba(&ancho);
		if (a < 0) a = 0;
		if (b > ancho) b = ancho;
		if (b > a) GSPGPU_FlushDataCache(fb + a * 720, (b - a) * 720);
	}
}

void cursor_ocultar(void)
{
	borrar();
	activo = false;
}

// fila/filas: columnas de pantalla [fila, fila+filas). x0/ancho: tramo en la fila rotada
// (fila rotada i = y de pantalla 239 - i).
bool cursor_banda_antes(int fila, int filas, int x0, int ancho)
{
	if (!pintado) return false;
	if (fila >= px + pw || fila + filas <= px) return false;
	int y_ini = 239 - (x0 + ancho - 1), y_fin = 239 - x0;          // [y_ini, y_fin]
	if (y_ini > py + CH - 1 || y_fin < py) return false;
	borrar();
	return true;
}

void cursor_banda_despues(void)
{
	pintar();
}
