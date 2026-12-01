"""Genera cliente3ds/source/fuente.h: fuente bitmap proporcional de 16 px para la 3DS.

* Letras latinas: Pixelify Sans (OFL).  * Japones y simbolos: DotGothic16 (OFL).
* Incluye ASCII + todas las letras que aparecen en cliente3ds/source/textos_def.h.

    python herramientas/generar_fuente.py
"""
import os
import re

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ALTO, BASE = 16, 13
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_DIR = os.path.join(RAIZ, "herramientas", "fuentes")
LATINA = os.path.join(F_DIR, "PixelifySans.ttf")
JAPONESA = os.path.join(F_DIR, "DotGothic16.ttf")
TEXTOS = os.path.join(RAIZ, "cliente3ds", "source", "textos_def.h")
SALIDA = os.path.join(RAIZ, "cliente3ds", "source", "fuente.h")
EXTRA = "áéíóúñÁÉÍÓÚÑüÜ¿¡·…‹›★☆▶◀▲▼×●○✓「」（）＋：・→日本語安定下画面"


def cmap(ruta):
    return set(TTFont(ruta)["cmap"].getBestCmap().keys())


def letras():
    s = set(chr(c) for c in range(32, 127)) | set(EXTRA)
    txt = open(TEXTOS, encoding="utf-8").read()
    for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', txt):
        s |= set(lit)
    return sorted(s)


def main():
    cm_lat, cm_ja = cmap(LATINA), cmap(JAPONESA)
    f_lat = ImageFont.truetype(LATINA, 16)
    f_ja = ImageFont.truetype(JAPONESA, 16)
    glifos, faltan = [], []
    for ch in letras():
        cp = ord(ch)
        if ch == " ":
            glifos.append((cp, 5, [0] * ALTO))
            continue
        f = f_lat if cp in cm_lat and cp < 0x2000 else f_ja if cp in cm_ja else f_lat if cp in cm_lat else None
        if f is None:
            faltan.append(ch)
            continue
        ancho = max(1, min(16, round(f.getlength(ch))))
        img = Image.new("1", (24, ALTO), 0)
        d = ImageDraw.Draw(img)
        d.fontmode = "1"
        d.text((0, BASE), ch, font=f, fill=1, anchor="ls")
        caja = img.getbbox()
        if caja and caja[2] > ancho:            # que no se corte el glifo
            ancho = min(16, caja[2])
        filas = []
        for y in range(ALTO):
            b = 0
            for x in range(min(ancho, 16)):
                if img.getpixel((x, y)):
                    b |= 0x8000 >> x
            filas.append(b)
        glifos.append((cp, ancho + (1 if f is f_lat else 0), filas))   # +1: separacion entre letras latinas
    glifos.sort()
    with open(SALIDA, "w", encoding="ascii", newline="\n") as o:
        o.write("// Generado por herramientas/generar_fuente.py (Pixelify Sans + DotGothic16, OFL) - no editar\n")
        o.write("#pragma once\n#include <3ds/types.h>\n")
        o.write(f"#define FUENTE_ALTO {ALTO}\n#define FUENTE_N {len(glifos)}\n")
        o.write("static const u16 fuente_cp[FUENTE_N] = {" + ",".join(str(g[0]) for g in glifos) + "};\n")
        o.write("static const u8 fuente_ancho[FUENTE_N] = {" + ",".join(str(g[1]) for g in glifos) + "};\n")
        o.write("static const u16 fuente_bits[FUENTE_N][FUENTE_ALTO] = {\n")
        for cp, _, filas in glifos:
            o.write("\t{" + ",".join(f"0x{b:04x}" for b in filas) + f"}}, // U+{cp:04X}\n")
        o.write("};\n")
    print(f"{len(glifos)} glifos -> {SALIDA}")
    if faltan:
        print("sin glifo:", "".join(faltan))
    # vista previa
    prev = Image.new("1", (16 * 40, ALTO * ((len(glifos) + 39) // 40)), 0)
    for i, (_, _, filas) in enumerate(glifos):
        for y, b in enumerate(filas):
            for x in range(16):
                if b & (0x8000 >> x):
                    prev.putpixel(((i % 40) * 16 + x, (i // 40) * ALTO + y), 1)
    prev.resize((prev.width * 2, prev.height * 2), Image.NEAREST).save(os.path.join(os.environ.get("TEMP", "."), "fuente_preview.png"))


if __name__ == "__main__":
    main()
