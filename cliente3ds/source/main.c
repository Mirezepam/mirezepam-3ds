// Mirezepam - escritorio remoto para Nintendo 3DS (pensado para la Old 3DS).
#include <3ds.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "config.h"
#include "cursor.h"
#include "menu.h"
#include "panel.h"
#include "red.h"
#include "textos.h"
#include "ui.h"
#include "video.h"

static Config cfg;
static bool es_new;
static bool puede_hd = true;     // la Old 2DS no tiene el modo de 800 px
static bool ancho800;            // sesion actual en HD
static volatile bool refrescar;
static bool panel_activo;        // vista == PANT_ARRIBA: abajo esta el panel
static int vista;                // PANT_ARRIBA / PANT_ABAJO / PANT_AMBAS
static int vista_alt = PANT_AMBAS;   // la que pone SELECT+A desde el panel
static int frames_seg;

static void apt_cb(APT_HookType tipo, void *param)
{
	(void)param;
	if (tipo == APTHOOK_ONRESTORE || tipo == APTHOOK_ONWAKEUP) refrescar = true;
}

static int cmd(Conexion *c, u8 n)
{
	u8 m[2] = { M_CMD, n };
	return con_enviar(c, m, 2);
}

static void put16(u8 *p, int v) { p[0] = v; p[1] = v >> 8; }
static void put32(u8 *p, u32 v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }
static u16 get16(const u8 *p) { return p[0] | (p[1] << 8); }
static u32 get32(const u8 *p) { return p[0] | (p[1] << 8) | (p[2] << 16) | ((u32)p[3] << 24); }

// Teclado nativo de la 3DS. modo: PANEL_TECLADO, PANEL_BUSCAR o PANEL_WEB
static void teclado_pc(Conexion *c, int modo)
{
	char texto[256] = "";
	SwkbdState kb;
	u8 flags = 0;
	if (modo == PANEL_TECLADO) {
		swkbdInit(&kb, SWKBD_TYPE_NORMAL, 3, 255);
		swkbdSetHintText(&kb, tr(T_KB_ESCRIBE));
		swkbdSetButton(&kb, SWKBD_BUTTON_LEFT, tr(T_KB_CANCELAR), false);
		swkbdSetButton(&kb, SWKBD_BUTTON_MIDDLE, tr(T_KB_ESCRIBIR), true);
		swkbdSetButton(&kb, SWKBD_BUTTON_RIGHT, tr(T_KB_ENTER), true);
		swkbdSetFeatures(&kb, SWKBD_MULTILINE | SWKBD_PREDICTIVE_INPUT | SWKBD_DEFAULT_QWERTY);
	} else {
		swkbdInit(&kb, SWKBD_TYPE_NORMAL, 2, 255);
		swkbdSetHintText(&kb, tr(modo == PANEL_BUSCAR ? T_KB_BUSCAR_HINT : T_KB_WEB_HINT));
		swkbdSetButton(&kb, SWKBD_BUTTON_LEFT, tr(T_KB_CANCELAR), false);
		swkbdSetButton(&kb, SWKBD_BUTTON_RIGHT, tr(modo == PANEL_BUSCAR ? T_KB_BUSCAR : T_KB_IR), true);
		swkbdSetFeatures(&kb, SWKBD_PREDICTIVE_INPUT | SWKBD_DEFAULT_QWERTY);
		flags = TXT_ENTER | (modo == PANEL_BUSCAR ? TXT_BUSCAR : TXT_WEB);
	}
	swkbdSetValidation(&kb, SWKBD_NOTBLANK_NOTEMPTY, 0, 0);
	SwkbdButton b = swkbdInputText(&kb, texto, sizeof(texto));
	refrescar = true;                // el applet uso las pantallas: repintar todo
	if (b == SWKBD_BUTTON_LEFT || b == SWKBD_BUTTON_NONE || !texto[0]) return;
	if (modo == PANEL_TECLADO && b == SWKBD_BUTTON_RIGHT) flags |= TXT_ENTER;
	u8 m[260];
	m[0] = M_TEXTO;
	m[1] = flags;
	size_t l = strlen(texto);
	memcpy(m + 2, texto, l);
	con_enviar(c, m, l + 2);
}

