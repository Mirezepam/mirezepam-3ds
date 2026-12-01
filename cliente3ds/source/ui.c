#include <string.h>

#include "fuente.h"
#include "ui.h"

// Todo se dibuja en una copia en RAM ("sombra") y nunca en la pantalla que se esta viendo.
// ui_presentar() la pasa al framebuffer de una vez: con doble bufer se cambia en el VBlank
// (cero parpadeo ni lineas a medio pintar, que en una Old 3DS de 268 MHz se notaban mucho).
static u8 sombra_arriba[400 * 240 * 3], sombra_abajo[320 * 240 * 3];
static u8 *fb = sombra_abajo;
static int ancho = 320;     // ancho logico de la pantalla actual (x)
static int pant = 1;        // 0 = arriba, 1 = abajo
static int sucio_x0[2] = { 0, 0 }, sucio_x1[2] = { 400, 320 };   // columnas cambiadas
static bool doble[2];
static bool propia[2] = { true, true };   // false: la pantalla es del video y la UI no la pisa
static u64 t_cambio[2];

static inline void marcar(int x0, int x1)
{
	if (x0 < sucio_x0[pant]) sucio_x0[pant] = x0 < 0 ? 0 : x0;
	if (x1 > sucio_x1[pant]) sucio_x1[pant] = x1 > ancho ? ancho : x1;
}

void ui_destino(gfxScreen_t pantalla)
{
	pant = pantalla == GFX_TOP ? 0 : 1;
	fb = pant ? sombra_abajo : sombra_arriba;
	ancho = pant ? 320 : 400;
}

int ui_ancho(void) { return ancho; }

void ui_doble(gfxScreen_t pantalla, bool si)
{
	int s = pantalla == GFX_TOP ? 0 : 1;
	gfxSetDoubleBuffering(pantalla, si);
	doble[s] = si;
	propia[s] = si;
	if (si) ui_todo_sucio(pantalla);
	else { sucio_x0[s] = s ? 320 : 400; sucio_x1[s] = 0; }   // nada pendiente: no pisar el video
}

void ui_todo_sucio(gfxScreen_t pantalla)
{
	int s = pantalla == GFX_TOP ? 0 : 1;
	sucio_x0[s] = 0;
	sucio_x1[s] = s ? 320 : 400;
}

static inline void pixel(int x, int y, u32 c)
{
	if ((unsigned)x >= (unsigned)ancho || (unsigned)y >= 240) return;
	u8 *p = fb + ((x * 240) + (239 - y)) * 3;
	p[0] = c; p[1] = c >> 8; p[2] = c >> 16;
}

void ui_rect(int x, int y, int w, int h, u32 c)
{
	if (x < 0) { w += x; x = 0; }
	if (y < 0) { h += y; y = 0; }
	if (x + w > ancho) w = ancho - x;
	if (y + h > 240) h = 240 - y;
	if (w <= 0 || h <= 0) return;
	marcar(x, x + w);
	u8 b = c, g = c >> 8, r = c >> 16;
	for (int i = x; i < x + w; i++) {
		u8 *p = fb + ((i * 240) + (239 - (y + h - 1))) * 3;   // cada columna es contigua en memoria
		for (int j = 0; j < h; j++, p += 3) { p[0] = b; p[1] = g; p[2] = r; }
	}
}

void ui_borde(int x, int y, int w, int h, u32 c)
{
	ui_rect(x, y, w, 1, c);
	ui_rect(x, y + h - 1, w, 1, c);
	ui_rect(x, y, 1, h, c);
	ui_rect(x + w - 1, y, 1, h, c);
}

// sangria de la fila k (0 = borde) para un radio r: esquina "pixelada" redonda
static int sangria(int k, int r)
{
	int d = r - k;
	int dentro = 0;
	while ((dentro + 1) * (dentro + 1) + d * d <= r * r + r) dentro++;
	return r - dentro;
}

void ui_redondeado(int x, int y, int w, int h, int r, u32 c)
{
	if (r * 2 > h) r = h / 2;
	if (r * 2 > w) r = w / 2;
	ui_rect(x, y + r, w, h - 2 * r, c);
	for (int k = 0; k < r; k++) {
		int s = sangria(k, r);
		ui_rect(x + s, y + k, w - 2 * s, 1, c);
		ui_rect(x + s, y + h - 1 - k, w - 2 * s, 1, c);
	}
}

// pastilla rellena solo entre las columnas [x0, x1) (para pintar cada mitad de otro color)
static void capsula_tramo(int x, int y, int w, int h, int x0, int x1, u32 c)
{
	int r = h / 2;
	for (int k = 0; k < h; k++) {
		int kk = k < r ? k : h - 1 - k;
		int s = kk < r ? sangria(kk, r) : 0;
		int a = x + s, b = x + w - s;
		if (a < x0) a = x0;
		if (b > x1) b = x1;
		if (b > a) ui_rect(a, y + k, b - a, 1, c);
	}
}

