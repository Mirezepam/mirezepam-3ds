// Menus de Mirezepam fuera de la sesion, con el estilo "caja de medicamento".
// Todo se maneja con el tactil o con la cruceta + A / B.
#include <3ds.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "menu.h"
#include "red.h"
#include "textos.h"
#include "ui.h"
#include "video.h"

#define VERSION_TXT "v0.6"

static Config *cfg;
static bool es_new, puede_hd;
static char estado_txt[160];

enum { P_INICIO, P_ANTES, P_MISPC, P_AGREGAR, P_AJUSTES };
static int pantalla;
static int foco;
static int pc_sel;              // PC elegido (Antes de conectar, Mis PC)
static int lista_ini;           // primer PC visible en Mis PC
static bool confirmar_borrar, confirmar_reset;
static int pestana;             // Ajustes
static bool sucio = true;
static u64 cuenta_hasta;        // conexion automatica en curso (0 = no)
static int recordar_tmp;        // "Recordar, no preguntar" en Antes de conectar

#define FOCO_CONECTAR_YA 7   // indice de la zona "Conectar ahora" en Antes de conectar
#define Z_ATRAS 99         // boton "<" de la cabecera

static const char *const nombre_idioma[] = { "English", "Español", "日本語" };
static const char *const ops_pantalla[3] = { "", "", "" };   // iconos de ui_segmentos
static const int tit_img[3] = { T_ESTABLE, T_HD, T_ULTRA };
static const char *const px_img[3] = { "400px", "800px", "800px+" };
static const char *const zoom_txt[] = { "x1", "x1.5", "x2", "x3", "x4" };

// ================================================================= zonas ====
typedef struct { s16 x, y, w, h, id; } Zona;
static Zona zonas[24];
static int nz;

static void zona(int x, int y, int w, int h, int id)
{
	if (nz < 24) zonas[nz++] = (Zona){ x, y, w, h, id };
}

static int zona_en(int tx, int ty)
{
	for (int i = 0; i < nz; i++)
		if (tx >= zonas[i].x && tx < zonas[i].x + zonas[i].w && ty >= zonas[i].y && ty < zonas[i].y + zonas[i].h)
			return i;
	return -1;
}

// se llama justo antes de registrar la zona de ese elemento: tendra el indice nz
static bool enfocado(int id) { (void)id; return foco == nz; }

// ======================================================= piezas comunes ====
static void guardar(void) { config_guardar(cfg); }

static PcGuardado *pc_actual(void)
{
	if (cfg->n_pcs == 0) return NULL;
	int i = pc_sel >= 0 && pc_sel < cfg->n_pcs ? pc_sel : (cfg->favorito >= 0 ? cfg->favorito : 0);
	return &cfg->pcs[i];
}

static const char *tipo_pc(const PcGuardado *p) { return tr(p->internet ? T_INTERNET : T_CASA); }

static void boton_atras(bool f)
{
	ui_destino(GFX_BOTTOM);
	u32 c = f ? UI_AMBAR : UI_AZUL_OSC;
	ui_capsula(3, 2, 32, 18, 16, c, c, f ? UI_BLANCO : UI_MARINO, 1);
	ui_triangulo(13, 5, 12, false, UI_BLANCO);
}

static void cabecera(const char *titulo, bool atras, const char *derecha)
{
	ui_destino(GFX_BOTTOM);
	ui_rect(0, 0, 320, 240, UI_CELESTE2);
	ui_rect(0, 0, 320, 22, UI_AZUL);
	ui_rect(0, 22, 320, 2, UI_AZUL_OSC);
	int x = 8;
	if (atras) { boton_atras(false); x = 40; }   // boton tactil de volver (ademas de B)
	ui_texto(x, 3, titulo, UI_BLANCO, 1);
	if (derecha) ui_texto_der(312, 3, derecha, UI_CELESTE, 1);
}

// pastilla de menu: parte izquierda de color con 'icono', derecha blanca con el texto
static void pastilla_menu(int x, int y, int w, int h, int id, const char *icono, const char *texto, const char *sub, u32 color)
{
	bool f = enfocado(id);
	int cap = h;
	ui_capsula_sombra(x, y, w, h);
	ui_capsula(x, y, w, h, cap, color, UI_BLANCO, f ? UI_AMBAR : UI_AZUL_OSC, f ? 3 : 2);
	if (icono) ui_texto_centrado(x, y, cap, h, icono, UI_BLANCO, 1);
	if (sub) {
		ui_texto_centrado(x + cap, y + 2, w - cap - 6, h / 2, texto, UI_AZUL_OSC, 1);
		ui_texto_centrado(x + cap, y + h / 2 - 1, w - cap - 6, h / 2, sub, UI_GRIS, 1);
	} else {
		ui_texto_centrado(x + cap, y, w - cap - 6, h, texto, UI_AZUL_OSC, 1);
	}
	zona(x, y, w, h, id);
}

// pastilla de accion de un solo color
static void pastilla(int x, int y, int w, int h, int id, const char *texto, u32 fondo, u32 tinta, u32 borde)
{
	bool f = enfocado(id);
	ui_capsula_sombra(x, y, w, h);
	ui_capsula(x, y, w, h, w / 2, fondo, fondo, f ? UI_AMBAR : borde, f ? 3 : 2);
	ui_texto_centrado(x, y, w, h, texto, tinta, 1);
	zona(x, y, w, h, id);
}

static void icono_ajustes(int x, int y, u32 c)     // tres deslizadores
{
	for (int i = 0; i < 3; i++) {
		ui_rect(x, y + i * 6, 14, 2, c);
		ui_rect(x + (i == 1 ? 9 : 3), y + i * 6 - 2, 3, 6, c);
	}
}

// ================================================================ arriba ====
static void caja_base(void)
{
	ui_destino(GFX_TOP);
	ui_rect(0, 0, 400, 240, UI_BLANCO);
	ui_rayas_v(0, 0, 400, 10, UI_AZUL, UI_AZUL_CLARO, 10);
	ui_rect(0, 222, 400, 18, UI_AZUL_OSC);
	ui_texto(8, 223, tr(T_PIE), UI_CELESTE, 1);
	ui_texto_der(392, 223, VERSION_TXT, UI_CELESTE, 1);
}

static void barras_deco(int x, int y)
{
	ui_rect(x, y, 30, 3, UI_AZUL);
	ui_rect(x + 34, y, 15, 3, UI_AZUL_CLARO);
	ui_rect(x + 53, y, 7, 3, UI_CIELO);
}

static void hoja(const char *titulo)
{
	caja_base();
	ui_texto(20, 18, titulo, UI_AZUL_OSC, 2);
	barras_deco(20, 54);
}

