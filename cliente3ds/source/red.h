#pragma once
#include <3ds.h>
#include <stdbool.h>
#include <stddef.h>

#include "config.h"

#define MZP_VERSION 4

// Host -> 3DS
#define M_HELLO_H 0x01
#define M_FRAME   0x02
#define M_ESTADO  0x03
// 3DS -> host
#define M_HELLO_C 0x81
#define M_ACK     0x82
#define M_INPUT   0x83
#define M_TEXTO   0x84
#define M_CMD     0x85
#define M_RATON   0x86
#define M_COMBO   0x87
#define M_CONFIG  0x88

// flags de M_TEXTO
#define TXT_ENTER  1
#define TXT_BUSCAR 2
#define TXT_WEB    4

#define M_ATAJOS          0x05   // PC -> 3DS: nombres de los atajos [n] n x [largo][utf-8]
#define M_ATAJO           0x89   // 3DS -> PC: [indice] del atajo pulsado
#define M_CURSOR          0x04   // PC -> 3DS: [x s16][y s16] del puntero en la pantalla de arriba
#define CMD_VISTA         1
#define CMD_CALIDAD_MAS   2
#define CMD_CALIDAD_MENOS 3
#define CMD_MONITOR       4
#define CMD_MODO          5
#define CMD_PERFIL        6
#define CMD_SELECT        7
#define CMD_REFRESCAR     8
#define CMD_ABAJO_PANEL   9
#define CMD_ABAJO_PC      10
#define CMD_CALIDAD_AUTO  11
#define CMD_ZOOM_MAS      12
#define CMD_ZOOM_MENOS    13
#define CMD_SOLO_ABAJO    14   // PC solo abajo: el PC no captura ni envia la de arriba

typedef struct {
	int    fd;
	u8     k_tx[32], k_rx[32];
	u64    ctr_tx, ctr_rx;
	u8    *rx;  size_t rx_len, rx_cap;
	u8    *msg; size_t msg_cap;
	u8    *tx;  size_t tx_cap;
	char   nombre_host[33];
} Conexion;

typedef void (*FnEstado)(const char *texto);

int  red_iniciar(void);
void red_fin(void);

enum { ERR_OK = 0, ERR_CONFIG = -1, ERR_RED = -2, ERR_CLAVE = -3, ERR_VERSION = -4 };

// Conecta (directo o relay), empareja y hace el handshake cifrado.
// Devuelve ERR_OK; si no, un ERR_* y el motivo (traducido) en 'err'.
int  con_abrir(Conexion *c, const PcGuardado *pc, int espera_s, bool es_new, FnEstado estado, char *err, size_t errlen);
int  con_enviar(Conexion *c, const void *datos, size_t n);
// 1 = mensaje listo en *msg, 0 = nada todavia, -1 = conexion perdida / datos corruptos
int  con_recibir(Conexion *c, u8 **msg, size_t *n);
// Espera hasta 'ms' a que lleguen datos. Devuelve >0 si hay algo que leer.
int  con_esperar(Conexion *c, int ms);
void con_cerrar(Conexion *c);

// Busca PCs con el host abierto en la red local (broadcast UDP). Devuelve cuantos encontro.
typedef struct { char ip[16]; int puerto; char nombre[25]; } PcEncontrado;
int  red_descubrir(int puerto, PcEncontrado *out, int max, int ms);
