#pragma once

#define RUTA_DIR "sdmc:/3ds/mirezepam"
#define RUTA_CFG "sdmc:/3ds/mirezepam/config.txt"
#define MAX_PCS 8

enum { IMG_ESTABLE = 0, IMG_HD, IMG_ULTRA };
enum { PANT_ARRIBA = 0, PANT_ABAJO, PANT_AMBAS };

// Un PC guardado en "Mis PC"
typedef struct {
	char nombre[25];      // el que ve el usuario
	char equipo[25];      // nombre real del PC (lo manda el host): sirve para volver a encontrarlo
	int  internet;        // 0 = casa (LAN), 1 = por internet
	char host[64];        // IP o dominio (en internet: IP publica del PC o servidor relay)
	int  puerto;
	char sala[33];        // con sala = se usa el relay; vacia = conexion directa
	char clave[65];
} PcGuardado;

typedef struct {
	// General
	int idioma;           // IDIOMA_AUTO / EN / ES / JA
	int conectar_al_abrir;
	int cuenta;           // segundos de cuenta atras (1..9)
	int preguntar;        // mostrar "Antes de conectar"
	int rebuscar;         // buscar el PC por nombre si cambia de IP
	// Imagen
	int hd;               // IMG_ESTABLE / IMG_HD / IMG_ULTRA (HD y Ultra = 800 px)
	int pantalla;         // donde se ve el PC: PANT_ARRIBA (panel abajo) / PANT_ABAJO / PANT_AMBAS
	int calidad_max;      // 20..95
	int fps_max;          // 5..30
	int calidad_auto;
	int zoom;             // 0..4 (x1, x1.5, x2, x3, x4)
	// Control
	int mando;            // 0 = raton/teclado, 1 = mando de Xbox
	int ab_nintendo;
	int lr_gatillos;
	int sensibilidad;     // 1..5
	// Red
	int puerto_lan;
	int reintentos;       // 0..9
	int espera;           // segundos 5..30
	// PCs
	int favorito;         // indice del PC con estrella (-1 = ninguno)
	int n_pcs;
	PcGuardado pcs[MAX_PCS];
	int auto_prueba;      // solo pruebas en emulador: 2 = conectar al instante
} Config;

void config_defecto(Config *c);
void config_ajustes_defecto(Config *c);     // restablece ajustes, conserva los PCs
int  config_cargar(Config *c);
int  config_guardar(const Config *c);
int  config_agregar_pc(Config *c, const PcGuardado *p);   // devuelve indice o -1 si esta lleno
void config_borrar_pc(Config *c, int i);