static void arriba_inicio(void)
{
	caja_base();
	ui_rect(0, 10, 120, 212, UI_AZUL);
	ui_pastilla_pixel(15, 46, 5);
	ui_texto_centrado(0, 108, 120, 34, "0,5 mg", UI_BLANCO, 2);
	ui_texto_centrado(0, 146, 120, 18, tr(T_USO_REMOTO), UI_CELESTE, 1);
	ui_texto_centrado(0, 190, 120, 18, es_new ? "New 3DS" : "Old 3DS", UI_CELESTE, 1);

	int esc = ui_ancho_texto("Mirezepam", 3) <= 256 ? 3 : 2;
	ui_texto(134, 18, "Mirezepam", UI_AZUL_OSC, esc);
	barras_deco(134, 70);
	ui_texto(134, 78, tr(T_SUBTITULO), UI_TINTA, 1);

	ui_redondeado(132, 100, 258, 64, 8, UI_AZUL);
	ui_redondeado(134, 118, 254, 44, 6, UI_BLANCO);
	ui_texto(142, 101, tr(T_ESTADO), UI_BLANCO, 1);
	if (cuenta_hasta) {                    // puntitos de la cuenta atras
		int quedan = (int)((cuenta_hasta - osGetTime() + 999) / 1000);
		for (int i = 0; i < cfg->cuenta && i < 9; i++)
			ui_redondeado(376 - i * 10, 105, 7, 7, 3, i < quedan ? UI_BLANCO : UI_AZUL_OSC);
	}
	ui_parrafo(142, 121, 240, estado_txt, UI_AZUL_OSC, 2, 19);

	const PcGuardado *p = pc_actual();
	const char *l1 = tr(T_PC), *l2 = tr(T_IMAGEN);
	int lx = 134, vx = lx + (ui_ancho_texto(l1, 1) > ui_ancho_texto(l2, 1) ? ui_ancho_texto(l1, 1) : ui_ancho_texto(l2, 1)) + 10;
	char t[96];
	if (p) {
		snprintf(t, sizeof(t), "%s · %s · %s", p->nombre, tipo_pc(p), p->host);
		if (vx + ui_ancho_texto(t, 1) > 394) snprintf(t, sizeof(t), "%s · %s", p->nombre, p->host);
		if (vx + ui_ancho_texto(t, 1) > 394) snprintf(t, sizeof(t), "%s · %s", p->nombre, tipo_pc(p));
	} else {
		snprintf(t, sizeof(t), "-");
	}
	ui_texto(lx, 172, l1, UI_GRIS, 1);
	ui_texto(vx, 172, t, UI_TINTA, 1);
	int img = puede_hd ? cfg->hd % 3 : IMG_ESTABLE;
	snprintf(t, sizeof(t), "%s %s · zoom %s", tr(tit_img[img]), px_img[img], zoom_txt[cfg->zoom % 5]);
	ui_texto(lx, 194, l2, UI_GRIS, 1);
	ui_texto(vx, 194, t, UI_TINTA, 1);
}

static void arriba_antes(void)
{
	const PcGuardado *p = pc_actual();
	hoja(p ? p->nombre : "-");
	if (p) {
		char t[80];
		snprintf(t, sizeof(t), "%s · %s", tipo_pc(p), p->host);
		ui_texto_der(380, 30, t, UI_GRIS, 1);
	}
	ui_texto(20, 62, tr(T_DOSIS), UI_TINTA, 1);
	int img = puede_hd ? cfg->hd : IMG_ESTABLE;
	for (int k = 0; k < 3; k++) {                     // pestanas de dosis
		bool sel = k == img;
		ui_capsula(20 + k * 122, 80, 116, 24, 58, sel ? UI_AZUL : UI_BLANCO, sel ? UI_AZUL : UI_BLANCO,
		           sel ? UI_MARINO : UI_BLISTER_BD, 2);
		ui_texto_centrado(20 + k * 122, 80, 116, 24, tr(tit_img[k]), sel ? UI_BLANCO : UI_GRIS, 1);
	}
	ui_flecha_v(78 + img * 122, 106, 4, true, UI_AZUL);           // apunta a la ficha de abajo
	ui_redondeado(14, 110, 372, 64, 10, UI_AZUL);
	ui_redondeado(17, 113, 366, 58, 8, 0xeaf3fd);
	int base = img == IMG_ULTRA ? T_ULT_1 : img == IMG_HD ? T_HD_1 : T_EST_1;
	for (int i = 0; i < 3; i++)
		ui_texto(28, 115 + i * 18, tr(base + i), i == 2 ? UI_GRIS : UI_TINTA, 1);
	if (!puede_hd) ui_texto_der(376, 115, tr(T_HD_2DS), UI_ROJO, 1);
	ui_icono_pantallas(30, 189, cfg->pantalla, UI_AZUL);
	ui_texto(48, 179, tr(T_PANT_0 + cfg->pantalla % 3), UI_TINTA, 1);
	ui_texto(20, 202, tr(T_CAMBIAR_LUEGO), UI_GRIS, 1);
}

static void arriba_mispc(void)
{
	if (cfg->n_pcs == 0) {
		hoja(tr(T_MIS_PC));
		ui_parrafo(20, 70, 360, tr(T_VACIO), UI_TINTA, 3, 20);
		return;
	}
	const PcGuardado *p = &cfg->pcs[pc_sel];
	caja_base();
	ui_pastilla_pixel(20, 22, 3);
	ui_texto(84, 20, p->nombre, UI_AZUL_OSC, 2);
	barras_deco(84, 54);
	int y = 66;
	char t[96];
	ui_texto(20, y, tr(T_CONEXION), UI_GRIS, 1);
	ui_texto(160, y, p->internet ? tr(T_INTERNET) : tr(T_CASA), UI_TINTA, 1);
	y += 20;
	snprintf(t, sizeof(t), "%s : %d", p->host, p->puerto);
	ui_texto(20, y, tr(T_DIRECCION), UI_GRIS, 1);
	ui_texto(160, y, t, UI_TINTA, 1);
	y += 20;
	if (p->sala[0]) {
		ui_texto(20, y, tr(T_SALA), UI_GRIS, 1);
		ui_texto(160, y, p->sala, UI_TINTA, 1);
		y += 20;
	}
	ui_texto(20, y, tr(T_CLAVE), UI_GRIS, 1);
	ui_texto(160, y, tr(T_GUARDADA), UI_VERDE_OSC, 1);
	if (pc_sel == cfg->favorito) ui_texto_der(380, 20, "★", UI_AMBAR, 2);
	if (confirmar_borrar) {
		ui_redondeado(18, 150, 364, 66, 8, UI_ROJO);
		ui_redondeado(20, 168, 360, 46, 6, 0xfbe7e9);
		ui_texto(28, 151, tr(T_BORRAR_Q), UI_BLANCO, 1);
		ui_parrafo(28, 171, 344, tr(T_BORRAR_TXT), UI_ROJO_OSC, 2, 19);
	}
}

static void arriba_agregar(void)
{
	hoja(tr(T_AGREGAR_TIT));
	int ids[3] = { T_PASO1, T_PASO2, T_PASO3 };
	for (int i = 0; i < 3; i++) {
		int y = 70 + i * 34;
		ui_capsula(20, y, 44, 22, 22, i == 0 ? UI_AZUL : UI_CELESTE, UI_BLANCO, UI_AZUL_OSC, 2);
		char n[4];
		snprintf(n, sizeof(n), "%d", i + 1);
		ui_texto_centrado(20, y, 22, 22, n, i == 0 ? UI_BLANCO : UI_AZUL_OSC, 1);
		ui_texto(76, y + 3, tr(ids[i]), i == 0 ? UI_AZUL_OSC : UI_TINTA, 1);
	}
	ui_redondeado(18, 174, 364, 44, 8, 0xeaf3fd);
	ui_parrafo(28, 178, 344, tr(T_UNA_VEZ), UI_TINTA, 2, 19);
}

