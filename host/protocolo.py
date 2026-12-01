"""Protocolo de red de Mirezepam (compartido por el host y el cliente de prueba).

Flujo de una conexion TCP:
  1. Emparejamiento en texto plano (una linea):
       cliente -> "MZP1 client <sala>\n"     host -> "MZP1 host <sala>\n"   (solo con relay)
       respuesta: "OK WAIT\n" (relay, host esperando), "PING\n" (keepalive), "OK PAIRED\n"
  2. Cada lado envia 16 bytes aleatorios (nonce de sesion).
  3. Claves por direccion = BLAKE2b(clave_base, "c2h"/"h2c" + Nc + Nh).
     clave_base = BLAKE2b("mirezepam-kdf-v1" + clave) iterado KDF_ITER veces.
  4. Desde aqui todo va en registros cifrados ChaCha20-Poly1305 (IETF):
       u32 LE largo_texto | 16 bytes MAC | texto cifrado
     nonce = 4 bytes cero + contador u64 LE (uno por direccion, empieza en 0).
"""
import hashlib
import socket
import struct
import threading

from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

VERSION = 4
PUERTO_DIRECTO = 47900
PUERTO_RELAY = 47901
KDF_ITER = 16384
MAX_REGISTRO = 1024 * 1024

# Host -> 3DS
M_HELLO_H = 0x01
M_FRAME = 0x02
M_ESTADO = 0x03     # texto corto para la barra de estado del panel
M_CURSOR = 0x04     # posicion del puntero en la pantalla de arriba (la 3DS lo dibuja)
M_ATAJOS = 0x05     # nombres de los atajos del usuario: [n] n x [largo][utf-8]
# 3DS -> host
M_HELLO_C = 0x81
M_ACK = 0x82
M_INPUT = 0x83
M_TEXTO = 0x84
M_CMD = 0x85
M_RATON = 0x86      # movimiento relativo + rueda + botones (trackpad del panel)
M_COMBO = 0x87      # n teclas virtuales: se pulsan en orden y se sueltan al reves
M_ATAJO = 0x89      # la 3DS pulso el atajo [indice]
M_CONFIG = 0x88     # ajustes de la 3DS: ancho de arriba (400/800), idioma, calidad, fps, zoom, flags
CFG_AUTO, CFG_MANDO, CFG_NINTENDO, CFG_GATILLOS = 1, 2, 4, 8
CFG_CURSOR = 64              # la 3DS dibuja el cursor ella misma (M_CURSOR)
CFG_RECORTES = 32            # la 3DS entiende recortes (BANDA2 con x0/ancho)
CFG_ULTRA = 16               # imagen Ultra: 800 px, color completo (JPEG 4:4:4), calidad maxima

# M_TEXTO: tipo, flags, texto utf-8
TXT_ENTER = 1       # pulsar Enter al terminar
TXT_BUSCAR = 2      # abrir la busqueda de Windows antes
TXT_WEB = 4         # Ctrl+L (barra de direcciones del navegador) antes

DESCUBRIR = b"MZP1?"   # UDP al puerto LAN: el host responde "MZP1 <puerto> <nombre>"

# Comandos (M_CMD)
CMD_VISTA = 1
CMD_CALIDAD_MAS = 2
CMD_CALIDAD_MENOS = 3
CMD_MONITOR = 4
CMD_MODO = 5
CMD_PERFIL = 6
CMD_SELECT = 7
CMD_REFRESCAR = 8
CMD_ABAJO_PANEL = 9     # pantalla de abajo = panel local de la 3DS (no se envia video)
CMD_ABAJO_PC = 10       # pantalla de abajo = video del PC (tactil absoluto)
CMD_CALIDAD_AUTO = 11   # activar/desactivar calidad automatica
CMD_ZOOM_MAS = 12
CMD_ZOOM_MENOS = 13
CMD_SOLO_ABAJO = 14     # el PC solo en la pantalla de abajo (la de arriba no se captura ni se envia)

