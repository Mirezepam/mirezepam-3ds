#pragma once
// Textos traducidos: ingles (por defecto), espanol y japones.

enum {
#define X(id, en, es, ja) id,
#include "textos_def.h"
#undef X
	T_N
};

enum { IDIOMA_AUTO = 0, IDIOMA_EN, IDIOMA_ES, IDIOMA_JA };

void textos_idioma(int idioma);        // IDIOMA_AUTO mira el idioma de la consola
int  textos_actual(void);              // IDIOMA_EN / ES / JA en uso
int  textos_consola(void);             // idioma de la consola (EN si no es ES ni JA)
const char *tr(int id);
