"""Tunel TCP saliente (protocolo de bore, https://github.com/ekzhang/bore) para usar Mirezepam
desde internet aunque el proveedor use CGNAT o no se puedan abrir puertos.

El PC se conecta HACIA AFUERA al servidor del tunel (por defecto el publico y gratuito bore.pub)
y recibe un puerto publico fijo: la 3DS se conecta a bore.pub:<puerto> desde cualquier red.
Todo lo que pasa por el tunel ya va cifrado de punta a punta con la clave de Mirezepam.

Protocolo: mensajes JSON terminados en un byte 0 sobre TCP al puerto 7835.
  cliente -> {"Hello": puerto}          servidor -> {"Hello": puerto_asignado} | {"Error": "..."}
  servidor -> "Heartbeat" / {"Connection": "<uuid>"}
  por cada conexion: socket nuevo -> {"Accept": "<uuid>"} y desde ahi es el flujo de bytes.
"""
import json
import socket
import threading
import time

PUERTO_CONTROL = 7835


def _enviar(s, obj):
    s.sendall(json.dumps(obj).encode() + b"\0")


def _leer(s, buf):
    while b"\0" not in buf[0]:
        parte = s.recv(4096)
        if not parte:
            raise ConnectionError("el tunel se cerro")
        buf[0] += parte
    msg, _, resto = buf[0].partition(b"\0")
    buf[0] = resto
    return json.loads(msg.decode())


def _bombear(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


class Tunel:
    def __init__(self, puerto_local, servidor="bore.pub", puerto_pedido=0, al_cambio=None):
        self.puerto_local = puerto_local
        self.servidor = servidor
        self.puerto_pedido = puerto_pedido      # 0 = el que toque; si no, se intenta reservar ese
        self.puerto_publico = 0
        self.estado = "apagado"                 # apagado / conectando / activo / error
        self.error = ""
        self.activo = False
        self.al_cambio = al_cambio or (lambda: None)
        self._s = None

    def direccion(self):
        return f"{self.servidor}:{self.puerto_publico}" if self.puerto_publico else ""

    def iniciar(self):
        self.activo = True
        threading.Thread(target=self._bucle, daemon=True).start()

    def detener(self):
        self.activo = False
        try:
            if self._s:
                self._s.close()
        except OSError:
            pass
        self.estado = "apagado"

    def _bucle(self):
        espera = 2
        while self.activo:
            self.estado = "conectando"
            self.al_cambio()
            try:
                s = socket.create_connection((self.servidor, PUERTO_CONTROL), timeout=10)
                self._s = s
                buf = [b""]
                _enviar(s, {"Hello": self.puerto_pedido})
                r = _leer(s, buf)
                if isinstance(r, dict) and "Error" in r and self.puerto_pedido:
                    # el puerto que queriamos esta ocupado: pedir cualquiera
                    s.close()
                    s = socket.create_connection((self.servidor, PUERTO_CONTROL), timeout=10)
                    self._s = s
                    buf = [b""]
                    _enviar(s, {"Hello": 0})
                    r = _leer(s, buf)
                if not (isinstance(r, dict) and "Hello" in r):
                    raise ConnectionError(str(r))
                self.puerto_publico = int(r["Hello"])
                self.estado, self.error = "activo", ""
                espera = 2
                self.al_cambio()
                s.settimeout(None)
                while self.activo:
                    m = _leer(s, buf)
                    if isinstance(m, dict) and "Connection" in m:
                        threading.Thread(target=self._aceptar, args=(m["Connection"],), daemon=True).start()
            except Exception as e:
                if not self.activo:
                    break
                self.estado, self.error = "error", str(e)[:80]
                self.al_cambio()
                time.sleep(espera)
                espera = min(espera * 2, 60)

    def _aceptar(self, uid):
        try:
            remoto = socket.create_connection((self.servidor, PUERTO_CONTROL), timeout=10)
            _enviar(remoto, {"Accept": uid})
            remoto.settimeout(None)
            p = self.puerto_local() if callable(self.puerto_local) else self.puerto_local
            local = socket.create_connection(("127.0.0.1", p), timeout=10)
            local.settimeout(None)
        except OSError:
            return
        threading.Thread(target=_bombear, args=(remoto, local), daemon=True).start()
        _bombear(local, remoto)