void ui_capsula(int x, int y, int w, int h, int parte, u32 ci, u32 cd, u32 borde, int grosor)
{
	capsula_tramo(x, y, w, h, x, x + w, borde);
	int g = grosor;
	int xi = x + g, wi = w - 2 * g, yi = y + g, hi = h - 2 * g;
	int corte = x + parte;
	capsula_tramo(xi, yi, wi, hi, xi, corte, ci);
	capsula_tramo(xi, yi, wi, hi, corte, xi + wi, cd);
	if (ci != cd && parte > g && parte < w - g) ui_rect(corte - g / 2, y, g, h, borde);   // union de las dos mitades
}

void ui_capsula_sombra(int x, int y, int w, int h)
{
	capsula_tramo(x, y + 2, w, h, x, x + w, UI_SOMBRA);
}

void ui_blister(int x, int y, int w, int h)
{
	ui_redondeado(x, y, w, h, 12, UI_BLISTER_BD);
	ui_redondeado(x + 2, y + 2, w - 4, h - 4, 11, UI_BLISTER);
}

void ui_rayas_v(int x, int y, int w, int h, u32 c1, u32 c2, int paso)
{
	for (int i = 0; i < w; i += paso)
		ui_rect(x + i, y, (i + paso > w) ? w - i : paso, h, ((i / paso) & 1) ? c2 : c1);
}

void ui_punteada(int x, int y, int w, u32 c)
{
	for (int i = 0; i < w; i += 6) ui_rect(x + i, y, (i + 3 > w) ? w - i : 3, 2, c);
}

void ui_triangulo(int x, int y, int alto, bool derecha, u32 c)
{
	int mitad = alto / 2;
	for (int j = 0; j <= alto; j++) {
		int d = j - mitad;
		if (d < 0) d = -d;
		int largo = mitad - d + 1;            // mas largo en el centro: punta hacia el lado
		if (derecha) ui_rect(x, y + j, largo, 1, c);
		else ui_rect(x + mitad + 1 - largo, y + j, largo, 1, c);
	}
}

void ui_flecha_v(int x, int y, int alto, bool arriba, u32 c)
{
	for (int k = 0; k < alto; k++) {
		int fila = arriba ? k : alto - 1 - k;
		ui_rect(x - k, y + fila, 2 * k + 1, 1, c);
	}
}

void ui_pastilla_pixel(int x, int y, int e)
{
	static const char *dibujo[10] = {
		"..OOOOOOOOOOOOOO..",
		".OAAAAAAABBBBBBBO.",
		"OABBBAAAAWWWWWWWWO",
		"OAWAAAAAAWWWWWWWWO",
		"OAAAAAAAAWWWWWWWWO",
		"OAAAAAAAAWWWWWWWWO",
		"OAAAAAAAAWWWWWWWWO",
		"OAAAAAAAAWWWWWWWWO",
		".OAAAAAAAWWWWWWWO.",
		"..OOOOOOOOOOOOOO..",
	};
	for (int j = 0; j < 10; j++)
		for (int i = 0; i < 18; i++) {
			char ch = dibujo[j][i];
			u32 c = ch == 'O' ? UI_MARINO : ch == 'A' ? UI_CIELO : ch == 'B' ? UI_BLANCO : ch == 'W' ? UI_BLANCO : 0;
			if (ch == '.') continue;
			if (ch == 'B' && j == 1) c = UI_CIELO;          // borde superior de la mitad blanca
			ui_rect(x + i * e, y + j * e, e, e, c);
		}
}

void ui_interruptor(int x, int y, bool on)
{
	// pastilla: encendida = mitad derecha azul; apagada = mitad izquierda gris
	ui_capsula(x, y, 40, 20, 20, on ? UI_BLANCO : UI_GRIS_CLARO, on ? UI_AZUL : UI_BLANCO, UI_MARINO, 2);
}

// ----------------------------------------------------------------- texto ----
static int buscar(u32 cp)
{
	int a = 0, b = FUENTE_N - 1;
	while (a <= b) {
		int m = (a + b) / 2;
		if (fuente_cp[m] == cp) return m;
		if (fuente_cp[m] < cp) a = m + 1; else b = m - 1;
	}
	return -1;
}

