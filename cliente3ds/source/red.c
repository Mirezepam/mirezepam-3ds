#include <3ds.h>
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <malloc.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#include "monocypher.h"
#include "red.h"
#include "textos.h"

#define SOC_TAM     0x100000
#define MAX_REG     (1024 * 1024)
#define KDF_ITER    16384

static u32 *soc_buf;
static char kdf_clave[65];
static u8   kdf_base[32];
static bool kdf_listo;

int red_iniciar(void)
{
	soc_buf = (u32 *)memalign(0x1000, SOC_TAM);
	if (!soc_buf) return -1;
	if (R_FAILED(socInit(soc_buf, SOC_TAM))) {
		free(soc_buf);
		soc_buf = NULL;
		return -1;
	}
	return 0;
}

void red_fin(void)
{
	if (soc_buf) {
		socExit();
		free(soc_buf);
		soc_buf = NULL;
	}
}

// ------------------------------------------------------------ cripto ----
static void derivar_base(const char *clave, u8 out[32])
{
	if (kdf_listo && !strcmp(kdf_clave, clave)) {
		memcpy(out, kdf_base, 32);
		return;
	}
	static const char pre[] = "mirezepam-kdf-v1";
	crypto_blake2b_ctx ctx;
	u8 h[32], t[32];
	// guiones, espacios y mayusculas no cuentan (el PC la muestra como k7qm-2xpd-9hwa)
	char limpia[65];
	size_t n = 0;
	for (const char *p = clave; *p && n < sizeof(limpia) - 1; p++) {
		if (*p == ' ' || *p == '-' || *p == '\t') continue;
		limpia[n++] = (*p >= 'A' && *p <= 'Z') ? *p + 32 : *p;
	}
	limpia[n] = 0;
	crypto_blake2b_init(&ctx, 32);
	crypto_blake2b_update(&ctx, (const u8 *)pre, sizeof(pre) - 1);
	crypto_blake2b_update(&ctx, (const u8 *)limpia, n);
	crypto_blake2b_final(&ctx, h);
	for (int i = 0; i < KDF_ITER; i++) {
		crypto_blake2b(t, 32, h, 32);
		memcpy(h, t, 32);
	}
	memcpy(out, h, 32);
	memcpy(kdf_base, h, 32);
	snprintf(kdf_clave, sizeof(kdf_clave), "%s", clave);
	kdf_listo = true;
}

static void derivar(const u8 base[32], const char *dir, const u8 nc[16], const u8 nh[16], u8 out[32])
{
	u8 m[35];
	memcpy(m, dir, 3);
	memcpy(m + 3, nc, 16);
	memcpy(m + 19, nh, 16);
	crypto_blake2b_keyed(out, 32, base, 32, m, sizeof(m));
}

static void nonce_de(u8 n[12], u64 ctr)
{
	memset(n, 0, 4);
	for (int i = 0; i < 8; i++) n[4 + i] = (u8)(ctr >> (8 * i));
}

// ---------------------------------------------------------- sockets ----
static int esperar_fd(int fd, short ev, int ms)
{
	struct pollfd p = { .fd = fd, .events = ev, .revents = 0 };
	return poll(&p, 1, ms);
}

static int enviar_todo(int fd, const u8 *d, size_t n)
{
	u64 limite = osGetTime() + 10000;
	while (n) {
		ssize_t r = send(fd, d, n, 0);
		if (r > 0) { d += r; n -= r; continue; }
		if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK) && osGetTime() < limite) {
			esperar_fd(fd, POLLOUT, 50);
			continue;
		}
		return -1;
	}
	return 0;
}

static int leer_exacto(int fd, u8 *d, size_t n, int ms)
{
	u64 limite = osGetTime() + ms;
	while (n) {
		if (osGetTime() > limite) return -1;
		if (esperar_fd(fd, POLLIN, 200) <= 0) continue;
		ssize_t r = recv(fd, d, n, 0);
		if (r <= 0) return -1;
		d += r; n -= r;
	}
	return 0;
}

static int leer_linea(int fd, char *buf, size_t tam, int ms)
{
	size_t i = 0;
	while (i + 1 < tam) {
		u8 ch;
		if (leer_exacto(fd, &ch, 1, ms) < 0) return -1;
		if (ch == '\n') break;
		if (ch != '\r') buf[i++] = (char)ch;
	}
	buf[i] = 0;
	return 0;
}

static int conectar(const char *host, int puerto, char *err, size_t errlen)
{
	struct sockaddr_in sa;
	memset(&sa, 0, sizeof(sa));
	sa.sin_family = AF_INET;
	sa.sin_port = htons(puerto);
	if (!inet_aton(host, &sa.sin_addr)) {
		struct hostent *he = gethostbyname(host);
		if (!he || !he->h_addr_list[0]) {
			snprintf(err, errlen, tr(T_E_DNS), host);
			return -1;
		}
		memcpy(&sa.sin_addr, he->h_addr_list[0], 4);
	}
	int fd = socket(AF_INET, SOCK_STREAM, 0);
	if (fd < 0) {
		snprintf(err, errlen, "%s", tr(T_E_RED));
		return -1;
	}
	if (connect(fd, (struct sockaddr *)&sa, sizeof(sa)) < 0) {
		snprintf(err, errlen, tr(T_E_CONECTAR), host, puerto);
		close(fd);
		return -1;
	}
	int uno = 1;
	setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &uno, sizeof(uno));
	// buffer de recepcion grande: el sistema sigue recibiendo mientras decodificamos
	int rcv = 256 * 1024;
	setsockopt(fd, SOL_SOCKET, SO_RCVBUF, &rcv, sizeof(rcv));
	return fd;
}