// M_CONFIG v4: ancho de arriba, idioma y los ajustes de imagen/control que aplica el PC
static void enviar_config(Conexion *c)
{
	int ancho = ancho800 ? 800 : 400;
	u8 flags = (cfg.calidad_auto ? 1 : 0) | (cfg.mando ? 2 : 0) | (cfg.ab_nintendo ? 4 : 0) | (cfg.lr_gatillos ? 8 : 0)
	         | (cfg.hd == IMG_ULTRA && ancho800 ? 16 : 0)
	         | 32                        // entiende recortes: solo viaja el rectangulo que cambio
	         | 64;                       // dibuja el cursor ella misma (M_CURSOR)
	u8 m[8] = { M_CONFIG, (u8)ancho, (u8)(ancho >> 8), (u8)(textos_actual() - IDIOMA_EN),
	            (u8)cfg.calidad_max, (u8)cfg.fps_max, (u8)cfg.zoom, flags };
	con_enviar(c, m, sizeof(m));
}

static void preparar_abajo(void);

// Estable -> HD -> Ultra -> Estable (sin HD en la Old 2DS)
static void cambiar_hd(Conexion *c)
{
	cfg.hd = puede_hd ? (cfg.hd + 1) % 3 : IMG_ESTABLE;
	config_guardar(&cfg);
	ancho800 = cfg.hd && puede_hd;
	video_modo_stream(ancho800);
	preparar_abajo();
	enviar_config(c);
}

// pantalla de abajo: panel (doble bufer, dibujado fuera de pantalla) o video del PC
static void preparar_abajo(void)
{
	if (panel_activo) {
		ui_doble(GFX_BOTTOM, true);
		panel_invalidar();
	} else {
		video_abajo_directo();
		panel_volver_preparar();
		panel_volver_mostrar();
	}
}

static void poner_vista(Conexion *c, int v)
{
	vista = v;
	panel_activo = v == PANT_ARRIBA;
	if (v != PANT_ARRIBA) vista_alt = v;
	cmd(c, v == PANT_ARRIBA ? CMD_ABAJO_PANEL : v == PANT_ABAJO ? CMD_SOLO_ABAJO : CMD_ABAJO_PC);
	if (v == PANT_ABAJO) {                  // arriba en negro: no llega mas imagen ahi
		video_modo_stream(ancho800);
		cursor_ocultar();
	}
	preparar_abajo();
	cmd(c, CMD_REFRESCAR);
}

// M_FRAME: [tipo u8][id u32][n u8][flags u8]  n x cabecera  JPEGs...
//   cabecera: [pantalla u8][fila u16][filas u16]{[x0 u16][ancho u16] si FR_RECORTES}[largo u32]
static int procesar_frame(Conexion *c, const u8 *m, size_t n)
{
	if (n < 7) return -1;
	u32 id = get32(m + 1);
	int nb = m[5];
	bool recortes = m[6] & 1;
	int tam = recortes ? 13 : 9;
	const u8 *cab = m + 7;
	size_t dat = 7 + (size_t)nb * tam;
	if (dat > n) return -1;
	u64 t0 = osGetTime();
	for (int i = 0; i < nb; i++, cab += tam) {
		int pant = cab[0], fila = get16(cab + 1), filas = get16(cab + 3);
		int x0 = recortes ? get16(cab + 5) : 0, ancho = recortes ? get16(cab + 7) : 240;
		size_t largo = get32(cab + (recortes ? 9 : 5));
		if (dat + largo > n) return -1;
		// solo se decodifica lo que se ve (por si llega una banda vieja tras cambiar de vista)
		bool visible = pant ? !panel_activo : vista != PANT_ABAJO;
		gfxScreen_t scr = pant ? GFX_BOTTOM : GFX_TOP;
		u16 fw, fh;
		u8 *fb = gfxGetFramebuffer(scr, GFX_LEFT, &fw, &fh);
		if (visible && pant == 1 && fila < panel_volver_borde()) {
			// franja bajo la pastilla "< Panel": se arma fuera de pantalla (con lo que ya
			// habia) y se copia ya con la pastilla encima: nunca se ve sin ella
			static u8 temporal[240 * 320 * 3];
			if (fh == 320 && fila + filas <= 320) {
				memcpy(temporal + fila * 720, fb + fila * 720, filas * 720);
				if (video_decodificar_en(temporal, 320, fila, filas, x0, ancho, m + dat, largo) == 0) {
					panel_volver_sobre(temporal);
					memcpy(fb + fila * 720, temporal + fila * 720, filas * 720);
				}
			}
		} else if (visible) {
			bool tapa = pant == 0 && cursor_banda_antes(fila, filas, x0, ancho);
			video_decodificar_en(fb, fh, fila, filas, x0, ancho, m + dat, largo);
			if (tapa) cursor_banda_despues();
		}
		dat += largo;
	}
	if (vista != PANT_ABAJO) cursor_banda_despues();   // por si la pantalla se limpio (cambio de modo)
	video_presentar(!panel_activo);
	frames_seg++;
	u32 ms = (u32)(osGetTime() - t0);
	u8 ack[7] = { M_ACK };
	put32(ack + 1, id);
	put16(ack + 5, ms > 65535 ? 65535 : ms);
	return con_enviar(c, ack, sizeof(ack));
}

