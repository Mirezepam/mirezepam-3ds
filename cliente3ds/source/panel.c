// Panel de control de la pantalla de abajo: trackpad, rueda, clics y atajos de teclado.
// Se dibuja en la 3DS (no viaja por la red), asi responde al instante y ahorra Wi-Fi.
#include <3ds.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

#include "panel.h"
#include "textos.h"
#include "ui.h"

// ----------------------------------------------------------- botones ----
enum { T_COMBO, T_RATON, T_ACCION, T_PAGINA, T_LOCAL, T_ATAJO };   // T_LOCAL: lo resuelve el panel
enum { E_BLANCO, E_AZUL, E_ROJO };      // estilo de la pastilla

typedef struct {
	s16 x, y, w, h;
	s16 texto;      // id de textos_def.h (negativo: icono)
	u8 tipo;
	u8 n;           // T_COMBO: cuantas teclas
	u8 v[3];        // teclas virtuales / bit de raton / accion / pagina
	u8 estilo;
} Boton;

#define VK_CTRL 0x11
#define VK_SHIFT 0x10
#define VK_ALT 0x12
#define CMD(x) (PANEL_CMD + (x))
#define I_CLIC_IZQ -1
#define I_CLIC_DER -2
#define I_ZOOM_MAS -3
#define I_ZOOM_MENOS -4
#define I_MODO_PAD -5          // selector Trackpad | Stick
#define I_ATAJO -6             // boton de atajo del usuario (v[0] = indice)

// Medidas pensadas para que todas las etiquetas quepan en ingles, espanol y japones
// (el texto mas largo mide 91 px). Cada boton deja 2 px abajo para su sombra.

// Pagina 0: raton
static const Boton pag0[] = {
	{   2, 20, 84, 30, T_P_TECLADO, T_ACCION, 0, { PANEL_TECLADO }, E_AZUL },
	{  86, 20, 80, 30, T_P_BUSCAR,  T_ACCION, 0, { PANEL_BUSCAR }, E_AZUL },
	{ 166, 20, 74, 30, T_P_ENTER,   T_COMBO, 1, { 0x0D }, E_BLANCO },
	{ 240, 20, 78, 30, T_P_BORRAR,  T_COMBO, 1, { 0x08 }, E_BLANCO },
	{   2, 206, 52, 34, I_CLIC_IZQ, T_RATON, 0, { 1 }, E_BLANCO },
	{  54, 206, 52, 34, I_CLIC_DER, T_RATON, 0, { 2 }, E_BLANCO },
	{ 106, 206, 72, 34, T_P_COPIAR, T_COMBO, 2, { VK_CTRL, 'C' }, E_BLANCO },
	{ 178, 206, 68, 34, T_P_PEGAR,  T_COMBO, 2, { VK_CTRL, 'V' }, E_BLANCO },
	{ 246, 206, 72, 34, T_P_MAS,    T_PAGINA, 0, { 1 }, E_AZUL },
	{ 272, 114, 46, 30, I_ZOOM_MAS,   T_ACCION, 0, { CMD(CMD_ZOOM_MAS) }, E_AZUL },
	{ 272, 144, 46, 30, I_ZOOM_MENOS, T_ACCION, 0, { CMD(CMD_ZOOM_MENOS) }, E_AZUL },
	{ 272, 174, 46, 30, T_P_ESC,      T_COMBO, 1, { 0x1B }, E_BLANCO },
	{  36,  57, 200, 24, I_MODO_PAD,   T_LOCAL, 0, { 0 }, E_BLANCO },   // encima del trackpad
};