static int fallar(Conexion *c, int codigo)
{
	con_cerrar(c);
	return codigo;
}

int con_abrir(Conexion *c, const PcGuardado *pc, int espera_s, bool es_new, FnEstado estado, char *err, size_t errlen)
{
	memset(c, 0, sizeof(*c));
	c->fd = -1;
	int espera_ms = (espera_s < 3 ? 3 : espera_s) * 1000;
	if (!pc->clave[0]) {
		snprintf(err, errlen, "%s", tr(T_E_FALTA_CLAVE));
		return ERR_CONFIG;
	}
	if (!pc->host[0]) {
		snprintf(err, errlen, "%s", tr(T_E_FALTA_DIR));
		return ERR_CONFIG;
	}
	c->rx_cap = MAX_REG + 64;
	c->rx = malloc(c->rx_cap);
	c->msg_cap = MAX_REG;
	c->msg = malloc(c->msg_cap);
	c->tx_cap = 4096;
	c->tx = malloc(c->tx_cap);
	if (!c->rx || !c->msg || !c->tx) {
		snprintf(err, errlen, "%s", tr(T_E_MEMORIA));
		return fallar(c, ERR_RED);
	}

	estado(tr(T_PREPARANDO));
	u8 base[32];
	derivar_base(pc->clave, base);

	char txt[96];
	snprintf(txt, sizeof(txt), tr(T_CONECTANDO_A), pc->nombre[0] ? pc->nombre : pc->host);
	estado(txt);
	c->fd = conectar(pc->host, pc->puerto, err, errlen);
	if (c->fd < 0) return fallar(c, ERR_RED);

	// con sala (por internet) se habla con el relay; sin sala, el PC responde directo
	bool relay = pc->internet && pc->sala[0];
	char linea[64];
	snprintf(linea, sizeof(linea), "MZP1 client %s\n", relay ? pc->sala : "directo");
	if (enviar_todo(c->fd, (const u8 *)linea, strlen(linea)) < 0 ||
	    leer_linea(c->fd, linea, sizeof(linea), espera_ms) < 0) {
		snprintf(err, errlen, "%s", tr(T_E_NO_RESPONDE));
		return fallar(c, ERR_RED);
	}
	if (strcmp(linea, "OK PAIRED") != 0) {
		if (!strcmp(linea, "ERR NOHOST")) snprintf(err, errlen, tr(T_E_NOHOST), pc->sala);
		else snprintf(err, errlen, "%s", tr(T_E_RESPUESTA));
		return fallar(c, ERR_RED);
	}

	estado(tr(T_VERIFICANDO));
	u8 nc[16], nh[16];
	PS_GenerateRandomBytes(nc, sizeof(nc));
	if (enviar_todo(c->fd, nc, 16) < 0 || leer_exacto(c->fd, nh, 16, espera_ms) < 0) {
		snprintf(err, errlen, "%s", tr(T_E_CORTADO));
		return fallar(c, ERR_RED);
	}
	derivar(base, "c2h", nc, nh, c->k_tx);
	derivar(base, "h2c", nc, nh, c->k_rx);
	crypto_wipe(base, sizeof(base));

	int fl = fcntl(c->fd, F_GETFL, 0);
	fcntl(c->fd, F_SETFL, fl | O_NONBLOCK);

	u8 hola[4] = { M_HELLO_C, MZP_VERSION, es_new ? 1 : 0, 0 };
	con_enviar(c, hola, sizeof(hola));
	u64 limite = osGetTime() + espera_ms;
	for (;;) {
		u8 *m; size_t n;
		int r = con_recibir(c, &m, &n);
		if (r < 0 || osGetTime() > limite) {
			snprintf(err, errlen, "%s", tr(T_E_CLAVE));
			return fallar(c, ERR_CLAVE);
		}
		if (r == 1) {
			if (n < 2 || m[0] != M_HELLO_H) {
				snprintf(err, errlen, "%s", tr(T_E_RESPUESTA));
				return fallar(c, ERR_RED);
			}
			if (m[1] != MZP_VERSION) {
				snprintf(err, errlen, "%s", tr(T_E_VERSION));
				return fallar(c, ERR_VERSION);
			}
			size_t ln = n - 2 < 24 ? n - 2 : 24;
			memcpy(c->nombre_host, m + 2, ln);
			c->nombre_host[ln] = 0;
			return ERR_OK;
		}
		con_esperar(c, 100);
	}
}