static void leer_sistema(void)
{
	u8 bat = 0, carga = 0;
	PTMU_GetBatteryLevel(&bat);
	PTMU_GetBatteryChargeState(&carga);
	panel_sistema(bat, carga, osGetWifiStrength());
}

enum { FIN_USUARIO, FIN_ERROR, FIN_APP };

static int sesion(Conexion *c)
{
	aptHookCookie cookie;
	aptHook(&cookie, apt_cb, NULL);
	ancho800 = cfg.hd && puede_hd;
	video_modo_stream(ancho800);

	u8 ultimo[18] = { 0 };
	u64 t_envio = 0, t_fps = osGetTime(), t_sis = 0;
	bool combo = false, toque_volver = false;
	int fin = FIN_APP;
	frames_seg = 0;
	panel_iniciar(cfg.sensibilidad, cfg.mando);       // modo mando: la zona tactil empieza como stick
	enviar_config(c);
	vista_alt = cfg.pantalla != PANT_ARRIBA ? cfg.pantalla : PANT_AMBAS;
	poner_vista(c, cfg.auto_prueba == 3 ? PANT_AMBAS : cfg.pantalla);   // auto=3: pruebas
	if (cfg.auto_prueba >= 20 && cfg.auto_prueba <= 23) panel_pagina(cfg.auto_prueba - 20);

	while (aptMainLoop()) {
		if (refrescar) {
			refrescar = false;
			video_modo_stream(ancho800);
			preparar_abajo();
			cmd(c, CMD_REFRESCAR);
		}
		hidScanInput();
		u32 down = hidKeysDown(), held = hidKeysHeld(), up = hidKeysUp();

		// ---- atajos con SELECT
		if (down & KEY_SELECT) combo = false;
		if (held & KEY_SELECT) {
			u8 accion = 0;
			if (down & KEY_START) { fin = FIN_USUARIO; break; }
			if (down & KEY_R) accion = CMD_VISTA;
			if (down & KEY_L) accion = CMD_MODO;
			if (down & KEY_Y) accion = CMD_PERFIL;
			if (down & KEY_B) accion = CMD_REFRESCAR;
			if (down & KEY_DUP) accion = CMD_CALIDAD_MAS;
			if (down & KEY_DDOWN) accion = CMD_CALIDAD_MENOS;
			if (down & (KEY_DLEFT | KEY_DRIGHT)) accion = CMD_MONITOR;
			if (accion) { combo = true; cmd(c, accion); }
			if (down & KEY_A) { combo = true; poner_vista(c, panel_activo ? vista_alt : PANT_ARRIBA); }
			if (down & KEY_X) { combo = true; teclado_pc(c, PANEL_TECLADO); }
		}
		if ((up & KEY_SELECT) && !combo) cmd(c, CMD_SELECT);

		// ---- controles
		u32 teclas = held & ~(KEY_SELECT | KEY_TOUCH);
		if (held & KEY_SELECT) teclas = 0;
		circlePosition cp, cs = { 0, 0 };
		hidCircleRead(&cp);
		if (es_new) hidCstickRead(&cs);
		touchPosition tp = { 0, 0 };
		u8 toca = (held & KEY_TOUCH) ? 1 : 0;
		if (toca) hidTouchRead(&tp);
		if (panel_activo) {
			int a = panel_tactil(c, toca, tp.px, tp.py);
			if (a >= PANEL_CMD) cmd(c, a - PANEL_CMD);
			else if (a >= PANEL_ATAJO && a < PANEL_ATAJO + 8) {
				u8 m2[2] = { M_ATAJO, (u8)(a - PANEL_ATAJO) };
				con_enviar(c, m2, 2);
			}
			else switch (a) {
			case PANEL_TECLADO:
			case PANEL_BUSCAR:
			case PANEL_WEB:     teclado_pc(c, a); break;
			case PANEL_VER_PC:  poner_vista(c, PANT_AMBAS); break;
			case PANEL_SOLO_ABAJO: poner_vista(c, PANT_ABAJO); break;
			case PANEL_SENS:    cfg.sensibilidad = panel_sensibilidad(); config_guardar(&cfg); break;
			case PANEL_DESCONECTAR: fin = FIN_USUARIO; break;
			case PANEL_HD:      cambiar_hd(c); break;
			}
			if (fin == FIN_USUARIO) break;
			panel_enviar(c);
			int sx, sy;                  // modo Stick: la pantalla tactil hace de joystick derecho
			panel_stick(&sx, &sy);
			if (sx || sy) { cs.dx = sx; cs.dy = sy; }
			toca = 0;                    // el PC no recibe el tactil absoluto
			tp.px = tp.py = 0;
		} else {
			// Ver PC: la pastilla "< Panel" de la esquina vuelve al panel
			if ((down & KEY_TOUCH) && panel_volver_en(tp.px, tp.py)) toque_volver = true;
			if (toque_volver) {
				toca = 0;
				tp.px = tp.py = 0;
				if (!(held & KEY_TOUCH)) { toque_volver = false; poner_vista(c, PANT_ARRIBA); }
			}
		}
		u8 m[18];
		m[0] = M_INPUT;
		put32(m + 1, teclas);
		put16(m + 5, cp.dx); put16(m + 7, cp.dy);
		put16(m + 9, cs.dx); put16(m + 11, cs.dy);
		m[13] = toca;
		put16(m + 14, tp.px); put16(m + 16, tp.py);
		u64 ahora = osGetTime();
		// solo se manda si cambio algo (o cada 500 ms como latido): menos paquetes = Wi-Fi libre para video
		bool cambio = memcmp(m, ultimo, sizeof(m)) != 0;
		if ((cambio && ahora - t_envio >= 8) || ahora - t_envio >= 500) {
			if (con_enviar(c, m, sizeof(m)) < 0) { fin = FIN_ERROR; break; }
			memcpy(ultimo, m, sizeof(m));
			t_envio = ahora;
		}

		// ---- red y video
		con_esperar(c, 4);
		u8 *msg; size_t n;
		int r;
		while ((r = con_recibir(c, &msg, &n)) == 1) {
			if (msg[0] == M_FRAME && procesar_frame(c, msg, n) < 0) { r = -1; break; }
			if (msg[0] == M_ESTADO) panel_estado((const char *)msg + 1, n - 1);
			if (msg[0] == M_ATAJOS) panel_atajos(msg, n);
			if (msg[0] == M_CURSOR && n >= 5 && vista != PANT_ABAJO)
				cursor_poner((s16)get16(msg + 1), (s16)get16(msg + 3));
		}
		if (r < 0) { fin = FIN_ERROR; break; }

		if (ahora - t_fps >= 1000) {
			panel_fps(frames_seg);
			frames_seg = 0;
			t_fps = ahora;
		}
		if (ahora - t_sis >= 2000) {
			leer_sistema();
			t_sis = ahora;
		}
		if (panel_activo && panel_dibujar()) ui_presentar();
	}
	aptUnhook(&cookie);
	gfxSetWide(false);
	// las dos pantallas vuelven a la interfaz (arriba se ve el estado de la reconexion;
	// abajo no se queda el ultimo cuadro del PC congelado)
	ui_doble(GFX_TOP, true);
	ui_doble(GFX_BOTTOM, true);
	ui_destino(GFX_BOTTOM);
	ui_rect(0, 0, 320, 240, UI_CELESTE2);
	ui_pastilla_pixel(106, 95, 6);
	ui_presentar();
	return fin;
}