// Paginas 1 y 2: cuadricula de 3 columnas de 106 px
#define CEL(col, fila, alto) 1 + (col) * 106, 20 + (fila) * (alto), 106, (alto)
// Pagina 1: teclas y atajos (7 filas de 31 px)
static const Boton pag1[] = {
	{ CEL(0, 0, 31), T_TAB_TXT,      T_COMBO, 1, { 0x09 }, E_BLANCO },
	{ CEL(1, 0, 31), T_ALTTAB_TXT,   T_COMBO, 2, { VK_ALT, 0x09 }, E_BLANCO },
	{ CEL(2, 0, 31), T_P_DESHACER,   T_COMBO, 2, { VK_CTRL, 'Z' }, E_BLANCO },
	{ CEL(0, 1, 31), T_P_SUPR,       T_COMBO, 1, { 0x2E }, E_BLANCO },
	{ CEL(1, 1, 31), T_P_SELEC,      T_COMBO, 2, { VK_CTRL, 'A' }, E_BLANCO },
	{ CEL(2, 1, 31), T_P_GUARDAR,    T_COMBO, 2, { VK_CTRL, 'S' }, E_BLANCO },
	{ CEL(0, 2, 31), T_F5_TXT,       T_COMBO, 1, { 0x74 }, E_BLANCO },
	{ CEL(1, 2, 31), T_ALTF4_TXT,    T_COMBO, 2, { VK_ALT, 0x73 }, E_BLANCO },
	{ CEL(2, 2, 31), T_WIN_TXT,      T_COMBO, 1, { 0x5B }, E_BLANCO },
	{ CEL(0, 3, 31), T_P_WEB,        T_ACCION, 0, { PANEL_WEB }, E_AZUL },
	{ CEL(1, 3, 31), T_P_REPAG,      T_COMBO, 1, { 0x21 }, E_BLANCO },
	{ CEL(2, 3, 31), T_P_AVPAG,      T_COMBO, 1, { 0x22 }, E_BLANCO },
	{ CEL(0, 4, 31), T_VOLMENOS_TXT, T_COMBO, 1, { 0xAE }, E_BLANCO },
	{ CEL(1, 4, 31), T_VOLMAS_TXT,   T_COMBO, 1, { 0xAF }, E_BLANCO },
	{ CEL(2, 4, 31), T_P_SILENCIO,   T_COMBO, 1, { 0xAD }, E_BLANCO },
	{ CEL(0, 5, 31), T_P_PLAY,       T_COMBO, 1, { 0xB3 }, E_BLANCO },
	{ CEL(1, 5, 31), T_P_TAREAS,     T_COMBO, 3, { VK_CTRL, VK_SHIFT, 0x1B }, E_BLANCO },
	{ CEL(2, 5, 31), T_P_ESCRITORIO, T_COMBO, 2, { 0x5B, 'D' }, E_BLANCO },
	{ CEL(0, 6, 31), T_P_MIOS,       T_PAGINA, 0, { 3 }, E_AZUL },
	{ CEL(1, 6, 31), T_P_AJUSTES,    T_PAGINA, 0, { 2 }, E_AZUL },
	{ CEL(2, 6, 31), T_P_VOLVER,     T_PAGINA, 0, { 0 }, E_AZUL },
};

// Pagina 2: ajustes de la sesion (5 filas de 36 px + franja de informacion)
static const Boton pag2[] = {
	{ CEL(0, 0, 36), T_P_VISTA,       T_ACCION, 0, { CMD(CMD_VISTA) }, E_AZUL },
	{ CEL(1, 0, 36), T_P_MODO,        T_ACCION, 0, { CMD(CMD_MODO) }, E_AZUL },
	{ CEL(2, 0, 36), T_P_GATILLOS,    T_ACCION, 0, { CMD(CMD_PERFIL) }, E_AZUL },
	{ CEL(0, 1, 36), T_P_MONITOR,     T_ACCION, 0, { CMD(CMD_MONITOR) }, E_AZUL },
	{ CEL(1, 1, 36), T_P_CAL_MENOS,   T_ACCION, 0, { CMD(CMD_CALIDAD_MENOS) }, E_AZUL },
	{ CEL(2, 1, 36), T_P_CAL_MAS,     T_ACCION, 0, { CMD(CMD_CALIDAD_MAS) }, E_AZUL },
	{ CEL(0, 2, 36), T_P_QAUTO,       T_ACCION, 0, { CMD(CMD_CALIDAD_AUTO) }, E_AZUL },
	{ CEL(1, 2, 36), T_P_REFRESCAR,   T_ACCION, 0, { CMD(CMD_REFRESCAR) }, E_AZUL },
	{ CEL(2, 2, 36), T_P_HD,          T_ACCION, 0, { PANEL_HD }, E_AZUL },
	{ CEL(0, 3, 36), T_P_SENS_MENOS,  T_ACCION, 0, { PANEL_SENS, 0 }, E_AZUL },
	{ CEL(1, 3, 36), T_P_SENS_MAS,    T_ACCION, 0, { PANEL_SENS, 1 }, E_AZUL },
	{ CEL(2, 3, 36), T_P_AMBAS,       T_ACCION, 0, { PANEL_VER_PC }, E_AZUL },
	{ CEL(0, 4, 36), T_P_SOLO_ABAJO,  T_ACCION, 0, { PANEL_SOLO_ABAJO }, E_AZUL },
	{ CEL(1, 4, 36), T_P_SALIR,       T_ACCION, 0, { PANEL_DESCONECTAR }, E_ROJO },
	{ CEL(2, 4, 36), T_P_VOLVER,      T_PAGINA, 0, { 1 }, E_AZUL },
};

