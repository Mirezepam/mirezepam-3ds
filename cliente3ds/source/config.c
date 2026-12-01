#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#include "config.h"
#include "textos.h"

void config_ajustes_defecto(Config *c)
{
	c->idioma = IDIOMA_AUTO;
	c->conectar_al_abrir = 1;
	c->cuenta = 3;
	c->preguntar = 1;
	c->rebuscar = 1;
	c->hd = IMG_HD;
	c->pantalla = PANT_ARRIBA;
	c->calidad_max = 60;
	c->fps_max = 30;
	c->calidad_auto = 1;
	c->zoom = 0;
	c->mando = 0;
	c->ab_nintendo = 0;
	c->lr_gatillos = 1;          // L/R = LT/RT; abajo + L/R = LB/RB (los juegos piden mas los gatillos)
	c->sensibilidad = 3;
	c->puerto_lan = 47900;
	c->reintentos = 5;
	c->espera = 10;
}

void config_defecto(Config *c)
{
	memset(c, 0, sizeof(*c));
	config_ajustes_defecto(c);
	c->favorito = -1;
}

static void copiar(char *dst, size_t n, const char *src)
{
	snprintf(dst, n, "%s", src);
}

static int entre(int v, int a, int b) { return v < a ? a : v > b ? b : v; }

int config_cargar(Config *c)
{
	config_defecto(c);
	FILE *f = fopen(RUTA_CFG, "r");
	if (!f) return -1;
	char linea[200];
	PcGuardado *pc = NULL;
	// formato viejo (v0.1-v0.4): un solo PC en las claves generales
	PcGuardado viejo;
	memset(&viejo, 0, sizeof(viejo));
	viejo.puerto = 47900;
	int viejo_relay = 0, viejo_prelay = 47901;
	char viejo_relay_host[64] = "";
	while (fgets(linea, sizeof(linea), f)) {
		linea[strcspn(linea, "\r\n")] = 0;
		if (!strcmp(linea, "[pc]")) {
			pc = c->n_pcs < MAX_PCS ? &c->pcs[c->n_pcs++] : NULL;
			if (pc) { memset(pc, 0, sizeof(*pc)); pc->puerto = 47900; }
			continue;
		}
		char *eq = strchr(linea, '=');
		if (!eq) continue;
		*eq = 0;
		const char *k = linea, *v = eq + 1;
		int n = atoi(v);
		if (pc) {
			if      (!strcmp(k, "nombre"))   copiar(pc->nombre, sizeof(pc->nombre), v);
			else if (!strcmp(k, "equipo"))   copiar(pc->equipo, sizeof(pc->equipo), v);
			else if (!strcmp(k, "internet")) pc->internet = n;
			else if (!strcmp(k, "host"))     copiar(pc->host, sizeof(pc->host), v);
			else if (!strcmp(k, "puerto"))   pc->puerto = n;
			else if (!strcmp(k, "sala"))     copiar(pc->sala, sizeof(pc->sala), v);
			else if (!strcmp(k, "clave"))    copiar(pc->clave, sizeof(pc->clave), v);
			continue;
		}
		if      (!strcmp(k, "idioma"))            c->idioma = !strcmp(v, "en") ? IDIOMA_EN : !strcmp(v, "es") ? IDIOMA_ES : !strcmp(v, "ja") ? IDIOMA_JA : IDIOMA_AUTO;
		else if (!strcmp(k, "conectar_al_abrir")) c->conectar_al_abrir = n;
		else if (!strcmp(k, "cuenta"))            c->cuenta = entre(n, 1, 9);
		else if (!strcmp(k, "preguntar"))         c->preguntar = n;
		else if (!strcmp(k, "rebuscar"))          c->rebuscar = n;
		else if (!strcmp(k, "imagen"))            c->hd = !strcmp(v, "ultra") ? IMG_ULTRA : !strcmp(v, "estable") ? IMG_ESTABLE : IMG_HD;
		else if (!strcmp(k, "pantalla"))          c->pantalla = !strcmp(v, "abajo") ? PANT_ABAJO : !strcmp(v, "ambas") ? PANT_AMBAS : PANT_ARRIBA;
		else if (!strcmp(k, "calidad_max"))       c->calidad_max = entre(n, 20, 95);
		else if (!strcmp(k, "fps_max"))           c->fps_max = entre(n, 5, 30);
		else if (!strcmp(k, "calidad_auto"))      c->calidad_auto = n;
		else if (!strcmp(k, "zoom"))              c->zoom = entre(n, 0, 4);
		else if (!strcmp(k, "mando"))             c->mando = n;
		else if (!strcmp(k, "ab_nintendo"))       c->ab_nintendo = n;
		else if (!strcmp(k, "lr_gatillos"))       c->lr_gatillos = n;
		else if (!strcmp(k, "sensibilidad"))      c->sensibilidad = entre(n, 1, 5);
		else if (!strcmp(k, "puerto_lan"))        c->puerto_lan = n;
		else if (!strcmp(k, "reintentos"))        c->reintentos = entre(n, 0, 9);
		else if (!strcmp(k, "espera"))            c->espera = entre(n, 5, 30);
		else if (!strcmp(k, "favorito"))          c->favorito = n;
		else if (!strcmp(k, "auto"))              c->auto_prueba = n;
		// claves del formato viejo
		else if (!strcmp(k, "modo"))         viejo_relay = !strcmp(v, "relay");
		else if (!strcmp(k, "host"))         copiar(viejo.host, sizeof(viejo.host), v);
		else if (!strcmp(k, "puerto"))       viejo.puerto = n;
		else if (!strcmp(k, "relay"))        copiar(viejo_relay_host, sizeof(viejo_relay_host), v);
		else if (!strcmp(k, "puerto_relay")) viejo_prelay = n;
		else if (!strcmp(k, "sala"))         copiar(viejo.sala, sizeof(viejo.sala), v);
		else if (!strcmp(k, "clave"))        copiar(viejo.clave, sizeof(viejo.clave), v);
	}
	fclose(f);
	if (c->n_pcs == 0 && viejo.clave[0]) {         // migrar la configuracion de antes
		if (viejo_relay) {
			viejo.internet = 1;
			copiar(viejo.host, sizeof(viejo.host), viejo_relay_host);
			viejo.puerto = viejo_prelay;
		} else {
			viejo.sala[0] = 0;
		}
		copiar(viejo.nombre, sizeof(viejo.nombre), "PC");
		c->pcs[c->n_pcs++] = viejo;
		c->favorito = 0;
		config_guardar(c);
	}
	if (c->favorito >= c->n_pcs) c->favorito = c->n_pcs ? 0 : -1;
	return 0;
}

