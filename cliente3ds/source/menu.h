#pragma once
#include <stdbool.h>

#include "config.h"

// Menus fuera de la sesion: Inicio, Antes de conectar, Mis PC, Agregar PC y Ajustes.
void menu_iniciar(Config *cfg, bool es_new, bool puede_hd);
// Muestra los menus hasta que el usuario quiera conectarse (devuelve el indice del PC)
// o salir (-1). 'arranque' = primera vez: permite la conexion automatica con cuenta atras.
int  menu_ejecutar(bool arranque);
// Texto de estado en la "caja" de arriba (se usa tambien mientras se conecta)
void menu_estado(const char *t);