// Pagina 3: los atajos del usuario (se crean en la app del PC)
#define ATJ(i) 2 + ((i) % 2) * 159, 20 + ((i) / 2) * 42, 157, 42, I_ATAJO, T_ATAJO, 0, { (i) }, E_BLANCO
static const Boton pag3[] = {
	{ ATJ(0) }, { ATJ(1) }, { ATJ(2) }, { ATJ(3) }, { ATJ(4) }, { ATJ(5) }, { ATJ(6) }, { ATJ(7) },
	{ 214, 196, 104, 40, T_P_VOLVER, T_PAGINA, 0, { 1 }, E_AZUL },
};

static const Boton *paginas[4] = { pag0, pag1, pag2, pag3 };
static const int n_botones[4] = {
	sizeof(pag0) / sizeof(Boton), sizeof(pag1) / sizeof(Boton), sizeof(pag2) / sizeof(Boton),
	sizeof(pag3) / sizeof(Boton)
};

static char atajos[8][16];
static int n_atajos;
static bool modo_stick;                 // la zona del trackpad es el joystick derecho
static int stick_x, stick_y;
static int stick_ox, stick_oy;          // donde se apoyo el dedo (centro del joystick)
#define STICK_RADIO 40

// zonas de la pagina 0
#define PAD_X 2
#define PAD_Y 52
#define PAD_W 268
#define PAD_H 152
#define RUEDA_X 272
#define RUEDA_W 46
#define RUEDA_H 60          // debajo van Z+, Z- y Esc

// ------------------------------------------------------------ estado ----
static int pagina;
static int pulsado = -1;
static bool sucio_todo = true, sucio_barra = true;
static int sucio_boton[2] = { -1, -1 };    // solo repintar estos botones (sin repintar todo)

static void marcar_boton(int i)
{
	if (sucio_boton[0] < 0) sucio_boton[0] = i;
	else if (sucio_boton[0] != i) sucio_boton[1] = i;
}
static char estado_txt[48] = "";
static int fps_actual = -1;
static int bateria = -1, wifi = -1;
static bool cargando;
static int sens = 3;            // sensibilidad del trackpad 1..5

enum { Z_NADA, Z_BOTON, Z_PAD, Z_RUEDA };
static int zona;
static float fx, fy;            // posicion filtrada del dedo
static float acc_x, acc_y, acc_rueda;
static int mov_total;
static u64 t_toque, t_ultimo_tap, t_envio;
static bool arrastrando;
static u8 botones;              // estado de botones del raton enviado al PC
static int rueda_pend;

