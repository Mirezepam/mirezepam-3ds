#include <3ds.h>

#include "textos.h"

static const char *const tabla[3][T_N] = {
	{
#define X(id, en, es, ja) en,
#include "textos_def.h"
#undef X
	},
	{
#define X(id, en, es, ja) es,
#include "textos_def.h"
#undef X
	},
	{
#define X(id, en, es, ja) ja,
#include "textos_def.h"
#undef X
	},
};

static int actual = IDIOMA_EN;
static int consola = -1;

int textos_consola(void)
{
	if (consola < 0) {
		consola = IDIOMA_EN;
		u8 l = CFG_LANGUAGE_EN;
		if (R_SUCCEEDED(cfguInit())) {
			if (R_SUCCEEDED(CFGU_GetSystemLanguage(&l))) {
				if (l == CFG_LANGUAGE_ES) consola = IDIOMA_ES;
				else if (l == CFG_LANGUAGE_JP) consola = IDIOMA_JA;
			}
			cfguExit();
		}
	}
	return consola;
}

void textos_idioma(int idioma)
{
	actual = idioma == IDIOMA_AUTO ? textos_consola() : idioma;
	if (actual < IDIOMA_EN || actual > IDIOMA_JA) actual = IDIOMA_EN;
}

int textos_actual(void) { return actual; }

const char *tr(int id)
{
	if (id < 0 || id >= T_N) return "?";
	return tabla[actual - IDIOMA_EN][id];
}