static u32 utf8(const char **ps)
{
	const unsigned char *s = (const unsigned char *)*ps;
	u32 c = *s++;
	if (c >= 0xF0 && s[0] && s[1] && s[2]) { c = ((c & 7) << 18) | ((s[0] & 63) << 12) | ((s[1] & 63) << 6) | (s[2] & 63); s += 3; }
	else if (c >= 0xE0 && s[0] && s[1]) { c = ((c & 15) << 12) | ((s[0] & 63) << 6) | (s[1] & 63); s += 2; }
	else if (c >= 0xC0 && s[0]) { c = ((c & 31) << 6) | (s[0] & 63); s += 1; }
	*ps = (const char *)s;
	return c;
}

static int glifo(u32 cp)
{
	int g = buscar(cp);
	if (g < 0) g = buscar('?');
	return g;
}

void ui_texto(int x, int y, const char *s, u32 c, int escala)
{
	if (escala < 1) escala = 1;
	while (*s) {
		int g = glifo(utf8(&s));
		if (g < 0) continue;
		marcar(x, x + 16 * escala);
		const u16 *f = fuente_bits[g];
		for (int r = 0; r < FUENTE_ALTO; r++) {
			u16 b = f[r];
			if (!b) continue;
			for (int k = 0; k < 16; k++)
				if (b & (0x8000 >> k)) {
					if (escala == 1) pixel(x + k, y + r, c);
					else ui_rect(x + k * escala, y + r * escala, escala, escala, c);
				}
		}
		x += fuente_ancho[g] * escala;
	}
}

int ui_ancho_texto(const char *s, int escala)
{
	int w = 0;
	while (*s) {
		int g = glifo(utf8(&s));
		if (g >= 0) w += fuente_ancho[g];
	}
	return w * (escala < 1 ? 1 : escala);
}

void ui_texto_centrado(int x, int y, int w, int h, const char *s, u32 c, int escala)
{
	if (escala < 1) escala = 1;
	ui_texto(x + (w - ui_ancho_texto(s, escala)) / 2, y + (h - FUENTE_ALTO * escala) / 2, s, c, escala);
}

void ui_texto_der(int xder, int y, const char *s, u32 c, int escala)
{
	ui_texto(xder - ui_ancho_texto(s, escala), y, s, c, escala);
}

static int parrafo(int x, int y, int w, const char *s, u32 c, int max_lineas, int inter, bool centrar);

int ui_parrafo(int x, int y, int w, const char *s, u32 c, int max_lineas, int inter)
{
	return parrafo(x, y, w, s, c, max_lineas, inter, false);
}

int ui_parrafo_centrado(int x, int y, int w, const char *s, u32 c, int max_lineas, int inter)
{
	return parrafo(x, y, w, s, c, max_lineas, inter, true);
}

static int parrafo(int x, int y, int w, const char *s, u32 c, int max_lineas, int inter, bool centrar)
{
	char linea[160];
	int n = 0;
	while (*s && n < max_lineas) {
		// avanzar caracter a caracter hasta llenar el ancho; cortar en el ultimo espacio
		const char *p = s, *corte = NULL;
		int ancho_l = 0;
		while (*p) {
			const char *q = p;
			u32 cp = utf8(&q);
			int g = glifo(cp);
			int a = g >= 0 ? fuente_ancho[g] : 0;
			if (ancho_l + a > w) break;
			ancho_l += a;
			if (cp == ' ') corte = p;
			if (cp >= 0x3000) corte = q;               // en japones se puede cortar en cualquier letra
			p = q;
		}
		const char *fin = *p ? (corte && corte > s ? corte : p) : p;
		int len = (int)(fin - s);
		if (len >= (int)sizeof(linea)) len = sizeof(linea) - 1;
		memcpy(linea, s, len);
		linea[len] = 0;
		ui_texto(centrar ? x + (w - ui_ancho_texto(linea, 1)) / 2 : x, y + n * inter, linea, c, 1);
		n++;
		s = fin;
		while (*s == ' ') s++;
	}
	return n;
}

// ------------------------------------------------------------ controles ----
int ui_segmento_en(int x, int w, int n, int tx)
{
	int i = (tx - x) * n / w;
	return i < 0 ? 0 : i >= n ? n - 1 : i;
}

void ui_icono_pantallas(int cx, int cy, int modo, u32 c)
{
	// mini 3DS: pantalla de arriba 20x10 y la de abajo 14x9; rellena = ahi se ve el PC
	bool arriba = modo != 1, abajo = modo != 0;
	ui_borde(cx - 10, cy - 11, 20, 10, c);
	if (arriba) ui_rect(cx - 8, cy - 9, 16, 6, c);
	ui_borde(cx - 7, cy + 1, 14, 9, c);
	if (abajo) ui_rect(cx - 5, cy + 3, 10, 5, c);
	else { ui_rect(cx - 4, cy + 4, 3, 2, c); ui_rect(cx + 1, cy + 4, 3, 2, c); }   // panel: botoncitos
}

