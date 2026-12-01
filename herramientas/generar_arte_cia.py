"""Genera el icono (48x48), el banner (256x128) y el sonido del banner para la CIA.

    python herramientas/generar_arte_cia.py
"""
import math
import os
import struct
import wave

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "cliente3ds", "cia")
os.makedirs(SALIDA, exist_ok=True)

FONDO_A, FONDO_B = (18, 21, 27), (32, 58, 96)
ACENTO = (127, 209, 255)
AZUL = (47, 125, 225)


def degradado(w, h):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x / w * 0.4 + y / h * 0.6)
            px[x, y] = tuple(int(FONDO_A[i] + (FONDO_B[i] - FONDO_A[i]) * t) for i in range(3))
    return img


def consola(d, x, y, s):
    """Dibuja una 3DS estilizada: pantalla de arriba con un 'escritorio' y abajo el panel."""
    # pantalla de arriba
    d.rounded_rectangle((x, y, x + 40 * s, y + 24 * s), radius=3 * s, fill=(10, 12, 16), outline=ACENTO, width=max(1, s))
    d.rectangle((x + 3 * s, y + 3 * s, x + 37 * s, y + 21 * s), fill=AZUL)
    d.rectangle((x + 3 * s, y + 18 * s, x + 37 * s, y + 21 * s), fill=(20, 30, 50))          # barra de tareas
    d.rectangle((x + 8 * s, y + 6 * s, x + 22 * s, y + 14 * s), fill=(230, 236, 245))        # ventana
    d.polygon([(x + 27 * s, y + 8 * s), (x + 27 * s, y + 15 * s), (x + 29 * s, y + 13 * s),
               (x + 31 * s, y + 16 * s), (x + 32 * s, y + 15 * s), (x + 30 * s, y + 12 * s),
               (x + 33 * s, y + 12 * s)], fill=(255, 255, 255), outline=(0, 0, 0))           # cursor
    # pantalla de abajo (panel)
    bx, by = x + 6 * s, y + 26 * s
    d.rounded_rectangle((bx, by, bx + 28 * s, by + 18 * s), radius=3 * s, fill=(10, 12, 16), outline=ACENTO, width=max(1, s))
    d.rectangle((bx + 3 * s, by + 3 * s, bx + 21 * s, by + 15 * s), fill=(28, 33, 42))       # trackpad
    d.rectangle((bx + 23 * s, by + 3 * s, bx + 25 * s, by + 15 * s), fill=(45, 52, 64))      # rueda


def fuente(tam, negrita=True):
    for f in ("segoeuib.ttf" if negrita else "segoeui.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", f), tam)
        except OSError:
            pass
    return ImageFont.load_default()


# ---- icono 48x48
ico = degradado(48, 48)
consola(ImageDraw.Draw(ico), 4, 2, 1)
ico.save(os.path.join(SALIDA, "icon.png"))

# ---- banner 256x128 (se ve en el menu HOME)
ban = degradado(256, 128)
d = ImageDraw.Draw(ban)
consola(d, 14, 18, 2)
d.text((110, 32), "Mirezepam", font=fuente(24), fill=(255, 255, 255))
d.text((114, 66), "Tu PC en la 3DS", font=fuente(15, False), fill=ACENTO)
d.text((114, 86), "LAN o internet", font=fuente(13, False), fill=(170, 180, 195))
ban.save(os.path.join(SALIDA, "banner.png"))

# ---- sonido del banner: dos notas cortas (el menu HOME lo reproduce al elegir la app)
frec = 32730
muestras = []
for nota, dur in ((880.0, 0.09), (1318.5, 0.16)):
    n = int(frec * dur)
    for i in range(n):
        env = min(1.0, i / 300) * (1 - i / n) ** 2
        muestras.append(int(9000 * env * math.sin(2 * math.pi * nota * i / frec)))
with wave.open(os.path.join(SALIDA, "banner.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(frec)
    w.writeframes(b"".join(struct.pack("<h", m) for m in muestras))
print("arte generado en", SALIDA)
