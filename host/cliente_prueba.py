#!/usr/bin/env python3
"""Cliente de prueba en PC: hace de 3DS para comprobar host y relay sin consola.

    python cliente_prueba.py --clave XXXX                       # LAN, 127.0.0.1
    python cliente_prueba.py --clave XXXX --relay mivps.com --sala mipc

Guarda la ultima imagen de cada pantalla en prueba_arriba.jpg / prueba_abajo.jpg
(ya des-rotadas) y muestra los fps recibidos.
"""
import argparse
import io
import os
import socket
import time

from PIL import Image

import protocolo as P

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="127.0.0.1")
ap.add_argument("--puerto", type=int, default=P.PUERTO_DIRECTO)
ap.add_argument("--relay")
ap.add_argument("--sala", default="prueba")
ap.add_argument("--clave", required=True)
ap.add_argument("--segundos", type=float, default=8)
ap.add_argument("--comando", type=int, action="append", default=[], help="enviar M_CMD al empezar")
ap.add_argument("--hd", action="store_true", help="pedir la pantalla de arriba en 800x240")
ap.add_argument("--salida", default="prueba_arriba.png")
ap.add_argument("--ultra", action="store_true", help="pedir imagen Ultra (implica --hd)")
ap.add_argument("--sin-recortes", action="store_true", help="comportarse como una 3DS antigua (bandas completas)")
ap.add_argument("--ds", action="store_true", help="hacerse pasar por Mirezepam Lite (Nintendo DS, 256x192)")
ap.add_argument("--lento", type=int, default=0, help="ms de 'decodificacion' simulada por cuadro")
a = ap.parse_args()
if a.ultra:
    a.hd = True

if a.relay:
    h, _, p = a.relay.partition(":")
    destino = (h, int(p or P.PUERTO_RELAY))
else:
    destino = (a.host, a.puerto)
s = socket.create_connection(destino, timeout=15)
s.sendall(f"MZP1 client {a.sala}\n".encode())
linea = P.leer_linea(s)
print("emparejamiento:", linea)
if linea != "OK PAIRED":
    raise SystemExit(1)
nc = os.urandom(16)
s.sendall(nc)
nh = P.recibir_exacto(s, 16)
k_c2h, k_h2c = P.derivar_claves(P.derivar_base(a.clave), nc, nh)
c = P.Canal(s, k_c2h, k_h2c)
c.enviar(bytes([P.M_HELLO_C, P.VERSION, 2 if a.ds else 0, 0]))
hola = c.recibir()
s.settimeout(None)
print("host:", hola[2:].decode())
c.enviar(bytes([P.M_CMD, P.CMD_ABAJO_PANEL]))
if a.ds:
    c.enviar(P.CONFIG.pack(P.M_CONFIG, 256, 1, 60, 15, 0, P.CFG_AUTO | P.CFG_RECORTES | P.CFG_CURSOR))
elif a.hd:
    flags = P.CFG_AUTO | (0 if a.sin_recortes else P.CFG_RECORTES | P.CFG_CURSOR) | (P.CFG_ULTRA if a.ultra else 0)
    c.enviar(P.CONFIG.pack(P.M_CONFIG, 800, 1, 60, 30, 0, flags))
for cmd in a.comando:
    c.enviar(bytes([P.M_CMD, cmd]))

# lienzos rotados (como el framebuffer de la 3DS) donde se pegan las bandas
lienzo = [Image.new("RGB", (256, 192) if a.ds else (240, 800 if a.hd else 400)), Image.new("RGB", (240, 320))]
ANCHO_L = 256 if a.ds else 240
t0 = time.time()
n = tot = nb = cursores = 0
while time.time() - t0 < a.segundos:
    m = c.recibir()
    if m[0] == P.M_ESTADO:
        print("estado:", m[1:].decode())
        continue
    if m[0] == P.M_CURSOR:
        cursores += 1
        continue
    if m[0] != P.M_FRAME:
        continue
    _, fid, nband, flags = P.FRAME_HDR.unpack_from(m)
    off = P.FRAME_HDR.size
    if flags & P.FR_RECORTES:
        cab = [P.BANDA2.unpack_from(m, off + i * P.BANDA2.size) for i in range(nband)]
        off += nband * P.BANDA2.size
    else:
        cab = [P.BANDA.unpack_from(m, off + i * P.BANDA.size) for i in range(nband)]
        cab = [(s, f, n, 0, 240, l) for s, f, n, l in cab]
        off += nband * P.BANDA.size
    for pant, fila, filas, x0, ancho, largo in cab:
        img = Image.open(io.BytesIO(m[off:off + largo]))
        assert img.size == (ancho, filas) and x0 + ancho <= ANCHO_L, (img.size, x0, ancho)
        lienzo[pant].paste(img, (x0, fila))
        off += largo
        nb += filas * ancho / (P.ALTO_BANDA * 240)
    if a.lento:
        time.sleep(a.lento / 1000)             # simula una 3DS que tarda en decodificar
    n += 1
    tot += len(m)
    c.enviar(P.ACK.pack(P.M_ACK, fid, 5))
dt = time.time() - t0
print(f"cursor: {cursores} posiciones recibidas")
print(f"{n} frames en {dt:.1f}s = {n / dt:.1f} fps, {tot / dt / 1024:.0f} KB/s, {nb / max(n, 1):.1f} bandas/frame")
(lienzo[0] if a.ds else lienzo[0].transpose(Image.Transpose.ROTATE_90)).save(a.salida)