// --------------------------------------------------------------- ajustes ----
enum { F_SEG, F_TOGGLE, F_PASOS, F_EDITAR, F_BOTON, F_SEGW };   // F_SEGW: fila doble con selector a lo ancho
typedef struct {
	int titulo, ayuda, tipo;
} FilaDef;

#define N_FILAS 5
static const FilaDef filas[4][N_FILAS] = {
	{ { T_IDIOMA, T_IDIOMA_EXPL, F_SEGW }, { T_CONECTAR_ABRIR, T_AY_CONECTAR, F_TOGGLE }, { T_CUENTA, T_AY_CUENTA, F_PASOS },
	  { T_PREGUNTAR, T_AY_PREGUNTAR, F_TOGGLE }, { T_REBUSCAR, T_AY_REBUSCAR, F_TOGGLE } },
	{ { T_MODO_IMAGEN, T_AY_IMAGEN, F_SEGW }, { T_CALIDAD_MAX, T_AY_CALIDAD, F_PASOS }, { T_FPS_MAX, T_AY_FPS, F_PASOS },
	  { T_CALIDAD_AUTO, T_AY_AUTO, F_TOGGLE }, { T_ZOOM_INICIAL, T_AY_ZOOM, F_PASOS } },
	{ { T_BOTONES_COMO, T_AY_BOTONES, F_SEG }, { T_AB, T_AY_AB, F_SEG }, { T_LR_GATILLOS, T_AY_LR, F_TOGGLE },
	  { T_SENS, T_AY_SENS, F_PASOS }, { T_PANTALLA, T_AY_PANTALLA, F_SEG } },
	{ { T_PUERTO_LAN, T_AY_PUERTO, F_EDITAR }, { T_REINTENTOS, T_AY_REINTENTOS, F_PASOS }, { T_ESPERA, T_AY_ESPERA, F_PASOS },
	  { T_RESTABLECER, T_AY_RESTABLECER, F_BOTON }, { -1, -1, -1 } },
};

static int fila_enfocada(void)
{
	if (foco < 0 || foco >= nz) return -1;
	int id = zonas[foco].id;
	return id >= 100 && id < 100 + N_FILAS ? id - 100 : -1;
}

static void arriba_ajustes(void)
{
	int f = fila_enfocada();
	const FilaDef *d = f >= 0 ? &filas[pestana][f] : NULL;
	hoja(d ? tr(d->titulo) : tr(T_AJUSTES_TIT));
	if (!d) return;
	ui_parrafo(20, 68, 360, tr(d->ayuda), UI_TINTA, 3, 20);
	if (pestana == 0 && f == 0) {
		ui_redondeado(18, 130, 364, 70, 8, UI_AZUL);
		ui_redondeado(20, 148, 360, 50, 6, UI_BLANCO);
		ui_texto(28, 131, tr(T_CONSOLA_EN), UI_BLANCO, 1);
		char t[96];
		int con = textos_consola();
		snprintf(t, sizeof(t), "%s %s", nombre_idioma[con - IDIOMA_EN], tr(T_SE_USA));
		ui_texto(28, 152, t, UI_AZUL_OSC, 1);
		ui_texto(28 + ui_ancho_texto(t, 1) + 6, 152, nombre_idioma[textos_actual() - IDIOMA_EN], UI_AZUL, 1);
		ui_texto(28, 174, tr(T_GUARDA_SD), UI_GRIS, 1);
	}
	if (pestana == 3 && f == 3 && confirmar_reset) ui_texto(20, 140, tr(T_RESTABLECER_Q), UI_ROJO, 1);
}

// ================================================================ abajo ====
enum {
	Z_CONECTAR = 1, Z_MISPC, Z_AGREGAR, Z_AJUSTES, Z_SALIR,
	Z_ESTABLE, Z_HD, Z_ULTRA, Z_PANTALLA, Z_BOTONES, Z_ZOOM, Z_RECORDAR, Z_CONECTAR_YA,
	Z_PC_CONECTAR, Z_PC_FAV, Z_PC_BORRAR, Z_PC_AGREGAR,
	Z_WIFI, Z_INTERNET, Z_IP,
	Z_TAB = 60,          // + pestana
	Z_FILA = 100,        // + fila
	Z_PC = 200,          // + indice del PC
};

static void abajo_inicio(void)
{
	cabecera(tr(T_INICIO), false, NULL);
	ui_blister(8, 28, 304, 180);
	const PcGuardado *p = cfg->favorito >= 0 && cfg->favorito < cfg->n_pcs ? &cfg->pcs[cfg->favorito] : NULL;
	bool f = enfocado(Z_CONECTAR);
	u32 color = p ? UI_AZUL : UI_GRIS_CLARO;
	ui_capsula_sombra(16, 36, 288, 66);
	ui_capsula(16, 36, 288, 66, 220, color, UI_BLANCO, f ? UI_AMBAR : UI_MARINO, 3);
	ui_texto_centrado(16, 38, 220, 36, tr(T_CONECTAR), UI_BLANCO, 2);
	char sub[64];
	if (p) snprintf(sub, sizeof(sub), "%s · %s", p->nombre, tipo_pc(p));
	else snprintf(sub, sizeof(sub), "%s", tr(T_SIN_PC));
	ui_texto_centrado(16, 76, 220, 18, sub, UI_CELESTE, 1);
	ui_triangulo(16 + 220 + 26, 57, 24, true, p ? UI_AZUL : UI_GRIS_CLARO);
	zona(16, 36, 288, 66, Z_CONECTAR);

	ui_punteada(22, 112, 276, UI_GRIS_CLARO);
	char n[8];
	snprintf(n, sizeof(n), "%d", cfg->n_pcs);
	pastilla_menu(16, 122, 140, 36, Z_MISPC, n, tr(T_MIS_PC), NULL, UI_AZUL_CLARO);
	pastilla_menu(164, 122, 140, 36, Z_AGREGAR, "+", tr(T_AGREGAR), NULL, UI_AZUL_CLARO);
	pastilla_menu(16, 164, 140, 36, Z_AJUSTES, NULL, tr(T_AJUSTES), NULL, UI_AZUL_CLARO);
	icono_ajustes(27, 177, UI_BLANCO);
	pastilla_menu(164, 164, 140, 36, Z_SALIR, "×", tr(T_SALIR), NULL, UI_GRIS);
	ui_texto_centrado(0, 214, 320, 20, tr(T_TOCA_PASTILLA), UI_GRIS, 1);
}

