"""Genera la imagen de marca de Mirezepam (logo, banner, tarjetas para el README y escritorio
de demostracion) con la misma paleta, fuentes y pastilla pixelada que la app.

    python herramientas/generar_marca.py            -> docs/img/*.png
    python herramientas/generar_marca.py capturas   -> ademas compone docs/img/capturas.png
                                                       con las capturas de docs/img/crudas/
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "docs", "img")
FUENTES = os.path.join(RAIZ, "herramientas", "fuentes")

BLANCO = (255, 255, 255)
AZUL = (0x1E, 0x5A, 0xA8)
AZUL_OSC = (0x12, 0x3D, 0x78)
MARINO = (0x0B, 0x2A, 0x57)
AZUL_CLARO = (0x3D, 0x8B, 0xD9)
CIELO = (0x8E, 0xC1, 0xF2)
CELESTE = (0xCF, 0xE3, 0xF8)
CELESTE2 = (0xEE, 0xF3, 0xF9)
BLISTER = (0xDD, 0xE5, 0xEF)
BLISTER_BD = (0xC5, 0xD2, 0xE1)
TINTA = (0x14, 0x36, 0x5F)
GRIS = (0x5E, 0x7A, 0x9C)
AMBAR = (0xF2, 0xB6, 0x32)
VERDE = (0x2F, 0x9E, 0x62)
ROJO = (0xC8, 0x42, 0x4F)

PASTILLA = [                       # el mismo dibujo que ui_pastilla_pixel() en la 3DS
    "..OOOOOOOOOOOOOO..",
    ".OAAAAAAACCCCCCCO.",
    "OABBBAAAAWWWWWWWWO",
    "OAWAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO",
    ".OAAAAAAAWWWWWWWO.",
    "..OOOOOOOOOOOOOO..",
]
COLOR_PASTILLA = {"O": MARINO, "A": CIELO, "B": BLANCO, "W": BLANCO, "C": CIELO}


def fuente(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), tam)


def pixel(tam):
    return fuente("PixelifySans.ttf", tam)


def pastilla(d, x, y, e):
    for j, fila in enumerate(PASTILLA):
        for i, c in enumerate(fila):
            if c != ".":
                d.rectangle((x + i * e, y + j * e, x + (i + 1) * e - 1, y + (j + 1) * e - 1), fill=COLOR_PASTILLA[c])


def capsula(d, caja, izq, der, borde=MARINO, grosor=4, parte=None):
    """Pastilla de dos colores como los botones de la app."""
    x0, y0, x1, y1 = caja
    r = (y1 - y0) // 2
    d.rounded_rectangle(caja, r, fill=borde)
    xi0, yi0, xi1, yi1 = x0 + grosor, y0 + grosor, x1 - grosor, y1 - grosor
    ri = (yi1 - yi0) // 2
    corte = x0 + (parte if parte is not None else (x1 - x0) // 2)
    d.rounded_rectangle((xi0, yi0, xi1, yi1), ri, fill=der)
    capa = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1), 0)
    ImageDraw.Draw(capa).rounded_rectangle((grosor, grosor, xi1 - x0, yi1 - y0), ri, fill=255)
    capa = capa.crop((0, 0, corte - x0, capa.height))
    d._image.paste(izq, (x0, y0, corte, y1 + 1), capa)
    if izq != der:
        d.rectangle((corte - grosor // 2, y0, corte + grosor // 2 - 1, y1), fill=borde)


def rayas(d, x, y, w, h, paso=24):
    for i in range(0, w, paso):
        d.rectangle((x + i, y, x + min(i + paso, w) - 1, y + h - 1), fill=AZUL if (i // paso) % 2 == 0 else AZUL_CLARO)


def barras_deco(d, x, y, e=3):
    d.rectangle((x, y, x + 30 * e, y + 3 * e - 1), fill=AZUL)
    d.rectangle((x + 34 * e, y, x + 49 * e, y + 3 * e - 1), fill=AZUL_CLARO)
    d.rectangle((x + 53 * e, y, x + 60 * e, y + 3 * e - 1), fill=CIELO)


def texto_c(d, caja, t, f, fill):
    x0, y0, x1, y1 = caja
    b = d.textbbox((0, 0), t, font=f)
    d.text((x0 + (x1 - x0 - (b[2] - b[0])) // 2 - b[0], y0 + (y1 - y0 - (b[3] - b[1])) // 2 - b[1]), t, font=f, fill=fill)


# ------------------------------------------------------------------ piezas ----
def logo():
    img = Image.new("RGBA", (900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pastilla(d, 10, 40, 8)
    d.text((180, 24), "Mirezepam", font=pixel(118), fill=MARINO)
    barras_deco(d, 186, 160, 3)
    d.text((386, 156), "remote desktop · Old 3DS", font=pixel(30), fill=GRIS)
    img.save(os.path.join(SALIDA, "logo.png"))
    icono = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(icono)
    d.rounded_rectangle((0, 0, 179, 179), 40, fill=AZUL)
    pastilla(d, 18, 50, 8)
    icono.save(os.path.join(SALIDA, "icono.png"))


def banner():
    W, H = 1280, 460
    img = Image.new("RGB", (W, H), BLANCO)
    d = ImageDraw.Draw(img)
    rayas(d, 0, 0, W, 22)
    d.rectangle((0, 22, 360, H - 44), fill=AZUL)
    pastilla(d, 63, 92, 13)
    texto_c(d, (0, 240, 360, 320), "0,5 mg", pixel(64), BLANCO)
    texto_c(d, (0, 318, 360, 356), "remote use", pixel(30), CELESTE)
    texto_c(d, (0, 360, 360, 400), "for Old 3DS", pixel(30), CIELO)
    d.text((400, 44), "Mirezepam", font=pixel(130), fill=MARINO)
    barras_deco(d, 406, 196, 4)
    d.text((406, 222), "Remote desktop for the Old 3DS", font=pixel(46), fill=TINTA)
    d.text((406, 282), "A lightweight alternative to Moonlight + Sunshine,", font=pixel(30), fill=GRIS)
    d.text((406, 318), "made for consoles without the New 3DS video decoder.", font=pixel(30), fill=GRIS)
    x = 406
    for t in ("LAN + internet", "touch = mouse", "EN · ES · 日本語"):
        f = fuente("DotGothic16.ttf", 26) if "日" in t else pixel(26)
        w = d.textbbox((0, 0), t, font=f)[2] + 44
        capsula(d, (x, 364, x + w, 404), CELESTE, CELESTE, AZUL_OSC, 3)
        texto_c(d, (x, 364, x + w, 404), t, f, AZUL_OSC)
        x += w + 14
    d.rectangle((0, H - 44, W, H), fill=AZUL_OSC)
    d.text((20, H - 38), "Via Wi-Fi · 1 console per dose", font=pixel(28), fill=CELESTE)
    b = d.textbbox((0, 0), "v0.6", font=pixel(28))
    d.text((W - 20 - b[2], H - 38), "v0.6", font=pixel(28), fill=CELESTE)
    img.save(os.path.join(SALIDA, "banner.png"))


def partir(d, texto, f, ancho):
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if d.textbbox((0, 0), prueba, font=f)[2] <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    return lineas + [actual]


def comparacion():
    """Tarjeta tipo prospecto: por que Mirezepam en la Old 3DS."""
    W, H = 1280, 700
    img = Image.new("RGB", (W, H), CELESTE2)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 70), fill=AZUL)
    d.text((32, 14), "Why Mirezepam on an Old 3DS?", font=pixel(42), fill=BLANCO)
    f = pixel(26)
    cols = [
        ("Moonlight-N3DS + Sunshine", BLISTER_BD, [
            "-Built around the New 3DS hardware video decoder (H.264).",
            "-The Old 3DS doesn't have it: the decoder must be turned off and frame rate drops a lot (users report ~5 fps).",
            "-Without it, the Old 3DS CPU (268 MHz) has to decode H.264 in software.",
            "-Streams full-screen video every frame.",
        ]),
        ("Mirezepam", AZUL, [
            "+Designed for the Old 3DS from day one.",
            "+Only the rectangles that changed travel: a still desktop costs zero traffic.",
            "+JPEG decoded straight into the screen memory; the cursor is drawn by the 3DS.",
            "+Bottom screen = local touch panel: trackpad, keyboard, shortcuts.",
            "+One small Windows app on the PC: it is the server. No extra setup.",
        ]),
    ]
    for k, (titulo, borde, puntos) in enumerate(cols):
        x = 32 + k * 616
        d.rounded_rectangle((x, 100, x + 600, 670), 22, fill=borde)
        d.rounded_rectangle((x + 4, 160, x + 596, 666), 18, fill=BLANCO)
        d.text((x + 28, 112), titulo, font=pixel(36), fill=BLANCO)
        y = 182
        for p_ in puntos:
            signo, texto = p_[0], p_[1:]
            d.text((x + 26, y), signo, font=f, fill=VERDE if signo == "+" else ROJO)
            for linea in partir(d, texto, f, 530):
                d.text((x + 52, y), linea, font=f, fill=TINTA)
                y += 36
            y += 12
        if k == 1:
            pastilla(d, x + 470, 104, 5)
    img.save(os.path.join(SALIDA, "comparacion.png"))


def escritorio_demo():
    """Escritorio inventado para las capturas (asi no sale el escritorio de nadie)."""
    W, H = 2560, 1440
    img = Image.new("RGB", (W, H), (0x17, 0x4C, 0x8F))
    d = ImageDraw.Draw(img)
    for y in range(H):                                   # fondo degradado azul
        t = y / H
        d.line((0, y, W, y), fill=(int(0x2A + 0x10 * t), int(0x6C - 0x30 * t), int(0xC4 - 0x50 * t)))
    for k, (cx, cy, r) in enumerate(((2050, 380, 520), (380, 1180, 420))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(0x8E, 0xC1, 0xF2), width=10)
    # iconos del escritorio
    for i, nombre in enumerate(("Games", "Notes", "Music", "Photos")):
        y = 70 + i * 220
        d.rounded_rectangle((60, y, 220, y + 150), 30, fill=(0xEE, 0xF3, 0xF9))
        pastilla(d, 86, y + 40, 6) if i == 0 else d.rectangle((100, y + 40, 180, y + 110), fill=(AZUL, VERDE, AMBAR, ROJO)[i])
        texto_c(d, (20, y + 156, 260, y + 206), nombre, pixel(44), BLANCO)
    # ventana
    x0, y0, x1, y1 = 520, 160, 2140, 1200
    d.rounded_rectangle((x0 + 18, y0 + 24, x1 + 18, y1 + 24), 34, fill=(0x0B, 0x20, 0x44))
    d.rounded_rectangle((x0, y0, x1, y1), 34, fill=BLANCO)
    d.rounded_rectangle((x0, y0, x1, y0 + 110), 34, fill=MARINO)
    d.rectangle((x0, y0 + 70, x1, y0 + 110), fill=MARINO)
    d.text((x0 + 50, y0 + 18), "notes.txt — playing on the Old 3DS", font=pixel(64), fill=BLANCO)
    for i, c in enumerate((ROJO, AMBAR, VERDE)):
        d.ellipse((x1 - 230 + i * 70, y0 + 30, x1 - 180 + i * 70, y0 + 80), fill=c)
    lineas = ["Hello from my Old 3DS!", "This PC is streaming to a", "console from 2011.", "", "· tap = click", "· trackpad + keyboard", "· HD 800 px"]
    for i, l in enumerate(lineas):
        d.text((x0 + 80, y0 + 170 + i * 120), l, font=pixel(96), fill=TINTA if i < 3 else AZUL)
    # barra de tareas
    d.rectangle((0, H - 110, W, H), fill=(0x0E, 0x1A, 0x2E))
    for i in range(7):
        d.rounded_rectangle((900 + i * 120, H - 92, 980 + i * 120, H - 18), 16, fill=(AZUL, AZUL_CLARO, CIELO, VERDE, AMBAR, ROJO, BLANCO)[i])
    d.text((W - 260, H - 90), "12:34", font=pixel(64), fill=BLANCO)
    img.save(os.path.join(SALIDA, "escritorio_demo.png"))


# --------------------------------------------------------------- capturas ----
def consola(arriba, abajo, e=1.0):
    """Dibuja una 3DS estilizada (sin marcas) con las dos pantallas."""
    W, H = int(520 * e), int(660 * e)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = lambda v: int(v * e)  # noqa: E731
    d.rounded_rectangle((s(0), s(0), s(520), s(318)), s(34), fill=(0x2B, 0x3A, 0x52))
    d.rounded_rectangle((s(10), s(10), s(510), s(308)), s(28), fill=(0x37, 0x4A, 0x68))
    d.rounded_rectangle((s(46), s(26), s(474), s(292)), s(10), fill=(0x10, 0x14, 0x1C))
    img.paste(arriba.resize((s(400), s(240)), Image.LANCZOS), (s(60), s(39)))
    d.rounded_rectangle((s(0), s(330), s(520), s(660)), s(34), fill=(0x2B, 0x3A, 0x52))
    d.rounded_rectangle((s(10), s(340), s(510), s(650)), s(28), fill=(0x37, 0x4A, 0x68))
    d.rounded_rectangle((s(88), s(356), s(432), s(616)), s(10), fill=(0x10, 0x14, 0x1C))
    img.paste(abajo.resize((s(320), s(240)), Image.LANCZOS), (s(100), s(366)))
    for i, (dx, dy) in enumerate(((0, -22), (0, 22), (-22, 0), (22, 0))):   # cruceta y botones
        d.rectangle((s(48 + dx - 9), s(560 + dy - 9), s(48 + dx + 9), s(560 + dy + 9)), fill=(0x22, 0x2E, 0x42))
        d.ellipse((s(472 + dx - 10), s(560 + dy - 10), s(472 + dx + 10), s(560 + dy + 10)), fill=(0x22, 0x2E, 0x42))
    d.ellipse((s(26), s(392), s(70), s(436)), fill=(0x22, 0x2E, 0x42))         # stick
    return img


def capturas(nombres=("inicio", "antes", "sesion", "pc_abajo"), archivo="capturas.png", titulo=None):
    crudas = os.path.join(SALIDA, "crudas")
    pares = []
    for nombre in nombres:
        a = os.path.join(crudas, nombre + "_arriba.png")
        b = os.path.join(crudas, nombre + "_abajo.png")
        if os.path.exists(a) and os.path.exists(b):
            pares.append((Image.open(a).convert("RGB"), Image.open(b).convert("RGB")))
    if not pares:
        print("sin capturas en", crudas)
        return
    e = 0.9
    arriba = 80 if titulo else 30
    W = max(int(len(pares) * 520 * e + (len(pares) + 1) * 30), 900)
    img = Image.new("RGB", (W, int(660 * e) + arriba + 30), CELESTE2)
    d = ImageDraw.Draw(img)
    if titulo:
        d.rectangle((0, 0, W, 56), fill=AZUL)
        texto_c(d, (0, 0, W, 56), titulo, pixel(32), BLANCO)
    x = (W - len(pares) * int(520 * e) - (len(pares) - 1) * 30) // 2
    for a, b in pares:
        c = consola(a, b, e)
        img.paste(c, (x, arriba), c)
        x += c.width + 30
    img.save(os.path.join(SALIDA, archivo))


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    logo()
    banner()
    comparacion()
    escritorio_demo()
    if "capturas" in sys.argv:
        capturas()
        capturas(("steam_panel", "steam_ambas"), "steam.png", "My real PC streamed to the 3DS (Azahar): Steam + Monster Hunter Wilds")
    print("listo:", SALIDA)