int config_guardar(const Config *c)
{
	mkdir("sdmc:/3ds", 0777);
	mkdir(RUTA_DIR, 0777);
	FILE *f = fopen(RUTA_CFG, "w");
	if (!f) return -1;
	static const char *idiomas[] = { "auto", "en", "es", "ja" };
	fprintf(f, "# Mirezepam - configuracion\n");
	fprintf(f, "idioma=%s\nconectar_al_abrir=%d\ncuenta=%d\npreguntar=%d\nrebuscar=%d\n",
	        idiomas[c->idioma & 3], c->conectar_al_abrir, c->cuenta, c->preguntar, c->rebuscar);
	fprintf(f, "imagen=%s\ncalidad_max=%d\nfps_max=%d\ncalidad_auto=%d\nzoom=%d\n",
	        c->hd == IMG_ULTRA ? "ultra" : c->hd ? "hd" : "estable", c->calidad_max, c->fps_max, c->calidad_auto, c->zoom);
	static const char *pantallas[] = { "arriba", "abajo", "ambas" };
	fprintf(f, "pantalla=%s\n", pantallas[c->pantalla % 3]);
	fprintf(f, "mando=%d\nab_nintendo=%d\nlr_gatillos=%d\nsensibilidad=%d\n",
	        c->mando, c->ab_nintendo, c->lr_gatillos, c->sensibilidad);
	fprintf(f, "puerto_lan=%d\nreintentos=%d\nespera=%d\nfavorito=%d\n",
	        c->puerto_lan, c->reintentos, c->espera, c->favorito);
	if (c->auto_prueba) fprintf(f, "auto=%d\n", c->auto_prueba);
	for (int i = 0; i < c->n_pcs; i++) {
		const PcGuardado *p = &c->pcs[i];
		fprintf(f, "\n[pc]\nnombre=%s\nequipo=%s\ninternet=%d\nhost=%s\npuerto=%d\nsala=%s\nclave=%s\n",
		        p->nombre, p->equipo, p->internet, p->host, p->puerto, p->sala, p->clave);
	}
	fclose(f);
	return 0;
}

int config_agregar_pc(Config *c, const PcGuardado *p)
{
	// mismo nombre y misma direccion = actualizar el existente
	for (int i = 0; i < c->n_pcs; i++)
		if (p->equipo[0] && !strcmp(c->pcs[i].equipo, p->equipo) && c->pcs[i].internet == p->internet) {
			c->pcs[i] = *p;
			return i;
		}
	if (c->n_pcs >= MAX_PCS) return -1;
	c->pcs[c->n_pcs] = *p;
	if (c->favorito < 0) c->favorito = c->n_pcs;
	return c->n_pcs++;
}

void config_borrar_pc(Config *c, int i)
{
	if (i < 0 || i >= c->n_pcs) return;
	memmove(&c->pcs[i], &c->pcs[i + 1], (c->n_pcs - i - 1) * sizeof(PcGuardado));
	c->n_pcs--;
	memset(&c->pcs[c->n_pcs], 0, sizeof(PcGuardado));
	if (c->favorito == i) c->favorito = c->n_pcs ? 0 : -1;
	else if (c->favorito > i) c->favorito--;
}