static void abajo_antes(void)
{
	cabecera(tr(T_ANTES), true, NULL);
	ui_blister(4, 26, 312, 172);
	int img = puede_hd ? cfg->hd : IMG_ESTABLE;
	for (int k = 0; k < 3; k++) {                    // la "dosis": Estable, HD, Ultra
		int x = 9 + k * 102, id = Z_ESTABLE + k;
		bool sel = k == img, fz = enfocado(id), ok = k == 0 || puede_hd;
		u32 fondo = sel ? (k == 2 ? UI_AZUL_OSC : UI_AZUL) : UI_BLANCO;
		ui_capsula_sombra(x, 31, 98, 40);
		ui_capsula(x, 31, 98, 40, 49, fondo, fondo, fz ? UI_AMBAR : UI_MARINO, fz ? 3 : 2);
		ui_texto_centrado(x, 32, 98, 20, tr(tit_img[k]), !ok ? UI_GRIS_CLARO : sel ? UI_BLANCO : UI_AZUL_OSC, 1);
		ui_texto_centrado(x, 50, 98, 18, px_img[k], !ok ? UI_GRIS_CLARO : sel ? UI_CELESTE : UI_GRIS, 1);
		zona(x, 31, 98, 40, id);
	}
	int y = 78;
	ui_redondeado(10, y, 300, 28, 8, enfocado(Z_PANTALLA) ? UI_CELESTE : UI_BLANCO);
	ui_texto(18, y + 6, tr(T_PANTALLA), UI_TINTA, 1);
	ui_segmentos(166, y + 2, 140, 24, ops_pantalla, 3, cfg->pantalla);
	zona(10, y, 300, 28, Z_PANTALLA);
	y += 30;
	const char *ops[2] = { tr(T_RATON_TECLADO), tr(T_MANDO) };
	ui_redondeado(10, y, 300, 28, 8, enfocado(Z_BOTONES) ? UI_CELESTE : UI_BLANCO);
	ui_texto(18, y + 6, tr(T_BOTONES_COMO), UI_TINTA, 1);
	ui_segmentos(166, y + 2, 140, 24, ops, 2, cfg->mando ? 1 : 0);
	zona(10, y, 300, 28, Z_BOTONES);
	y += 30;
	ui_redondeado(10, y, 300, 28, 8, enfocado(Z_ZOOM) ? UI_CELESTE : UI_BLANCO);
	ui_texto(18, y + 6, tr(T_ZOOM_INICIAL), UI_TINTA, 1);
	ui_pasos(186, y + 2, 120, 24, zoom_txt[cfg->zoom % 5]);
	zona(10, y, 300, 28, Z_ZOOM);
	y += 30;
	ui_redondeado(10, y, 300, 28, 8, enfocado(Z_RECORDAR) ? UI_CELESTE : UI_BLANCO);
	ui_texto(18, y + 6, tr(T_RECORDAR), UI_TINTA, 1);
	ui_interruptor(264, y + 4, recordar_tmp);
	zona(10, y, 300, 28, Z_RECORDAR);

	bool f = enfocado(Z_CONECTAR_YA);
	ui_capsula_sombra(10, 201, 300, 36);
	ui_capsula(10, 201, 300, 36, 240, UI_VERDE, UI_BLANCO, f ? UI_AMBAR : UI_MARINO, 3);
	ui_texto_centrado(10, 201, 240, 36, tr(T_CONECTAR_AHORA), UI_BLANCO, 1);
	ui_triangulo(10 + 240 + 22, 209, 20, true, UI_VERDE);
	zona(10, 201, 300, 36, Z_CONECTAR_YA);
}

static void abajo_mispc(void)
{
	char der[16];
	snprintf(der, sizeof(der), "%d / %d", cfg->n_pcs, MAX_PCS);
	cabecera(tr(T_MIS_PC), true, der);
	if (cfg->n_pcs == 0) {
		ui_blister(6, 26, 308, 120);
		ui_texto_centrado(6, 40, 308, 40, tr(T_VACIO), UI_TINTA, 1);
		pastilla_menu(60, 94, 200, 40, Z_PC_AGREGAR, "+", tr(T_AGREGAR), NULL, UI_AZUL_CLARO);
		ui_texto(10, 220, tr(T_VOLVER_B), UI_GRIS, 1);
		return;
	}
	if (pc_sel < lista_ini) lista_ini = pc_sel;
	if (pc_sel >= lista_ini + 3) lista_ini = pc_sel - 2;
	ui_blister(6, 26, 308, 138);
	for (int k = 0; k < 3 && lista_ini + k < cfg->n_pcs; k++) {
		int i = lista_ini + k, y = 34 + k * 42;
		const PcGuardado *p = &cfg->pcs[i];
		bool sel = i == pc_sel, fz = enfocado(Z_PC + i);
		u32 izq = i == cfg->favorito ? UI_AMBAR : (sel ? UI_AZUL : UI_CIELO);
		ui_capsula(14, y, 280, 36, 40, izq, sel ? UI_AZUL_CLARO : UI_BLANCO, fz ? UI_AMBAR : UI_AZUL_OSC, fz ? 3 : 2);
		if (i == cfg->favorito) ui_texto_centrado(14, y, 40, 36, "★", UI_BLANCO, 1);
		ui_texto(62, y + 10, p->nombre, sel ? UI_BLANCO : UI_AZUL_OSC, 1);
		ui_texto_der(282, y + 10, tipo_pc(p), sel ? UI_CELESTE : UI_GRIS, 1);
		zona(14, y, 280, 36, Z_PC + i);
	}
	if (lista_ini > 0) ui_flecha_v(304, 36, 5, true, UI_AZUL);
	if (lista_ini + 3 < cfg->n_pcs) ui_flecha_v(304, 152, 5, false, UI_AZUL);
	pastilla(4, 170, 110, 34, Z_PC_CONECTAR, tr(T_CONECTAR), UI_AZUL, UI_BLANCO, UI_MARINO);
	pastilla(118, 170, 112, 34, Z_PC_FAV, tr(T_AL_ABRIR), UI_BLANCO, UI_AZUL_OSC, UI_AZUL_OSC);
	pastilla(234, 170, 82, 34, Z_PC_BORRAR, tr(T_BORRAR), UI_ROJO, UI_BLANCO, UI_ROJO_OSC);
	ui_texto(10, 218, tr(T_VOLVER_B), UI_GRIS, 1);
	ui_texto_der(310, 218, tr(T_X_AGREGAR), UI_GRIS, 1);
}

static void abajo_agregar(void)
{
	cabecera(tr(T_AGREGAR_TIT), true, NULL);
	ui_blister(6, 26, 308, 188);
	bool f = enfocado(Z_WIFI);
	ui_capsula_sombra(14, 34, 292, 60);
	ui_capsula(14, 34, 292, 60, 232, UI_AZUL, UI_BLANCO, f ? UI_AMBAR : UI_MARINO, 3);
	ui_texto_centrado(14, 38, 232, 26, tr(T_WIFI), UI_BLANCO, 1);
	ui_texto_centrado(14, 62, 232, 24, tr(T_WIFI_SUB), UI_CELESTE, 1);
	ui_redondeado(258, 50, 22, 22, 11, UI_AZUL);           // lupa
	ui_redondeado(261, 53, 16, 16, 8, UI_BLANCO);
	ui_rect(276, 70, 4, 4, UI_AZUL); ui_rect(279, 73, 4, 4, UI_AZUL);
	zona(14, 34, 292, 60, Z_WIFI);
	pastilla_menu(14, 102, 292, 50, Z_INTERNET, NULL, tr(T_INTERNET_BTN), tr(T_INTERNET_SUB), UI_AZUL_CLARO);
	ui_redondeado(28, 116, 22, 22, 11, UI_BLANCO);          // globo
	ui_redondeado(30, 118, 18, 18, 9, UI_AZUL_CLARO);
	ui_rect(29, 126, 20, 2, UI_BLANCO);
	ui_rect(38, 117, 2, 20, UI_BLANCO);
	ui_rect(33, 120, 2, 14, UI_BLANCO); ui_rect(43, 120, 2, 14, UI_BLANCO);
	pastilla_menu(14, 158, 292, 50, Z_IP, "IP", tr(T_IP_MANO), tr(T_IP_SUB), UI_AZUL_CLARO);
	ui_texto(10, 220, tr(T_VOLVER_B), UI_GRIS, 1);
}

