#!/usr/bin/env python3
"""Mirezepam - relay.

Servidor minimo para usar el PC desde cualquier red sin abrir puertos:
el PC (host) y la 3DS se conectan hacia afuera a este servidor con el mismo
nombre de sala y el relay pasa los bytes de uno a otro. Todo va cifrado de
punta a punta con la clave compartida; el relay no puede ver ni modificar nada.

    python3 mirezepam_relay.py --puerto 47901

Solo necesita Python 3.8+ (sin dependencias). Abre el puerto TCP en el firewall
del VPS.
"""
import argparse
import asyncio
import re
import time

SALA_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
esperando = {}      # sala -> (reader, writer, futuro)
activas = 0


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


async def tubo(r, w):
    try:
        while True:
            datos = await r.read(65536)
            if not datos:
                break
            w.write(datos)
            await w.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


async def manejar(reader, writer):
    global activas
    ip = writer.get_extra_info("peername")[0]
    try:
        linea = await asyncio.wait_for(reader.readline(), 10)
    except (asyncio.TimeoutError, ConnectionError, OSError):
        writer.close()
        return
    partes = linea.decode("ascii", "replace").strip().split(" ")
    if len(partes) != 3 or partes[0] != "MZP1" or partes[1] not in ("host", "client") \
            or not SALA_RE.match(partes[2]):
        writer.write(b"ERR PROTOCOLO\n")
        writer.close()
        return
    rol, sala = partes[1], partes[2]

    if rol == "host":
        viejo = esperando.pop(sala, None)
        if viejo:
            viejo[1].close()
        fut = asyncio.get_running_loop().create_future()
        esperando[sala] = (reader, writer, fut)
        writer.write(b"OK WAIT\n")
        log(f"host  {ip} espera en sala '{sala}'")
        try:
            while True:
                try:
                    await asyncio.wait_for(asyncio.shield(fut), 30)
                    return          # emparejado: el manejador del cliente hace el resto
                except asyncio.TimeoutError:
                    if fut.done():
                        return
                    writer.write(b"PING\n")
                    await writer.drain()
        except (ConnectionError, OSError):
            if esperando.get(sala, (None, None, None))[2] is fut:
                del esperando[sala]
            log(f"host  {ip} se fue de '{sala}'")
            writer.close()
        return

    # cliente (3DS)
    entrada = esperando.pop(sala, None)
    if entrada is None:
        writer.write(b"ERR NOHOST\n")
        await writer.drain()
        writer.close()
        log(f"3ds   {ip} pidio '{sala}' pero no hay host")
        return
    hr, hw, fut = entrada
    fut.set_result(True)
    hw.write(b"OK PAIRED\n")
    writer.write(b"OK PAIRED\n")
    activas += 1
    log(f"sesion '{sala}' iniciada ({ip}); activas: {activas}")
    t0 = time.time()
    await asyncio.gather(tubo(hr, writer), tubo(reader, hw))
    activas -= 1
    log(f"sesion '{sala}' terminada tras {time.time() - t0:.0f}s; activas: {activas}")


async def principal(puerto):
    srv = await asyncio.start_server(manejar, "0.0.0.0", puerto)
    log(f"relay Mirezepam escuchando en TCP {puerto}")
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=47901)
    asyncio.run(principal(ap.parse_args().puerto))