void ui_segmentos(int x, int y, int w, int h, const char *const *ops, int n, int sel)
{
	// contorno de pastilla y cada segmento separado por una linea
	capsula_tramo(x, y, w, h, x, x + w, UI_MARINO);
	for (int i = 0; i < n; i++) {
		int a = x + 2 + (w - 4) * i / n, b = x + 2 + (w - 4) * (i + 1) / n;
		capsula_tramo(x + 2, y + 2, w - 4, h - 4, a, b, i == sel ? UI_AZUL : UI_BLANCO);
		if (i > 0) ui_rect(a, y, 2, h, UI_MARINO);
		u32 tinta = i == sel ? UI_BLANCO : UI_AZUL_OSC;
		if (ops[i][0] >= 1 && ops[i][0] <= 3)          // bytes 1..3: icono de pantallas
			ui_icono_pantallas(a + (b - a) / 2, y + h / 2, ops[i][0] - 1, tinta);
		else
			ui_texto_centrado(a, y, b - a, h, ops[i], tinta, 1);
	}
}

void ui_pasos(int x, int y, int w, int h, const char *valor)
{
	int lado = h + 6;
	ui_capsula(x, y, w, h, lado, UI_AZUL_CLARO, UI_BLANCO, UI_AZUL_OSC, 2);
	capsula_tramo(x + 2, y + 2, w - 4, h - 4, x + w - lado, x + w - 2, UI_AZUL_CLARO);
	ui_rect(x + w - lado - 1, y, 2, h, UI_AZUL_OSC);
	ui_rect(x + lado / 2 - 3, y + h / 2 - 1, 8, 2, UI_BLANCO);                      // -
	ui_rect(x + w - lado / 2 - 4, y + h / 2 - 1, 8, 2, UI_BLANCO);                  // +
	ui_rect(x + w - lado / 2 - 1, y + h / 2 - 4, 2, 8, UI_BLANCO);
	ui_texto_centrado(x + lado, y, w - 2 * lado, h, valor, UI_AZUL_OSC, 1);
}

void ui_presentar(void)
{
	bool hubo[2] = { false, false };
	for (int s = 0; s < 2; s++) {
		if (!propia[s]) { sucio_x0[s] = s ? 320 : 400; sucio_x1[s] = 0; continue; }
		if (sucio_x1[s] <= sucio_x0[s]) continue;
		gfxScreen_t scr = s ? GFX_BOTTOM : GFX_TOP;
		u16 w, h;
		u8 *dst = gfxGetFramebuffer(scr, GFX_LEFT, &w, &h);
		int anch = s ? 320 : 400;
		const u8 *src = s ? sombra_abajo : sombra_arriba;
		if (h == anch) {            // (arriba en modo 800 px es video: no se toca)
			if (doble[s]) {
				// el bufer de atras se mostro hasta el ultimo VBlank: esperar si se acaba de cambiar
				if (osGetTime() - t_cambio[s] < 17) gspWaitForVBlank();
				memcpy(dst, src, anch * 240 * 3);
			} else {
				int x0 = sucio_x0[s], x1 = sucio_x1[s];
				memcpy(dst + x0 * 720, src + x0 * 720, (x1 - x0) * 720);   // columnas contiguas
			}
			hubo[s] = true;
		}
		sucio_x0[s] = anch;
		sucio_x1[s] = 0;
	}
	if (!hubo[0] && !hubo[1]) return;
	gfxFlushBuffers();
	for (int s = 0; s < 2; s++)
		if (hubo[s] && doble[s]) {
			gfxScreenSwapBuffers(s ? GFX_BOTTOM : GFX_TOP, false);
			t_cambio[s] = osGetTime();
		}
}

void ui_parche(int x, int y, int w, int h)
{
	// copia un rectangulo de la sombra de abajo a la pantalla de abajo (sobre el video del PC)
	u16 fw, fh;
	u8 *dst = gfxGetFramebuffer(GFX_BOTTOM, GFX_LEFT, &fw, &fh);
	if (fh != 320) return;
	ui_parche_en(dst, x, y, w, h);
}

void ui_parche_en(u8 *dst, int x, int y, int w, int h)
{
	// el color UI_TRANSPARENTE no se copia: deja ver el video (esquinas redondas)
	for (int i = x < 0 ? 0 : x; i < x + w && i < 320; i++) {
		int off = ((i * 240) + (239 - (y + h - 1))) * 3;
		const u8 *s = sombra_abajo + off;
		u8 *d = dst + off;
		for (int j = 0; j < h; j++, s += 3, d += 3)
			if (!(s[0] == 0xff && s[1] == 0x00 && s[2] == 0xff)) { d[0] = s[0]; d[1] = s[1]; d[2] = s[2]; }
	}
}