static void valor_fila(int t, int f, char *v, size_t n)
{
	v[0] = 0;
	if (t == 0 && f == 2) snprintf(v, n, "%d s", cfg->cuenta);
	if (t == 1 && f == 1) snprintf(v, n, "%d", cfg->calidad_max);
	if (t == 1 && f == 2) snprintf(v, n, "%d", cfg->fps_max);
	if (t == 1 && f == 4) snprintf(v, n, "%s", zoom_txt[cfg->zoom % 5]);
	if (t == 2 && f == 3) snprintf(v, n, "%d / 5", cfg->sensibilidad);
	if (t == 3 && f == 0) snprintf(v, n, "%d", cfg->puerto_lan);
	if (t == 3 && f == 1) snprintf(v, n, "%d", cfg->reintentos);
	if (t == 3 && f == 2) snprintf(v, n, "%d s", cfg->espera);
}

static bool valor_toggle(int t, int f)
{
	if (t == 0 && f == 1) return cfg->conectar_al_abrir;
	if (t == 0 && f == 3) return cfg->preguntar;
	if (t == 0 && f == 4) return cfg->rebuscar;
	if (t == 1 && f == 3) return cfg->calidad_auto;
	if (t == 2 && f == 2) return cfg->lr_gatillos;
	return false;
}

static void abajo_ajustes(void)
{
	cabecera(tr(T_AJUSTES_TIT), true, tr(T_LR_PESTANAS));
	int tabs[4] = { T_GENERAL, T_IMAGEN, T_CONTROL, T_RED };
	// pestanas con ancho segun su texto (cada idioma mide distinto)
	int anchos[4], total = 0;
	for (int i = 0; i < 4; i++) { anchos[i] = ui_ancho_texto(tr(tabs[i]), 1) + 14; total += anchos[i]; }
	int sobra = 312 - 3 * 3 - total, tx = 4;
	for (int i = 0; i < 4; i++) {
		int w = anchos[i] + (sobra > 0 ? sobra / 4 : 0);
		if (i == 3) w = 316 - tx;
		bool sel = i == pestana;
		ui_capsula(tx, 26, w, 24, w / 2, sel ? UI_AZUL : UI_BLANCO, sel ? UI_AZUL : UI_BLANCO, UI_MARINO, 2);
		ui_texto_centrado(tx, 26, w, 24, tr(tabs[i]), sel ? UI_BLANCO : UI_AZUL_OSC, 1);
		zona(tx, 26, w, 24, Z_TAB + i);
		tx += w + 3;
	}
	int y = 56;
	for (int f = 0; f < N_FILAS; f++) {
		const FilaDef *d = &filas[pestana][f];
		if (d->tipo < 0) break;
		bool fz = enfocado(Z_FILA + f);
		if (d->tipo == F_SEGW) {                    // idioma / modo de imagen: fila doble
			ui_redondeado(6, y, 308, 50, 8, fz ? UI_CELESTE : UI_BLANCO);
			ui_texto(14, y + 3, tr(d->titulo), UI_TINTA, 1);
			if (pestana == 0) {
				const char *ops[4] = { tr(T_AUTO), "English", "Español", "日本語" };
				ui_segmentos(10, y + 22, 300, 25, ops, 4, cfg->idioma);
			} else {
				const char *ops[3] = { tr(T_ESTABLE), tr(T_HD), tr(T_ULTRA) };
				ui_segmentos(10, y + 22, 300, 25, ops, puede_hd ? 3 : 1, puede_hd ? cfg->hd % 3 : 0);
			}
			zona(6, y, 308, 50, Z_FILA + f);
			y += 53;
			continue;
		}
		if (d->tipo == F_BOTON) {
			pastilla(6, y, 308, 28, Z_FILA + f, tr(d->titulo), UI_ROJO, UI_BLANCO, UI_ROJO_OSC);
			y += 31;
			continue;
		}
		ui_redondeado(6, y, 308, 28, 8, fz ? UI_CELESTE : UI_BLANCO);
		ui_texto(14, y + 6, tr(d->titulo), UI_TINTA, 1);
		char v[24];
		valor_fila(pestana, f, v, sizeof(v));
		if (d->tipo == F_TOGGLE) ui_interruptor(266, y + 4, valor_toggle(pestana, f));
		else if (d->tipo == F_PASOS) ui_pasos(192, y + 2, 118, 24, v);
		else if (d->tipo == F_EDITAR) {
			ui_capsula(192, y + 2, 118, 24, 59, UI_BLANCO, UI_BLANCO, UI_AZUL_OSC, 2);
			ui_texto_centrado(192, y + 2, 118, 24, v, UI_AZUL_OSC, 1);
		} else if (d->tipo == F_SEG) {
			const char *ops[2];
			int sel = 0;
			if (pestana == 2 && f == 0) { ops[0] = tr(T_RATON_TECLADO); ops[1] = tr(T_MANDO); sel = cfg->mando; }
			if (pestana == 2 && f == 1) { ops[0] = "Xbox"; ops[1] = "Nintendo"; sel = cfg->ab_nintendo; }
			if (pestana == 2 && f == 4) ui_segmentos(170, y + 2, 140, 24, ops_pantalla, 3, cfg->pantalla);
			else if (pestana == 2 && f == 1) ui_segmentos(128, y + 2, 182, 24, ops, 2, sel);   // "Nintendo" es largo
			else ui_segmentos(158, y + 2, 152, 24, ops, 2, sel);
		}
		zona(6, y, 308, 28, Z_FILA + f);
		y += 31;
	}
}

static bool foco_en_pc;          // Mis PC: poner el foco en el PC elegido al redibujar

static void dibujar(void)
{
	nz = 0;
	switch (pantalla) {
	case P_INICIO:  abajo_inicio(); break;
	case P_ANTES:   abajo_antes(); break;
	case P_MISPC:   abajo_mispc(); break;
	case P_AGREGAR: abajo_agregar(); break;
	case P_AJUSTES: abajo_ajustes(); break;
	}
	if (foco_en_pc) {
		for (int i = 0; i < nz; i++) if (zonas[i].id == Z_PC + pc_sel) foco = i;
		foco_en_pc = false;
		nz = 0;
		abajo_mispc();                  // redibujar con el foco correcto
	}
	if (foco >= nz) foco = nz - 1;    // (antes de anadir "<": no se cae ahi al cambiar de pantalla)
	if (foco < 0) foco = 0;
	if (pantalla != P_INICIO) {
		zona(0, 0, 44, 24, Z_ATRAS);   // al final: no cambia el orden del foco
		if (foco == nz - 1) boton_atras(true);
	}
	switch (pantalla) {                 // arriba depende del foco de abajo
	case P_INICIO:  arriba_inicio(); break;
	case P_ANTES:   arriba_antes(); break;
	case P_MISPC:   arriba_mispc(); break;
	case P_AGREGAR: arriba_agregar(); break;
	case P_AJUSTES: arriba_ajustes(); break;
	}
	ui_presentar();
	sucio = false;
}

void menu_estado(const char *t)
{
	snprintf(estado_txt, sizeof(estado_txt), "%s", t);
	if (pantalla == P_INICIO) {
		arriba_inicio();
		ui_presentar();
	} else {
		sucio = true;
	}
}

// Menus: las dos pantallas con doble bufer y dibujadas fuera de pantalla
static void modo_menu(void)
{
	video_modo_stream(false);
	ui_doble(GFX_TOP, true);
	ui_doble(GFX_BOTTOM, true);
}