# M_FRAME (v2): solo se mandan las bandas que cambiaron.
#   cabecera: tipo, id, n_bandas, 0
#   n x banda: pantalla (0 arriba, 1 abajo), fila_inicio, filas, largo_jpeg   + los JPEG seguidos
#   Las "filas" son de la imagen rotada (240 de ancho), o sea columnas de la pantalla real.
FRAME_HDR = struct.Struct("<BIBB")
BANDA = struct.Struct("<BHHI")
CURSOR = struct.Struct("<Bhh")             # tipo, x, y (x <= -1000: oculto)
BANDA2 = struct.Struct("<BHHHHI")          # pantalla, fila, filas, x0, ancho, largo (con FR_RECORTES)
FR_RECORTES = 1                            # bit del ultimo byte de FRAME_HDR
ALTO_BANDA = 16                          # multiplo del MCU de JPEG 4:2:0
ACK = struct.Struct("<BIH")              # tipo, id, ms_decodificando
INPUT = struct.Struct("<BIhhhhBHH")      # tipo, teclas, cpad x/y, cstick x/y, tactil, tx, ty
CONFIG = struct.Struct("<BHBBBBB")     # tipo, ancho arriba, idioma, calidad max, fps max, zoom, flags
RATON = struct.Struct("<BhhbB")          # tipo, dx, dy, rueda (muescas), botones (1 izq, 2 der, 4 medio)

# Bits de teclas de libctru
K_A, K_B, K_SELECT, K_START = 1 << 0, 1 << 1, 1 << 2, 1 << 3
K_DRIGHT, K_DLEFT, K_DUP, K_DDOWN = 1 << 4, 1 << 5, 1 << 6, 1 << 7
K_R, K_L, K_X, K_Y = 1 << 8, 1 << 9, 1 << 10, 1 << 11
K_ZL, K_ZR = 1 << 14, 1 << 15


def _b2(data, key=b""):
    return hashlib.blake2b(data, digest_size=32, key=key).digest()


def normalizar_clave(clave: str) -> str:
    """La clave se muestra como k7qm-2xpd-9hwa: guiones, espacios y mayusculas no cuentan."""
    return "".join(ch for ch in clave if ch not in " -\t").lower()


def derivar_base(clave: str) -> bytes:
    h = _b2(b"mirezepam-kdf-v1" + normalizar_clave(clave).encode("utf-8"))
    for _ in range(KDF_ITER):
        h = _b2(h)
    return h


def derivar_claves(base: bytes, nc: bytes, nh: bytes):
    """Devuelve (clave cliente->host, clave host->cliente)."""
    return _b2(b"c2h" + nc + nh, base), _b2(b"h2c" + nc + nh, base)


def recibir_exacto(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        parte = sock.recv(n - len(buf))
        if not parte:
            raise ConnectionError("conexion cerrada")
        buf += parte
    return bytes(buf)


def leer_linea(sock: socket.socket, maximo: int = 128) -> str:
    buf = bytearray()
    while True:
        c = sock.recv(1)
        if not c:
            raise ConnectionError("conexion cerrada")
        if c == b"\n":
            return buf.decode("ascii", "replace").strip()
        buf += c
        if len(buf) > maximo:
            raise ConnectionError("linea demasiado larga")


class Canal:
    """Registros cifrados sobre un socket ya emparejado."""

    def __init__(self, sock, k_tx, k_rx):
        self.sock = sock
        self._tx = ChaCha20Poly1305(k_tx)
        self._rx = ChaCha20Poly1305(k_rx)
        self._ctr_tx = 0
        self._ctr_rx = 0
        self._lock = threading.Lock()
        self.bytes_enviados = 0

    @staticmethod
    def _nonce(ctr):
        return b"\0\0\0\0" + struct.pack("<Q", ctr)

    def enviar(self, datos: bytes):
        with self._lock:
            ct = self._tx.encrypt(self._nonce(self._ctr_tx), datos, None)
            self._ctr_tx += 1
            reg = struct.pack("<I", len(datos)) + ct[-16:] + ct[:-16]
            self.sock.sendall(reg)
            self.bytes_enviados += len(reg)

    def recibir(self) -> bytes:
        (n,) = struct.unpack("<I", recibir_exacto(self.sock, 4))
        if n > MAX_REGISTRO:
            raise ConnectionError("registro demasiado grande")
        cuerpo = recibir_exacto(self.sock, 16 + n)
        datos = self._rx.decrypt(self._nonce(self._ctr_rx), cuerpo[16:] + cuerpo[:16], None)
        self._ctr_rx += 1
        return datos