// El PC no contesto en su IP de siempre: buscarlo por su nombre en la red local.
static bool rebuscar_pc(PcGuardado *pc)
{
	if (pc->internet || !pc->equipo[0] || !cfg.rebuscar) return false;
	char t[96];
	snprintf(t, sizeof(t), tr(T_REBUSCANDO), pc->nombre);
	menu_estado(t);
	PcEncontrado pcs[6];
	int n = red_descubrir(pc->puerto, pcs, 6, 1500);
	for (int i = 0; i < n; i++)
		if (!strcmp(pcs[i].nombre, pc->equipo) && strcmp(pcs[i].ip, pc->host) != 0) {
			snprintf(pc->host, sizeof(pc->host), "%s", pcs[i].ip);
			config_guardar(&cfg);
			return true;
		}
	return false;
}

// Conecta y mantiene la sesion; si se corta, reintenta solo.
static void conectar_y_usar(int indice)
{
	PcGuardado *pc = &cfg.pcs[indice];
	char err[128] = "";
	bool rebuscado = false;
	for (int intento = 0; intento <= cfg.reintentos; intento++) {
		if (intento > 0) {
			char t[180];
			snprintf(t, sizeof(t), tr(T_REINTENTANDO), err, intento, cfg.reintentos);
			menu_estado(t);
			u64 hasta = osGetTime() + 1500 * intento;
			while (osGetTime() < hasta && aptMainLoop()) {
				hidScanInput();
				if (hidKeysDown() & KEY_B) { menu_estado(tr(T_CANCELADO)); return; }
				gspWaitForVBlank();
			}
		}
		Conexion c;
		int r = con_abrir(&c, pc, cfg.espera, es_new, menu_estado, err, sizeof(err));
		if (r != ERR_OK) {
			if (r == ERR_CLAVE || r == ERR_VERSION || r == ERR_CONFIG) break;   // reintentar no lo arregla
			if (!rebuscado && rebuscar_pc(pc)) { rebuscado = true; intento--; }
			continue;
		}
		// el PC dice su nombre real: sirve para encontrarlo si cambia de IP
		if (c.nombre_host[0] && strcmp(pc->equipo, c.nombre_host) != 0) {
			snprintf(pc->equipo, sizeof(pc->equipo), "%s", c.nombre_host);
			if (!pc->nombre[0] || !strcmp(pc->nombre, "PC")) snprintf(pc->nombre, sizeof(pc->nombre), "%s", c.nombre_host);
			config_guardar(&cfg);
		}
		int fin = sesion(&c);
		con_cerrar(&c);
		if (fin != FIN_ERROR) {
			menu_estado(tr(T_DESCONECTADO));
			return;
		}
		snprintf(err, sizeof(err), "%s", tr(T_PERDIDA));
		intento = 0;               // la sesion funciono: el contador vuelve a empezar
	}
	menu_estado(err);
}

int main(void)
{
	gfxInitDefault();
	APT_CheckNew3DS(&es_new);
	if (es_new) osSetSpeedupEnable(true);      // 804 MHz en New 3DS
	psInit();
	ptmuInit();
	if (R_SUCCEEDED(cfguInit())) {
		u8 modelo = 0;
		if (R_SUCCEEDED(CFGU_GetSystemModel(&modelo)) && modelo == CFG_MODEL_2DS) puede_hd = false;
		cfguExit();
	}
	if (es_new) irrstInit();
	video_iniciar();

	if (config_cargar(&cfg) < 0) config_guardar(&cfg);
	textos_idioma(cfg.idioma);
	menu_iniciar(&cfg, es_new, puede_hd);
	if (red_iniciar() < 0) menu_estado(tr(T_E_RED));

	bool arranque = true;
	while (aptMainLoop()) {
		int pc = menu_ejecutar(arranque);
		arranque = false;
		if (pc < 0 || pc >= cfg.n_pcs) break;
		conectar_y_usar(pc);
	}

	video_fin();
	red_fin();
	if (es_new) irrstExit();
	ptmuExit();
	psExit();
	gfxExit();
	return 0;
}