// ============================================================= acciones ====
static bool teclado(const char *pista, char *buf, size_t tam, bool numerico, bool vacio_ok)
{
	SwkbdState kb;
	char tmp[96];
	swkbdInit(&kb, numerico ? SWKBD_TYPE_NUMPAD : SWKBD_TYPE_NORMAL, 2, tam - 1);
	swkbdSetHintText(&kb, pista);
	swkbdSetInitialText(&kb, buf);
	swkbdSetButton(&kb, SWKBD_BUTTON_LEFT, tr(T_KB_CANCELAR), false);
	swkbdSetButton(&kb, SWKBD_BUTTON_RIGHT, "OK", true);
	swkbdSetValidation(&kb, vacio_ok ? SWKBD_ANYTHING : SWKBD_NOTBLANK_NOTEMPTY, 0, 0);
	bool ok = swkbdInputText(&kb, tmp, sizeof(tmp)) == SWKBD_BUTTON_CONFIRM;
	modo_menu();                     // el teclado uso las pantallas: rehacerlas
	sucio = true;
	if (!ok) return false;
	size_t l = strlen(tmp);
	if (l >= tam) l = tam - 1;
	memcpy(buf, tmp, l);
	buf[l] = 0;
	return true;
}

// termina de agregar un PC: pide la clave (y el nombre si hace falta) y lo guarda
static void guardar_nuevo(PcGuardado *p, bool pedir_nombre)
{
	if (!teclado(tr(T_KB_CLAVE), p->clave, sizeof(p->clave), false, false)) { menu_estado(tr(T_CANCELADO)); return; }
	if (pedir_nombre && !teclado(tr(T_KB_NOMBRE), p->nombre, sizeof(p->nombre), false, false))
		snprintf(p->nombre, sizeof(p->nombre), "PC");
	int i = config_agregar_pc(cfg, p);
	if (i < 0) { menu_estado(tr(T_LLENO)); return; }
	guardar();
	pc_sel = i;
	menu_estado(tr(T_GUARDADO));
	pantalla = P_INICIO;
	foco = 0;
}

static void agregar_wifi(void)
{
	menu_estado(tr(T_BUSCANDO));
	pantalla = P_INICIO;
	dibujar();
	PcEncontrado pcs[6];
	int n = red_descubrir(cfg->puerto_lan, pcs, 6, 1500);
	pantalla = P_AGREGAR;
	if (n == 0) { menu_estado(tr(T_NO_ENCONTRADO)); pantalla = P_INICIO; return; }
	int sel = 0;
	if (n > 1) {                                // elegir entre varios PCs
		for (;;) {
			cabecera(tr(T_ELIGE_PC), true, NULL);
			for (int i = 0; i < n; i++) {
				char t[48];
				snprintf(t, sizeof(t), "%s  %s", pcs[i].nombre, pcs[i].ip);
				ui_capsula(14, 30 + i * 32, 292, 28, 28, UI_AZUL_CLARO, i == sel ? UI_CELESTE : UI_BLANCO,
				           i == sel ? UI_AMBAR : UI_AZUL_OSC, 2);
				ui_texto(50, 36 + i * 32, t, UI_AZUL_OSC, 1);
			}
			ui_texto_centrado(0, 218, 320, 18, tr(T_ELIGE_HINT), UI_GRIS, 1);
			ui_presentar();
			gspWaitForVBlank();
			if (!aptMainLoop()) return;
			hidScanInput();
			u32 k = hidKeysDown();
			if (k & KEY_DUP) sel = (sel + n - 1) % n;
			if (k & KEY_DDOWN) sel = (sel + 1) % n;
			if (k & KEY_B) { sucio = true; return; }
			if (k & KEY_A) break;
			if (k & KEY_TOUCH) {
				touchPosition tp;
				hidTouchRead(&tp);
				int i = (tp.py - 30) / 32;
				if (tp.py >= 30 && i >= 0 && i < n) { sel = i; break; }
			}
		}
	}
	PcGuardado p;
	memset(&p, 0, sizeof(p));
	snprintf(p.nombre, sizeof(p.nombre), "%s", pcs[sel].nombre);
	snprintf(p.equipo, sizeof(p.equipo), "%s", pcs[sel].nombre);
	snprintf(p.host, sizeof(p.host), "%s", pcs[sel].ip);
	p.puerto = pcs[sel].puerto;
	// ya guardado con otra IP: solo actualizar la direccion
	for (int i = 0; i < cfg->n_pcs; i++)
		if (!cfg->pcs[i].internet && !strcmp(cfg->pcs[i].equipo, p.equipo)) {
			snprintf(cfg->pcs[i].host, sizeof(cfg->pcs[i].host), "%s", p.host);
			cfg->pcs[i].puerto = p.puerto;
			guardar();
			pc_sel = i;
			menu_estado(tr(T_GUARDADO));
			pantalla = P_INICIO;
			return;
		}
	guardar_nuevo(&p, false);
}

static void agregar_internet(void)
{
	PcGuardado p;
	memset(&p, 0, sizeof(p));
	p.internet = 1;
	if (!teclado(tr(T_KB_DIR), p.host, sizeof(p.host), false, false)) return;
	teclado(tr(T_KB_SALA), p.sala, sizeof(p.sala), false, true);
	char num[8];
	snprintf(num, sizeof(num), "%d", p.sala[0] ? 47901 : 47900);
	if (teclado(tr(T_KB_PUERTO), num, 6, true, false)) p.puerto = atoi(num);
	if (p.puerto <= 0) p.puerto = p.sala[0] ? 47901 : 47900;
	snprintf(p.nombre, sizeof(p.nombre), "%.24s", p.sala[0] ? p.sala : p.host);
	guardar_nuevo(&p, true);
}

static void agregar_ip(void)
{
	PcGuardado p;
	memset(&p, 0, sizeof(p));
	p.puerto = cfg->puerto_lan;
	if (!teclado(tr(T_KB_IP), p.host, sizeof(p.host), false, false)) return;
	snprintf(p.nombre, sizeof(p.nombre), "PC");
	guardar_nuevo(&p, true);
}