void panel_iniciar(int sensibilidad, bool stick)
{
	pagina = 0;
	modo_stick = stick;
	stick_x = stick_y = 0;
	pulsado = -1;
	zona = Z_NADA;
	acc_x = acc_y = acc_rueda = 0;
	rueda_pend = 0;
	botones = 0;
	arrastrando = false;
	fps_actual = -1;
	sens = sensibilidad < 1 ? 1 : sensibilidad > 5 ? 5 : sensibilidad;
	snprintf(estado_txt, sizeof(estado_txt), "%s", tr(T_CONECTAR));
	panel_invalidar();
}

void panel_pagina(int p) { pagina = p >= 0 && p < 4 ? p : 0; sucio_todo = true; }

void panel_stick(int *x, int *y) { *x = stick_x; *y = stick_y; }

void panel_atajos(const u8 *m, size_t n)
{
	n_atajos = 0;
	if (n < 2) return;
	size_t p = 2;
	for (int i = 0; i < m[1] && i < 8 && p < n; i++) {
		size_t l = m[p++];
		if (p + l > n) break;
		if (l > 15) l = 15;
		memcpy(atajos[i], m + p, l);
		atajos[i][l] = 0;
		p += m[p - 1];
		n_atajos = i + 1;
	}
	if (pagina == 3) sucio_todo = true;
}

void panel_invalidar(void) { sucio_todo = sucio_barra = true; ui_todo_sucio(GFX_BOTTOM); }
int  panel_sensibilidad(void) { return sens; }

void panel_estado(const char *txt, size_t n)
{
	if (n >= sizeof(estado_txt)) n = sizeof(estado_txt) - 1;
	memcpy(estado_txt, txt, n);
	estado_txt[n] = 0;
	sucio_barra = true;

}

void panel_fps(int fps)
{
	if (fps != fps_actual) { fps_actual = fps; sucio_barra = true; }
}

void panel_sistema(int bat, bool carga, int wf)
{
	if (bat != bateria || carga != cargando || wf != wifi) {
		bateria = bat; cargando = carga; wifi = wf;
		sucio_barra = true;
	}
}

// --------------------------------------------------------------- red ----
static void enviar_raton(Conexion *c)
{
	int dx = (int)acc_x, dy = (int)acc_y;
	acc_x -= dx; acc_y -= dy;
	if (dx > 32767) dx = 32767;
	if (dx < -32767) dx = -32767;
	if (dy > 32767) dy = 32767;
	if (dy < -32767) dy = -32767;
	int r = rueda_pend;
	rueda_pend = 0;
	u8 m[7] = { M_RATON, (u8)dx, (u8)(dx >> 8), (u8)dy, (u8)(dy >> 8), (u8)(s8)r, botones };
	con_enviar(c, m, sizeof(m));
	t_envio = osGetTime();
}

static void enviar_combo(Conexion *c, const Boton *b)
{
	u8 m[2 + 3] = { M_COMBO, b->n };
	memcpy(m + 2, b->v, b->n);
	con_enviar(c, m, 2 + b->n);
}

static void cambiar_botones(Conexion *c, u8 nuevos)
{
	if (nuevos == botones) return;
	botones = nuevos;
	enviar_raton(c);
}

void panel_enviar(Conexion *c)
{
	if ((int)acc_x == 0 && (int)acc_y == 0 && rueda_pend == 0) return;
	if (osGetTime() - t_envio < 12) return;     // ~80 paquetes/s maximo: no saturar el Wi-Fi
	enviar_raton(c);
}

// ------------------------------------------------------------ tactil ----
static int boton_en(int x, int y)
{
	const Boton *b = paginas[pagina];
	for (int i = 0; i < n_botones[pagina]; i++)
		if (x >= b[i].x && x < b[i].x + b[i].w && y >= b[i].y && y < b[i].y + b[i].h)
			return i;
	return -1;
}

