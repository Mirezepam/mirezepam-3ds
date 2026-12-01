#pragma once
#include <3ds.h>
#include <stdbool.h>

#include "red.h"

// Acciones que el panel no resuelve solo y devuelve a main.c
enum {
	PANEL_NADA = 0,
	PANEL_TECLADO,      // teclado de la 3DS -> escribir en el PC
	PANEL_BUSCAR,       // teclado -> busqueda de Windows + Enter
	PANEL_WEB,          // teclado -> barra de direcciones del navegador + Enter
	PANEL_VER_PC,       // las dos pantallas = video del PC
	PANEL_SOLO_ABAJO,   // el PC solo abajo (la de arriba no se envia)
	PANEL_SENS,         // cambio la sensibilidad (guardar config)
	PANEL_DESCONECTAR,
	PANEL_HD,           // cambiar imagen: estable -> HD -> Ultra
	PANEL_ATAJO = 0x20, // PANEL_ATAJO + i: el atajo i del usuario (los define la app del PC)
	PANEL_CMD = 0x40,   // PANEL_CMD + CMD_xxx: mandar ese comando al host
};

// stick: la zona del trackpad empieza como joystick derecho (modo mando)
void panel_iniciar(int sensibilidad, bool stick);
// Nombres de los atajos del usuario (mensaje M_ATAJOS del PC)
void panel_atajos(const u8 *m, size_t n);
// Joystick derecho del modo Stick (-140..140; 0,0 si no se esta tocando)
void panel_stick(int *x, int *y);
void panel_invalidar(void);
void panel_pagina(int p);                   // 0 raton, 1 teclas, 2 ajustes                 // redibujar todo en el proximo panel_dibujar
void panel_estado(const char *txt, size_t n);
void panel_fps(int fps);
void panel_sistema(int bateria, bool cargando, int wifi);
int  panel_sensibilidad(void);
// Procesa el tactil (llamar en cada vuelta). Devuelve una accion PANEL_*.
int  panel_tactil(Conexion *c, bool toca, int x, int y);
// Envia el movimiento acumulado del trackpad (si hay)
void panel_enviar(Conexion *c);
// Dibuja lo que haga falta. Devuelve true si cambio algo en pantalla.
bool panel_dibujar(void);
// Modo "Ver PC": pastilla flotante "< Panel" encima del video de abajo para volver al panel
void panel_volver_preparar(void);      // la dibuja (fuera de pantalla)
void panel_volver_mostrar(void);       // la pone encima del video (llamar tras cada frame de abajo)
bool panel_volver_en(int x, int y);    // el toque cae en la pastilla
int  panel_volver_borde(void);         // columna (x) donde termina la pastilla
void panel_volver_sobre(u8 *destino);  // pintarla en un bufer 240x320 (antes de copiarlo)