static void cambiar_fila(int f, int d, int tx)
{
	int t = pestana;
	confirmar_reset = confirmar_reset && t == 3 && f == 3;
	if (t == 0 && f == 0) {
		cfg->idioma = tx >= 0 ? ui_segmento_en(10, 300, 4, tx) : (cfg->idioma + 4 + (d ? d : 1)) % 4;
		textos_idioma(cfg->idioma);
	}
	if (t == 0 && f == 1) cfg->conectar_al_abrir = !cfg->conectar_al_abrir;
	if (t == 0 && f == 2) cfg->cuenta = cfg->cuenta + d < 1 ? 1 : cfg->cuenta + d > 9 ? 9 : cfg->cuenta + d;
	if (t == 0 && f == 3) cfg->preguntar = !cfg->preguntar;
	if (t == 0 && f == 4) cfg->rebuscar = !cfg->rebuscar;
	if (t == 1 && f == 0) cfg->hd = puede_hd ? (tx >= 0 ? ui_segmento_en(10, 300, 3, tx) : (cfg->hd + (d ? d : 1) + 3) % 3) : IMG_ESTABLE;
	if (t == 2 && f == 4) cfg->pantalla = tx >= 0 ? ui_segmento_en(170, 140, 3, tx) : (cfg->pantalla + (d ? d : 1) + 3) % 3;
	if (t == 1 && f == 1) { cfg->calidad_max += d * 5; cfg->calidad_max = cfg->calidad_max < 20 ? 20 : cfg->calidad_max > 95 ? 95 : cfg->calidad_max; }
	if (t == 1 && f == 2) { cfg->fps_max += d * 5; cfg->fps_max = cfg->fps_max < 5 ? 5 : cfg->fps_max > 30 ? 30 : cfg->fps_max; }
	if (t == 1 && f == 3) cfg->calidad_auto = !cfg->calidad_auto;
	if (t == 1 && f == 4) { cfg->zoom += d; cfg->zoom = cfg->zoom < 0 ? 0 : cfg->zoom > 4 ? 4 : cfg->zoom; }
	if (t == 2 && f == 0) cfg->mando = tx >= 0 ? ui_segmento_en(158, 152, 2, tx) : !cfg->mando;
	if (t == 2 && f == 1) cfg->ab_nintendo = tx >= 0 ? ui_segmento_en(128, 182, 2, tx) : !cfg->ab_nintendo;
	if (t == 2 && f == 2) cfg->lr_gatillos = !cfg->lr_gatillos;
	if (t == 2 && f == 3) { cfg->sensibilidad += d; cfg->sensibilidad = cfg->sensibilidad < 1 ? 1 : cfg->sensibilidad > 5 ? 5 : cfg->sensibilidad; }
	if (t == 3 && f == 0 && d == 0) {
		char num[8];
		snprintf(num, sizeof(num), "%d", cfg->puerto_lan);
		if (teclado(tr(T_KB_PUERTO), num, 6, true, false) && atoi(num) > 0) cfg->puerto_lan = atoi(num);
	}
	if (t == 3 && f == 1) { cfg->reintentos += d; cfg->reintentos = cfg->reintentos < 0 ? 0 : cfg->reintentos > 9 ? 9 : cfg->reintentos; }
	if (t == 3 && f == 2) { cfg->espera += d * 5; cfg->espera = cfg->espera < 5 ? 5 : cfg->espera > 30 ? 30 : cfg->espera; }
	if (t == 3 && f == 3 && d == 0) {
		if (confirmar_reset) {
			config_ajustes_defecto(cfg);
			textos_idioma(cfg->idioma);
			confirmar_reset = false;
		} else {
			confirmar_reset = true;
		}
	}
	guardar();
	sucio = true;
}

// pasos: tocar el tercio izquierdo resta, el derecho suma
static int dir_pasos(int tx) { return tx < 0 ? 0 : tx < 192 + 40 ? -1 : tx > 310 - 40 ? 1 : 0; }

enum { R_NADA, R_CONECTAR, R_SALIR };

// ev: 0 = A / toque, -1 = izquierda, +1 = derecha. tx = x del toque (o -1)
static void atras(void);

static int activar(int id, int ev, int tx)
{
	if (id == Z_ATRAS) {
		if (ev) { foco += ev; sucio = true; return R_NADA; }
		atras();
		return R_NADA;
	}
	switch (pantalla) {
	case P_INICIO:
		if (ev) { foco += ev; sucio = true; return R_NADA; }
		if (id == Z_CONECTAR) {
			if (cfg->n_pcs == 0) { pantalla = P_AGREGAR; foco = 0; break; }
			pc_sel = cfg->favorito >= 0 ? cfg->favorito : 0;
			if (!cfg->preguntar) return R_CONECTAR;
			pantalla = P_ANTES; foco = FOCO_CONECTAR_YA; recordar_tmp = 0;
		}
		if (id == Z_MISPC) { pantalla = P_MISPC; foco = 0; confirmar_borrar = false; pc_sel = cfg->favorito > 0 ? cfg->favorito : 0; }
		if (id == Z_AGREGAR) { pantalla = P_AGREGAR; foco = 0; }
		if (id == Z_AJUSTES) { pantalla = P_AJUSTES; foco = 4; pestana = 0; }
		if (id == Z_SALIR) return R_SALIR;
		break;
	case P_ANTES:
		if (id >= Z_ESTABLE && id <= Z_ULTRA) {
			if (ev) cfg->hd = puede_hd ? (cfg->hd + ev + 3) % 3 : IMG_ESTABLE;
			else cfg->hd = puede_hd ? id - Z_ESTABLE : IMG_ESTABLE;
		}
		if (id == Z_PANTALLA)
			cfg->pantalla = ev ? (cfg->pantalla + ev + 3) % 3 : (tx >= 0 ? ui_segmento_en(166, 140, 3, tx) : (cfg->pantalla + 1) % 3);
		if (id == Z_BOTONES) cfg->mando = ev ? !cfg->mando : (tx >= 0 ? ui_segmento_en(166, 140, 2, tx) : !cfg->mando);
		if (id == Z_ZOOM) {
			int d = ev ? ev : (tx >= 0 ? (tx < 186 + 40 ? -1 : tx > 306 - 40 ? 1 : 0) : 1);
			cfg->zoom = (cfg->zoom + d + 5) % 5;
		}
		if (id == Z_RECORDAR && !ev) recordar_tmp = !recordar_tmp;
		if (id == Z_CONECTAR_YA && !ev) {
			if (recordar_tmp) cfg->preguntar = 0;
			guardar();
			return R_CONECTAR;
		}
		guardar();
		break;
	case P_MISPC:
		if (id >= Z_PC && id < Z_PC + MAX_PCS) {
			if (ev) { foco += ev; break; }
			if (pc_sel == id - Z_PC && tx >= 0) {        // segundo toque al mismo PC: conectar
				if (!cfg->preguntar) return R_CONECTAR;
				pantalla = P_ANTES; foco = FOCO_CONECTAR_YA; recordar_tmp = 0;
				break;
			}
			pc_sel = id - Z_PC;
			confirmar_borrar = false;
		}
		if (ev && (id == Z_PC_CONECTAR || id == Z_PC_FAV || id == Z_PC_BORRAR)) { foco += ev; break; }
		if (id == Z_PC_CONECTAR) {
			if (!cfg->preguntar) return R_CONECTAR;
			pantalla = P_ANTES; foco = FOCO_CONECTAR_YA; recordar_tmp = 0;
		}
		if (id == Z_PC_FAV) { cfg->favorito = pc_sel; guardar(); }
		if (id == Z_PC_BORRAR) {
			if (confirmar_borrar) {
				config_borrar_pc(cfg, pc_sel);
				guardar();
				confirmar_borrar = false;
				if (pc_sel >= cfg->n_pcs) pc_sel = cfg->n_pcs - 1;
				if (pc_sel < 0) pc_sel = 0;
			} else {
				confirmar_borrar = true;
			}
		}
		if (id == Z_PC_AGREGAR) { pantalla = P_AGREGAR; foco = 0; }
		break;
	case P_AGREGAR:
		if (ev) { foco += ev; break; }
		if (cfg->n_pcs >= MAX_PCS) { menu_estado(tr(T_LLENO)); pantalla = P_INICIO; break; }
		if (id == Z_WIFI) agregar_wifi();
		if (id == Z_INTERNET) agregar_internet();
		if (id == Z_IP) agregar_ip();
		break;
	case P_AJUSTES:
		if (id >= Z_TAB && id < Z_TAB + 4) {
			if (ev) { pestana = (pestana + ev + 4) % 4; }
			else pestana = id - Z_TAB;
			confirmar_reset = false;
			break;
		}
		if (id >= Z_FILA && id < Z_FILA + N_FILAS) {
			int f = id - Z_FILA;
			int tipo = filas[pestana][f].tipo;
			if (ev) {
				if (tipo == F_PASOS) cambiar_fila(f, ev, -1);
				else if (tipo == F_SEG || tipo == F_SEGW || tipo == F_TOGGLE) cambiar_fila(f, ev, -1);
			} else {
				int d = tipo == F_PASOS ? dir_pasos(tx) : 0;
				if (tipo == F_PASOS && tx < 0) d = 1;
				if (tipo == F_PASOS && d == 0) break;
				int segx = ((tipo == F_SEG || tipo == F_SEGW) && tx >= 0) ? tx : -1;
				cambiar_fila(f, d, segx);
			}
		}
		break;
	}
	if (foco < 0) foco = 0;
	sucio = true;
	return R_NADA;
}