int panel_tactil(Conexion *c, bool toca, int x, int y)
{
	static bool tocaba;
	int accion = PANEL_NADA;
	u64 ahora = osGetTime();

	if (toca && !tocaba) {                      // ---- dedo abajo
		int i = boton_en(x, y);
		fx = x; fy = y;
		mov_total = 0;
		t_toque = ahora;
		if (i >= 0) {
			zona = Z_BOTON;
			pulsado = i;
			marcar_boton(i);
			const Boton *b = &paginas[pagina][i];
			if (b->tipo == T_RATON) cambiar_botones(c, botones | b->v[0]);
		} else if (pagina == 0 && y >= PAD_Y && y < PAD_Y + PAD_H) {
			zona = x >= RUEDA_X ? (y < PAD_Y + RUEDA_H ? Z_RUEDA : Z_NADA) : Z_PAD;
			acc_rueda = 0;
			if (zona == Z_PAD && modo_stick) {          // joystick: el centro es donde se apoya el dedo
				stick_ox = x; stick_oy = y;
				stick_x = stick_y = 0;
			} else if (zona == Z_PAD && ahora - t_ultimo_tap < 300) {
				arrastrando = true;                 // toque + toque y arrastrar = arrastrar
				cambiar_botones(c, botones | 1);
			}
		} else {
			zona = Z_NADA;
		}
	} else if (toca && tocaba) {                // ---- dedo moviendose
		if (zona == Z_BOTON && pulsado >= 0 && boton_en(x, y) != pulsado) {
			// el dedo salio del boton: se cancela (como en un movil)
			const Boton *b = &paginas[pagina][pulsado];
			if (b->tipo == T_RATON) cambiar_botones(c, botones & ~b->v[0]);
			marcar_boton(pulsado);
			pulsado = -1;
			zona = Z_NADA;
		}
		// la pantalla tactil resistiva tiembla 1-2 px: suavizado exponencial
		float nx = fx * 0.5f + x * 0.5f, ny = fy * 0.5f + y * 0.5f;
		float dx = nx - fx, dy = ny - fy;
		if (abs(x - (int)fx) > 40 || abs(y - (int)fy) > 40) { dx = dy = 0; nx = x; ny = y; }  // lectura falsa
		fx = nx; fy = ny;
		mov_total += abs((int)(dx * 2)) + abs((int)(dy * 2));
		if (zona == Z_PAD && modo_stick) {
			int sx = x - stick_ox, sy = y - stick_oy;
			int d2 = sx * sx + sy * sy;
			if (d2 > STICK_RADIO * STICK_RADIO) {           // mas lejos que el radio: al tope
				float f = STICK_RADIO / sqrtf((float)d2);
				sx = (int)(sx * f); sy = (int)(sy * f);
			}
			stick_x = sx * 140 / STICK_RADIO;
			stick_y = -sy * 140 / STICK_RADIO;               // arriba en la pantalla = stick arriba
		} else if (zona == Z_PAD && (mov_total > 4 || arrastrando)) {
			// aceleracion: dedo lento = precision, dedo rapido = cruzar la pantalla
			float v = (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
			float f = 0.9f + 0.45f * sens + 0.35f * (v > 20 ? 20 : v);
			acc_x += dx * f;
			acc_y += dy * f;
		} else if (zona == Z_RUEDA) {
			acc_rueda += dy;
			while (acc_rueda >= 9)  { rueda_pend--; acc_rueda -= 9; }
			while (acc_rueda <= -9) { rueda_pend++; acc_rueda += 9; }
		}
	} else if (!toca && tocaba) {               // ---- dedo arriba
		if (zona == Z_BOTON && pulsado >= 0) {
			const Boton *b = &paginas[pagina][pulsado];
			switch (b->tipo) {
			case T_RATON:  cambiar_botones(c, botones & ~b->v[0]); break;
			case T_COMBO:  enviar_combo(c, b); break;
			case T_PAGINA: pagina = b->v[0]; sucio_todo = true; break;
			case T_LOCAL:  modo_stick = !modo_stick; stick_x = stick_y = 0; sucio_todo = true; break;
			case T_ATAJO:  if (b->v[0] < n_atajos) accion = PANEL_ATAJO + b->v[0]; break;
			case T_ACCION:
				if (b->v[0] == PANEL_SENS) {
					sens += b->v[1] ? 1 : -1;
					sens = sens < 1 ? 1 : sens > 5 ? 5 : sens;
				}
				accion = b->v[0];
				if (pagina == 2) sucio_todo = true;   // la pagina de ajustes muestra valores
				break;
			}
			marcar_boton(pulsado);
			pulsado = -1;
		} else if (zona == Z_PAD && modo_stick) {
			stick_x = stick_y = 0;                           // al soltar, el stick vuelve al centro
		} else if (zona == Z_PAD) {
			if (arrastrando) {
				arrastrando = false;
				t_ultimo_tap = 0;
				cambiar_botones(c, botones & ~1);
			} else if (ahora - t_toque < 220 && mov_total <= 6) {
				cambiar_botones(c, botones | 1);     // tap = clic
				cambiar_botones(c, botones & ~1);
				t_ultimo_tap = ahora;
			}
		}
		zona = Z_NADA;
	}
	tocaba = toca;
	return accion;
}

// ------------------------------------------------------------ dibujo ----
static void dibujar_boton(const Boton *b, bool p)
{
	if (b->texto == I_MODO_PAD) {
		// selector Trackpad | Stick, dentro del recuadro blanco del trackpad
		ui_rect(b->x, b->y, b->w, b->h, UI_BLANCO);
		const char *ops[2] = { tr(T_P_PAD_TRACK), tr(T_P_PAD_STICK) };
		ui_segmentos(b->x, b->y, b->w, b->h, ops, 2, modo_stick ? 1 : 0);
		return;
	}
	// pastilla con relieve: sombra de 2 px debajo; pulsada "se hunde" sobre su sombra
	ui_rect(b->x, b->y, b->w, b->h, UI_CELESTE2);
	if (b->texto == I_ATAJO && b->v[0] >= n_atajos) return;      // hueco sin atajo
	int x = b->x + 1, y = b->y + 1 + (p ? 2 : 0), w = b->w - 2, h = b->h - 4;
	if (!p) ui_capsula_sombra(x, b->y + 1, w, h);
	if (b->texto == I_CLIC_IZQ || b->texto == I_CLIC_DER) {
		// boton del raton: pastilla con la mitad izquierda o derecha pintada
		bool izq = b->texto == I_CLIC_IZQ;
		u32 lleno = p ? UI_AZUL_OSC : UI_AZUL_CLARO;
		ui_capsula(x, y, w, h, w / 2, izq ? lleno : UI_BLANCO, izq ? UI_BLANCO : lleno, UI_MARINO, 2);
		return;
	}
	u32 borde = b->estilo == E_ROJO ? UI_ROJO_OSC : UI_MARINO;
	u32 fondo = p ? UI_AZUL_OSC : b->estilo == E_AZUL ? UI_AZUL : b->estilo == E_ROJO ? UI_ROJO : UI_BLANCO;
	u32 tinta = (p || b->estilo != E_BLANCO) ? UI_BLANCO : UI_AZUL_OSC;
	ui_capsula(x, y, w, h, w / 2, fondo, fondo, borde, 2);
	if (b->texto == I_ZOOM_MAS || b->texto == I_ZOOM_MENOS) {
		ui_texto_centrado(x, y, w, h, b->texto == I_ZOOM_MAS ? "Z+" : "Z-", tinta, 1);
		return;
	}
	if (b->texto == I_ATAJO) {
		char t[20];
		snprintf(t, sizeof(t), "★ %s", atajos[b->v[0]]);
		ui_texto_centrado(x, y, w, h, t, tinta, 1);
		return;
	}
	ui_texto_centrado(x, y, w, h, tr(b->texto), tinta, 1);
}

static void dibujar_barra(void)
{
	ui_rect(0, 0, 320, 18, UI_AZUL);
	ui_rect(0, 18, 320, 1, UI_AZUL_OSC);
	int x = 320 - 4;
	if (fps_actual >= 0) {
		char f[8];
		snprintf(f, sizeof(f), "%d", fps_actual > 99 ? 99 : fps_actual);
		x -= ui_ancho_texto(f, 1);
		ui_texto(x, 1, f, UI_BLANCO, 1);
		x -= 5;
	}
	if (wifi >= 0) {                             // tres barras de Wi-Fi
		x -= 12;
		for (int i = 0; i < 3; i++) {
			int h = 4 + i * 3;
			ui_rect(x + i * 4, 14 - h, 3, h, i < wifi ? UI_BLANCO : UI_AZUL_OSC);
		}
		x -= 5;
	}
	if (bateria >= 0) {                          // pila: 0..5
		x -= 18;
		ui_borde(x, 5, 16, 9, UI_BLANCO);
		ui_rect(x + 16, 7, 2, 5, UI_BLANCO);
		u32 col = cargando ? 0x7ff0a8 : (bateria <= 1 ? 0xff8a8a : UI_BLANCO);
		ui_rect(x + 2, 7, bateria * 12 / 5, 5, col);
	}
	// estado del PC: se recorta para no pisar los iconos
	char e[sizeof(estado_txt)];
	snprintf(e, sizeof(e), "%s", estado_txt);
	size_t n = strlen(e);
	while (n > 0 && 4 + ui_ancho_texto(e, 1) > x - 6) {
		do n--; while (n > 0 && (e[n] & 0xC0) == 0x80);    // no cortar una letra UTF-8 a medias
		e[n] = 0;
	}
	ui_texto(4, 1, e, UI_BLANCO, 1);
}

static void dibujar_ajustes(void)
{
	// franja de abajo: velocidad del trackpad con 5 puntos
	int y = 20 + 5 * 36 + 2;
	ui_redondeado(2, y, 316, 36, 8, UI_BLANCO);
	char t[48];
	snprintf(t, sizeof(t), tr(T_P_SPEED), sens);
	ui_texto(12, y + 10, t, UI_TINTA, 1);
	for (int i = 0; i < 5; i++)
		ui_redondeado(232 + i * 16, y + 12, 12, 12, 6, i < sens ? UI_AZUL : UI_GRIS_CLARO);
}

bool panel_dibujar(void)
{
	if (!sucio_todo && !sucio_barra && sucio_boton[0] < 0) return false;
	ui_destino(GFX_BOTTOM);
	if (sucio_todo) {
		ui_rect(0, 18, 320, 222, UI_CELESTE2);
		if (pagina == 0) {
			// trackpad con textura de puntos
			ui_redondeado(PAD_X, PAD_Y, PAD_W, PAD_H, 12, UI_AZUL_CLARO);
			ui_redondeado(PAD_X + 2, PAD_Y + 2, PAD_W - 4, PAD_H - 4, 11, UI_BLANCO);
			for (int yy = PAD_Y + 12; yy < PAD_Y + PAD_H - 8; yy += 10)
				for (int xx = PAD_X + 12; xx < PAD_X + PAD_W - 8; xx += 10)
					ui_rect(xx, yy, 2, 2, 0xdbe6f3);
			if (modo_stick) {
				// joystick: aro y centro (el dedo hace de palanca desde donde se apoya)
				int cx = PAD_X + PAD_W / 2, cy = PAD_Y + 96;
				ui_redondeado(cx - 34, cy - 34, 68, 68, 34, UI_CELESTE);
				ui_redondeado(cx - 30, cy - 30, 60, 60, 30, UI_BLANCO);
				ui_redondeado(cx - 13, cy - 13, 26, 26, 13, UI_AZUL_CLARO);
				ui_redondeado(cx - 9, cy - 9, 18, 18, 9, UI_AZUL);
				ui_texto_centrado(PAD_X, PAD_Y + 36, PAD_W, 18, tr(T_P_STICK_TIT), UI_AZUL, 1);
				ui_texto_centrado(PAD_X, PAD_Y + 132, PAD_W, 18, tr(T_P_STICK_AYUDA), UI_GRIS, 1);
			} else {
				ui_texto_centrado(PAD_X, PAD_Y + 40, PAD_W, 18, tr(T_P_TRACKPAD), UI_AZUL, 1);
				ui_texto_centrado(PAD_X, PAD_Y + 64, PAD_W, 18, tr(T_P_TOCAR_CLIC), UI_GRIS, 1);
				ui_parrafo_centrado(PAD_X + 10, PAD_Y + 84, PAD_W - 20, tr(T_P_ARRASTRAR), UI_GRIS, 2, 18);
			}
			// rueda: pastilla vertical con flechas y "estrias" en el centro
			ui_redondeado(RUEDA_X, PAD_Y, RUEDA_W, RUEDA_H, 16, UI_AZUL_CLARO);
			ui_redondeado(RUEDA_X + 2, PAD_Y + 2, RUEDA_W - 4, RUEDA_H - 4, 14, UI_BLANCO);
			ui_flecha_v(RUEDA_X + RUEDA_W / 2, PAD_Y + 7, 5, true, UI_AZUL);
			for (int k = 0; k < 3; k++)
				ui_rect(RUEDA_X + 13, PAD_Y + RUEDA_H / 2 - 5 + k * 4, RUEDA_W - 26, 2, UI_CIELO);
			ui_flecha_v(RUEDA_X + RUEDA_W / 2, PAD_Y + RUEDA_H - 12, 5, false, UI_AZUL);
		} else if (pagina == 2) {
			dibujar_ajustes();
		} else if (pagina == 3 && n_atajos == 0) {
			ui_parrafo_centrado(16, 80, 288, tr(T_P_SIN_ATAJOS), UI_GRIS, 4, 20);
		}
		const Boton *b = paginas[pagina];
		for (int i = 0; i < n_botones[pagina]; i++) dibujar_boton(&b[i], i == pulsado);
		sucio_todo = false;
		sucio_barra = true;
		sucio_boton[0] = sucio_boton[1] = -1;
	}
	for (int k = 0; k < 2; k++)
		if (sucio_boton[k] >= 0 && sucio_boton[k] < n_botones[pagina]) {
			dibujar_boton(&paginas[pagina][sucio_boton[k]], sucio_boton[k] == pulsado);
			sucio_boton[k] = -1;
		}
	if (sucio_barra) {
		dibujar_barra();
		sucio_barra = false;
	}
	return true;
}

// --------------------------------------------------------- Ver PC ----
#define VOL_X 4
#define VOL_Y 4
#define VOL_H 24
static int VOL_W = 80;          // se ajusta al texto del idioma

void panel_volver_preparar(void)
{
	ui_destino(GFX_BOTTOM);
	VOL_W = 24 + ui_ancho_texto(tr(T_P_PANEL), 1) + 12;
	ui_rect(VOL_X - 2, VOL_Y - 2, VOL_W + 4, VOL_H + 6, UI_TRANSPARENTE);
	ui_capsula(VOL_X, VOL_Y + 2, VOL_W, VOL_H, VOL_W / 2, 0x0b1c33, 0x0b1c33, 0x0b1c33, 1);   // sombra
	ui_capsula(VOL_X, VOL_Y, VOL_W, VOL_H, 24, UI_AZUL, UI_BLANCO, UI_MARINO, 2);
	ui_triangulo(VOL_X + 8, VOL_Y + 7, 10, false, UI_BLANCO);
	ui_texto_centrado(VOL_X + 24, VOL_Y, VOL_W - 30, VOL_H, tr(T_P_PANEL), UI_AZUL_OSC, 1);
	sucio_todo = true;          // al volver, el panel se repinta entero
}

void panel_volver_mostrar(void)
{
	ui_parche(VOL_X - 2, VOL_Y - 2, VOL_W + 4, VOL_H + 6);
}

int panel_volver_borde(void) { return VOL_X + VOL_W + 2; }

void panel_volver_sobre(u8 *destino)
{
	ui_parche_en(destino, VOL_X - 2, VOL_Y - 2, VOL_W + 4, VOL_H + 6);
}

bool panel_volver_en(int x, int y)
{
	return x >= 0 && x < VOL_X + VOL_W + 6 && y >= 0 && y < VOL_Y + VOL_H + 6;
}