int con_enviar(Conexion *c, const void *datos, size_t n)
{
	if (c->fd < 0) return -1;
	if (20 + n > c->tx_cap) {
		u8 *nuevo = realloc(c->tx, 20 + n);
		if (!nuevo) return -1;
		c->tx = nuevo;
		c->tx_cap = 20 + n;
	}
	u8 *t = c->tx;
	t[0] = n; t[1] = n >> 8; t[2] = n >> 16; t[3] = n >> 24;
	u8 nonce[12];
	nonce_de(nonce, c->ctr_tx++);
	crypto_aead_ctx ctx;
	crypto_aead_init_ietf(&ctx, c->k_tx, nonce);
	crypto_aead_write(&ctx, t + 20, t + 4, NULL, 0, datos, n);
	return enviar_todo(c->fd, t, 20 + n);
}

int con_recibir(Conexion *c, u8 **msg, size_t *n)
{
	if (c->fd < 0) return -1;
	while (c->rx_len < c->rx_cap) {
		ssize_t r = recv(c->fd, c->rx + c->rx_len, c->rx_cap - c->rx_len, 0);
		if (r > 0) { c->rx_len += r; continue; }
		if (r == 0) return -1;
		if (errno == EAGAIN || errno == EWOULDBLOCK) break;
		return -1;
	}
	if (c->rx_len < 4) return 0;
	u8 *p = c->rx;
	size_t largo = p[0] | (p[1] << 8) | (p[2] << 16) | ((size_t)p[3] << 24);
	if (largo > MAX_REG) return -1;
	if (c->rx_len < 20 + largo) return 0;
	u8 nonce[12];
	nonce_de(nonce, c->ctr_rx++);
	crypto_aead_ctx ctx;
	crypto_aead_init_ietf(&ctx, c->k_rx, nonce);
	if (crypto_aead_read(&ctx, c->msg, p + 4, NULL, 0, p + 20, largo) != 0) return -1;
	size_t resto = c->rx_len - (20 + largo);
	if (resto) memmove(c->rx, c->rx + 20 + largo, resto);
	c->rx_len = resto;
	*msg = c->msg;
	*n = largo;
	return 1;
}

int con_esperar(Conexion *c, int ms)
{
	if (c->fd < 0) return -1;
	return esperar_fd(c->fd, POLLIN, ms);
}

void con_cerrar(Conexion *c)
{
	if (c->fd >= 0) close(c->fd);
	c->fd = -1;
	free(c->rx);  c->rx = NULL;
	free(c->msg); c->msg = NULL;
	free(c->tx);  c->tx = NULL;
	crypto_wipe(c->k_tx, 32);
	crypto_wipe(c->k_rx, 32);
}

// ------------------------------------------------------ descubrimiento ----
int red_descubrir(int puerto, PcEncontrado *out, int max, int ms)
{
	int fd = socket(AF_INET, SOCK_DGRAM, 0);
	if (fd < 0) return 0;
	int uno = 1;
	setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &uno, sizeof(uno));
	struct sockaddr_in yo = { 0 };
	yo.sin_family = AF_INET;
	yo.sin_port = 0;
	yo.sin_addr.s_addr = INADDR_ANY;
	bind(fd, (struct sockaddr *)&yo, sizeof(yo));

	// a 255.255.255.255 y al broadcast de la subred (/24), por si el router filtra uno
	u32 mi_ip = (u32)gethostid();
	u32 destinos[2] = { 0xFFFFFFFF, mi_ip | htonl(0x000000FF) };
	for (int r = 0; r < 2; r++)
		for (int d = 0; d < 2; d++) {
			struct sockaddr_in a = { 0 };
			a.sin_family = AF_INET;
			a.sin_port = htons(puerto);
			a.sin_addr.s_addr = destinos[d];
			sendto(fd, "MZP1?", 5, 0, (struct sockaddr *)&a, sizeof(a));
		}

	int n = 0;
	u64 limite = osGetTime() + ms;
	while (n < max && osGetTime() < limite) {
		if (esperar_fd(fd, POLLIN, 100) <= 0) continue;
		char buf[64];
		struct sockaddr_in de;
		socklen_t dl = sizeof(de);
		ssize_t r = recvfrom(fd, buf, sizeof(buf) - 1, 0, (struct sockaddr *)&de, &dl);
		if (r < 6 || memcmp(buf, "MZP1 ", 5) != 0) continue;
		buf[r] = 0;
		char ip[16];
		snprintf(ip, sizeof(ip), "%s", inet_ntoa(de.sin_addr));
		bool repetido = false;
		for (int i = 0; i < n; i++) if (!strcmp(out[i].ip, ip)) repetido = true;
		if (repetido) continue;
		PcEncontrado *p = &out[n++];
		snprintf(p->ip, sizeof(p->ip), "%s", ip);
		p->puerto = atoi(buf + 5);
		const char *nom = strchr(buf + 5, ' ');
		snprintf(p->nombre, sizeof(p->nombre), "%s", nom ? nom + 1 : "PC");
	}
	close(fd);
	return n;
}