static void atras(void)
{
	if (pantalla == P_INICIO) return;
	if (pantalla == P_MISPC && confirmar_borrar) { confirmar_borrar = false; sucio = true; return; }
	pantalla = P_INICIO;
	foco = 0;
	confirmar_reset = false;
	sucio = true;
}

// ================================================================= bucle ====
void menu_iniciar(Config *c, bool nuevo, bool hd)
{
	cfg = c;
	es_new = nuevo;
	puede_hd = hd;
	if (!puede_hd) cfg->hd = 0;
	snprintf(estado_txt, sizeof(estado_txt), "%s", tr(cfg->n_pcs ? T_LISTO : T_SIN_PC));
	pc_sel = cfg->favorito >= 0 ? cfg->favorito : 0;
}

int menu_ejecutar(bool arranque)
{
	modo_menu();
	pantalla = P_INICIO;
	foco = 0;
	sucio = true;
	cuenta_hasta = 0;
	const PcGuardado *fav = cfg->favorito >= 0 && cfg->favorito < cfg->n_pcs ? &cfg->pcs[cfg->favorito] : NULL;
	if (arranque && fav && fav->clave[0]) {
		if (cfg->auto_prueba == 2 || cfg->auto_prueba == 3 || (cfg->auto_prueba >= 20 && cfg->auto_prueba <= 22)) { pc_sel = cfg->favorito; return pc_sel; }      // pruebas en emulador
		if (cfg->conectar_al_abrir) cuenta_hasta = osGetTime() + cfg->cuenta * 1000;
	}
	if (arranque && cfg->auto_prueba >= 10 && cfg->auto_prueba <= 17) {      // pruebas: abrir una pantalla
		pantalla = cfg->auto_prueba > 14 ? P_AJUSTES : cfg->auto_prueba - 10;   // 15..17: pestanas 2..4
		foco = pantalla == P_ANTES ? FOCO_CONECTAR_YA : pantalla == P_AJUSTES ? 4 : 0;
		pestana = cfg->auto_prueba > 14 ? cfg->auto_prueba - 14 : 0;
		pc_sel = cfg->favorito >= 0 ? cfg->favorito : 0;
	}
	int ultimo_seg = -1;
	int toque_zona = -1, toque_x = 0;
	touchPosition toque_ult = { 0, 0 };
	while (aptMainLoop()) {
		if (cuenta_hasta) {
			u64 ahora = osGetTime();
			if (ahora >= cuenta_hasta) {
				cuenta_hasta = 0;
				pc_sel = cfg->favorito;
				return pc_sel;
			}
			int seg = (int)((cuenta_hasta - ahora + 999) / 1000);
			if (seg != ultimo_seg) {
				ultimo_seg = seg;
				char t[160], linea[100];
				snprintf(linea, sizeof(linea), tr(T_CONECTANDO_EN), fav->nombre, seg);
				snprintf(t, sizeof(t), "%s %s", linea, tr(T_CANCELAR_HINT));
				snprintf(estado_txt, sizeof(estado_txt), "%s", t);
				sucio = true;
			}
		}
		if (sucio) dibujar();
		gspWaitForVBlank();
		hidScanInput();
		u32 k = hidKeysDown();
		// tactil: al apoyar el dedo se marca la pastilla; se activa al levantarlo dentro de ella
		if (hidKeysHeld() & KEY_TOUCH) hidTouchRead(&toque_ult);
		if ((hidKeysUp() & KEY_TOUCH) && toque_zona >= 0) {
			int z = toque_zona;
			toque_zona = -1;
			if (z < nz && zona_en(toque_ult.px, toque_ult.py) == z) {
				int r = activar(zonas[z].id, 0, toque_x);
				if (r == R_CONECTAR) {
					pantalla = P_INICIO;
					foco = 0;
					dibujar();
					return pc_sel;
				}
				if (r == R_SALIR) return -1;
			}
			continue;
		}
		if (!k) continue;
		if (cuenta_hasta) {                     // cualquier tecla o toque cancela la conexion automatica
			cuenta_hasta = 0;
			snprintf(estado_txt, sizeof(estado_txt), "%s", tr(T_CANCELADO));
			sucio = true;
			continue;
		}
		int r = R_NADA;
		if (k & KEY_TOUCH) {
			touchPosition tp;
			hidTouchRead(&tp);
			toque_ult = tp;
			int z = zona_en(tp.px, tp.py);
			if (z >= 0) { foco = z; toque_zona = z; toque_x = tp.px; sucio = true; }
		}
		bool en_lista = pantalla == P_MISPC && foco >= 0 && foco < nz && zonas[foco].id >= Z_PC && zonas[foco].id < Z_PC + MAX_PCS;
		if (en_lista && (k & KEY_DUP) && pc_sel > 0) {
			pc_sel--; foco_en_pc = true; confirmar_borrar = false; sucio = true; k &= ~KEY_DUP;
		} else if (en_lista && (k & KEY_DDOWN) && pc_sel < cfg->n_pcs - 1) {
			pc_sel++; foco_en_pc = true; confirmar_borrar = false; sucio = true; k &= ~KEY_DDOWN;
		}
		if (nz > 0) {
			if (k & KEY_DUP) { foco = (foco + nz - 1) % nz; sucio = true; }
			if (k & KEY_DDOWN) { foco = (foco + 1) % nz; sucio = true; }
			if (k & KEY_DLEFT) r = activar(zonas[foco].id, -1, -1);
			if (k & KEY_DRIGHT) r = activar(zonas[foco].id, 1, -1);
			if (k & KEY_A) r = activar(zonas[foco].id, 0, -1);
		}
		if (k & KEY_B) atras();
		if (pantalla == P_AJUSTES && (k & (KEY_L | KEY_R))) {
			pestana = (pestana + ((k & KEY_R) ? 1 : 3)) % 4;
			foco = 4;
			sucio = true;
		}
		if (pantalla == P_MISPC && (k & KEY_X)) { pantalla = P_AGREGAR; foco = 0; sucio = true; }
		if (k & KEY_START && pantalla == P_INICIO && cfg->n_pcs) {
			pc_sel = cfg->favorito >= 0 ? cfg->favorito : 0;
			return pc_sel;
		}
		if (r == R_CONECTAR) {
			pantalla = P_INICIO;                    // la caja de Inicio muestra el estado de la conexion
			foco = 0;
			dibujar();
			return pc_sel;
		}
		if (r == R_SALIR) return -1;
	}
	return -1;
}
