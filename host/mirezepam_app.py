"""Mirezepam - app del PC con ventana. La propia app ES el servidor al que se conecta la 3DS.

    pythonw mirezepam_app.py            (o Mirezepam.exe)
    pythonw mirezepam_app.py --bandeja  (arranca escondida en la bandeja: lo usa "Iniciar con Windows")
"""
import argparse
import ctypes
import os
import queue
import socket
import sys
import threading

if sys.stdout is None or sys.stderr is None:
    # exe con ventana (sin consola): lo que el servidor imprime va a un registro en %APPDATA%\Mirezepam
    _dir = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Mirezepam")
    os.makedirs(_dir, exist_ok=True)
    _ruta = os.path.join(_dir, "mirezepam.log")
    if os.path.exists(_ruta) and os.path.getsize(_ruta) > 1_000_000:
        os.replace(_ruta, _ruta + ".1")
    _log = open(_ruta, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageDraw

import mirezepam_host as H
import protocolo as P
import actualizador
import textos_pc
import tunel
import upnp

VERSION = "0.7"

# ---------------------------------------------------------------- estilo ----
BLANCO, AZUL, AZUL_OSC, MARINO = "#ffffff", "#1e5aa8", "#123d78", "#0b2a57"
AZUL_CLARO, CIELO, CELESTE, CELESTE2 = "#3d8bd9", "#8ec1f2", "#cfe3f8", "#eef3f9"
FONDO, BORDE_TARJ, TINTA, GRIS, GRIS_CLARO = "#f4f8fc", "#dcebfa", "#14365f", "#5e7a9c", "#b4c3d6"
ROJO, ROJO_OSC, VERDE, VERDE_OSC, VERDE_CLARO = "#c8424f", "#7e1e29", "#2f9e62", "#1e5f3d", "#e3f3ea"

PASTILLA = [  # icono de pastilla pixelada 18x10 (O borde, A azul claro, W blanco)
    "..OOOOOOOOOOOOOO..", ".OAAAAAAAAWWWWWWO.", "OAWWWAAAAWWWWWWWWO", "OAWAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO",
    ".OAAAAAAAWWWWWWWO.", "..OOOOOOOOOOOOOO..",
]
COLORES_PASTILLA = {"O": MARINO, "A": CIELO, "W": BLANCO}


def cargar_fuentes():
    """Registra las fuentes pixeladas solo para este proceso (no se instalan en Windows)."""
    for f in ("PixelifySans.ttf", "DotGothic16.ttf"):
        ruta = os.path.join(H.DIR_APP, "fuentes", f)
        if os.path.exists(ruta):
            ctypes.windll.gdi32.AddFontResourceExW(ruta, 0x10, 0)


def imagen_pastilla(escala=4, fondo=(0, 0, 0, 0)):
    img = Image.new("RGBA", (18 * escala + 8, 18 * escala + 8), fondo)
    d = ImageDraw.Draw(img)
    for j, fila in enumerate(PASTILLA):
        for i, ch in enumerate(fila):
            if ch == ".":
                continue
            c = COLORES_PASTILLA[ch]
            d.rectangle((4 + i * escala, 4 + (j + 4) * escala, 4 + (i + 1) * escala - 1, 4 + (j + 5) * escala - 1), fill=c)
    return img


# ------------------------------------------------------------ configuracion ----
DEFECTO = {
    "idioma": "auto", "iniciar_windows": False, "bandeja_cerrar": True, "empezar_bandeja": False,
    "servidor_al_abrir": True, "aviso": True, "calidad": 60, "fps": 30, "auto": True, "realce": True,
    "cursor": True, "monitor": 1, "mando": True, "puerto": P.PUERTO_DIRECTO, "upnp": False, "relay": "",
    "layout": "etiqueta", "internet": "no", "tunel_servidor": "bore.pub",
    "mapa": {}, "atajos": [list(a) for a in H.ATAJOS_DEFECTO],
    "buscar_act": True, "omitir_version": "",
}
MODOS_INTERNET = ["no", "upnp", "tunel", "relay"]


def puerto_tunel(clave):
    """Puerto publico fijo para el tunel, sacado de la clave: la direccion no cambia entre reinicios."""
    import hashlib
    h = hashlib.blake2b(P.normalizar_clave(clave).encode(), digest_size=4).digest()
    return 10000 + int.from_bytes(h, "little") % 50000


def cargar_config():
    cfg = dict(DEFECTO)
    cfg.update(H.cargar_cfg())
    if not cfg.get("clave"):
        cfg["clave"] = H.nueva_clave()
    if not cfg.get("sala"):
        cfg["sala"] = "pc-" + H.nueva_clave()[:6]
    if cfg.get("internet", "no") not in MODOS_INTERNET:
        cfg["internet"] = "no"
    if cfg.get("upnp") and cfg.get("internet") == "no":       # config de la v0.5 temprana
        cfg["internet"] = "upnp"
    if cfg.get("relay") and cfg.get("internet") == "no":
        cfg["internet"] = "relay"
    H.guardar_cfg(cfg)
    return cfg


def args_de(cfg):
    return argparse.Namespace(
        puerto=int(cfg["puerto"]), relay=(cfg["relay"] or None) if cfg["internet"] == "relay" else None,
        sala=cfg["sala"], fps=float(cfg["fps"]),
        calidad=int(cfg["calidad"]), sin_auto=not cfg["auto"], vista="espejo", monitor=int(cfg["monitor"]),
        layout=cfg.get("layout", "etiqueta"), en_vuelo=2, patron=False, sin_realce=not cfg["realce"],
        sin_cursor=not cfg["cursor"], sin_mando=not cfg["mando"],
        mapa=dict(cfg.get("mapa") or {}), atajos=[list(a) for a in cfg.get("atajos") or []])


def poner_inicio_windows(activo):
    import winreg
    clave = r"Software\Microsoft\Windows\CurrentVersion\Run"
    if getattr(sys, "frozen", False):
        orden = f'"{sys.executable}" --bandeja'
    else:
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        orden = f'"{pyw}" "{os.path.abspath(__file__)}" --bandeja'
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave, 0, winreg.KEY_SET_VALUE) as k:
        if activo:
            winreg.SetValueEx(k, "Mirezepam", 0, winreg.REG_SZ, orden)
        else:
            try:
                winreg.DeleteValue(k, "Mirezepam")
            except FileNotFoundError:
                pass


# ----------------------------------------------------- dibujo en el lienzo ----
class Lienzo(tk.Canvas):
    """Canvas con piezas del estilo: pastillas de dos colores, tarjetas, interruptores."""

    def __init__(self, padre, app, **kw):
        super().__init__(padre, highlightthickness=0, **kw)
        self.app = app
        self._n = 0

    def _id(self):
        self._n += 1
        return f"z{self._n}"

    def _pastilla_llena(self, x, y, w, h, c, tags):
        self.create_oval(x, y, x + h, y + h, fill=c, outline=c, tags=tags)
        self.create_oval(x + w - h, y, x + w, y + h, fill=c, outline=c, tags=tags)
        self.create_rectangle(x + h / 2, y, x + w - h / 2, y + h, fill=c, outline=c, tags=tags)

    def capsula(self, x, y, w, h, ci, cd=None, borde=MARINO, g=3, parte=None, tags=()):
        cd = cd or ci
        parte = w / 2 if parte is None else parte
        self._pastilla_llena(x, y, w, h, borde, tags)
        xi, yi, wi, hi = x + g, y + g, w - 2 * g, h - 2 * g
        self._pastilla_llena(xi, yi, wi, hi, cd, tags)
        if ci != cd:
            self.create_arc(xi, yi, xi + hi, yi + hi, start=90, extent=180, style="pieslice", fill=ci, outline=ci, tags=tags)
            self.create_rectangle(xi + hi / 2, yi, x + parte, yi + hi, fill=ci, outline=ci, tags=tags)
            self.create_rectangle(x + parte - g / 2, y, x + parte + g / 2, y + h, fill=borde, outline=borde, tags=tags)

    def redondeado(self, x, y, w, h, r, c, tags=()):
        for (cx, cy) in ((x, y), (x + w - 2 * r, y), (x, y + h - 2 * r), (x + w - 2 * r, y + h - 2 * r)):
            self.create_oval(cx, cy, cx + 2 * r, cy + 2 * r, fill=c, outline=c, tags=tags)
        self.create_rectangle(x + r, y, x + w - r, y + h, fill=c, outline=c, tags=tags)
        self.create_rectangle(x, y + r, x + w, y + h - r, fill=c, outline=c, tags=tags)

    def tarjeta(self, x, y, w, h, titulo):
        self.redondeado(x, y, w, h, 16, BORDE_TARJ)
        self.redondeado(x + 2, y + 2, w - 4, h - 4, 14, BLANCO)
        self.create_text(x + 20, y + 18, text=titulo, anchor="w", fill=AZUL, font=self.app.f_etiqueta)

    def clic(self, tag, fn):
        self.tag_bind(tag, "<Button-1>", lambda e: fn())
        self.tag_bind(tag, "<Enter>", lambda e: self.config(cursor="hand2"))
        self.tag_bind(tag, "<Leave>", lambda e: self.config(cursor=""))

    def boton(self, x, y, w, h, texto, fn, fondo=AZUL, tinta=BLANCO, borde=MARINO, activo=True):
        tag = self._id()
        if not activo:
            fondo, tinta, borde = CELESTE2, GRIS_CLARO, GRIS_CLARO
        self.capsula(x, y, w, h, fondo, borde=borde, tags=(tag,))
        self.create_text(x + w / 2, y + h / 2, text=texto, fill=tinta, font=self.app.f_boton, tags=(tag,))
        if activo:
            self.clic(tag, fn)

    def interruptor(self, x, y, on, fn):
        tag = self._id()
        self.capsula(x, y, 62, 30, BLANCO if on else GRIS_CLARO, AZUL if on else BLANCO, MARINO, 3, 31, tags=(tag,))
        self.clic(tag, fn)

    def fila_interruptor(self, x, y, w, texto, on, fn):
        self.create_text(x, y + 15, text=texto, anchor="w", width=w - 74, fill=TINTA, font=self.app.f_texto)
        self.interruptor(x + w - 62, y, on, fn)

    def segmentos(self, x, y, w, h, opciones, sel, fn):
        n = len(opciones)
        self._pastilla_llena(x, y, w, h, MARINO, ())
        for i, op in enumerate(opciones):
            tag = self._id()
            a, b = x + 3 + (w - 6) * i / n, x + 3 + (w - 6) * (i + 1) / n
            color = AZUL if i == sel else BLANCO
            if i == 0:
                self.create_arc(x + 3, y + 3, x + h - 3, y + h - 3, start=90, extent=180, style="pieslice",
                                fill=color, outline=color, tags=(tag,))
                a2 = x + h / 2
            else:
                a2 = a
            if i == n - 1:
                self.create_arc(x + w - h + 3, y + 3, x + w - 3, y + h - 3, start=270, extent=180, style="pieslice",
                                fill=color, outline=color, tags=(tag,))
                b2 = x + w - h / 2
            else:
                b2 = b
            self.create_rectangle(a2, y + 3, b2, y + h - 3, fill=color, outline=color, tags=(tag,))
            if i > 0:
                self.create_rectangle(a - 1, y, a + 2, y + h, fill=MARINO, outline=MARINO)
            fuente = self.app.f_jp_boton if op == "日本語" else self.app.f_boton
            self.create_text((a + b) / 2, y + h / 2, text=op, fill=BLANCO if i == sel else AZUL_OSC, font=fuente, tags=(tag,))
            self.clic(tag, lambda i=i: fn(i))

    def pasos(self, x, y, w, h, valor, fn):
        lado = h + 6
        tag_m, tag_p = self._id(), self._id()
        self.capsula(x, y, w, h, AZUL_CLARO, BLANCO, AZUL_OSC, 3, lado)
        self.create_arc(x + w - h + 3, y + 3, x + w - 3, y + h - 3, start=270, extent=180, style="pieslice",
                        fill=AZUL_CLARO, outline=AZUL_CLARO, tags=(tag_p,))
        self.create_rectangle(x + w - lado, y + 3, x + w - h / 2, y + h - 3, fill=AZUL_CLARO, outline=AZUL_CLARO, tags=(tag_p,))
        self.create_rectangle(x + w - lado - 1, y, x + w - lado + 2, y + h, fill=AZUL_OSC, outline=AZUL_OSC)
        self.create_rectangle(x, y, x + lado, y + h, fill="", outline="", tags=(tag_m,))
        self.create_text(x + lado / 2, y + h / 2, text="−", fill=BLANCO, font=self.app.f_boton, tags=(tag_m,))
        self.create_text(x + w - lado / 2, y + h / 2, text="+", fill=BLANCO, font=self.app.f_boton, tags=(tag_p,))
        self.create_text(x + w / 2, y + h / 2, text=str(valor), fill=AZUL_OSC, font=self.app.f_boton)
        self.clic(tag_m, lambda: fn(-1))
        self.clic(tag_p, lambda: fn(1))

    def pastilla_pixel(self, x, y, e):
        for j, fila in enumerate(PASTILLA):
            for i, ch in enumerate(fila):
                if ch != ".":
                    c = COLORES_PASTILLA[ch]
                    self.create_rectangle(x + i * e, y + j * e, x + (i + 1) * e - 1, y + (j + 1) * e - 1, fill=c, outline=c)

    def texto_partido(self, x, y, w, texto, color=GRIS, fuente=None):
        self.create_text(x, y, text=texto, anchor="nw", width=w, fill=color, font=fuente or self.app.f_chico)


# ------------------------------------------------------------------- app ----
class App:
    W, H = 980, 640

    def __init__(self, en_bandeja):
        self.cfg = cargar_config()
        self.t = textos_pc.Textos(self.cfg["idioma"])
        self.eventos = queue.Queue()
        self.srv = None
        self.upnp_estado, self.upnp_ip, self.router = "off", "", None
        self.tunel = None
        self.copiado_hasta = 0
        self.bandeja = None

        cargar_fuentes()
        self.root = tk.Tk()
        self.root.title("Mirezepam")
        self.root.geometry(f"{self.W}x{self.H}")
        self.root.resizable(False, False)
        self.root.configure(bg=FONDO)
        self._icono()
        self.fuentes()
        self.cv = Lienzo(self.root, self, width=self.W, height=self.H, bg=FONDO)
        self.cv.pack(fill="both", expand=True)
        self.entrada_relay = tk.Entry(self.root, relief="flat", font=self.f_texto, fg=TINTA, bg=CELESTE2,
                                      insertbackground=TINTA)
        self.entrada_relay.insert(0, self._valor_entrada())
        self.entrada_relay.bind("<FocusOut>", lambda e: self._guardar_relay())
        self.entrada_relay.bind("<Return>", lambda e: self._guardar_relay())
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar_ventana)

        if self.cfg["servidor_al_abrir"]:
            self.encender()
        self._crear_bandeja()
        self.dibujar()
        if en_bandeja or self.cfg["empezar_bandeja"]:
            self.root.withdraw()
        self.root.after(600, self._sondeo)
        if self.cfg.get("buscar_act", True):
            self.root.after(4000, self.buscar_actualizacion)

    # ---- fuentes segun idioma
    def fuentes(self):
        ja = self.t.codigo == "ja"
        pixel = "DotGothic16" if ja else "Pixelify Sans"
        cuerpo = "Yu Gothic UI" if ja else "Segoe UI"
        # tamanos en pixeles (negativos): el dibujo no se escala con el DPI de Windows, el texto tampoco
        self.f_titulo = (pixel, -42 if not ja else -36)
        self.f_dosis = (pixel, -30)
        self.f_clave = ("Pixelify Sans", -34)
        self.f_grande = (pixel, -22)
        self.f_boton = (pixel, -16)
        self.f_jp_boton = ("DotGothic16", -16)
        self.f_etiqueta = (cuerpo, -12, "bold")
        self.f_texto = (cuerpo, -15)
        self.f_chico = (cuerpo, -12)
        self.f_mini = (cuerpo, -11)

    def _icono(self):
        ruta = os.path.join(H.DIR_CFG, "mirezepam.ico")
        try:
            os.makedirs(H.DIR_CFG, exist_ok=True)
            imagen_pastilla(4).save(ruta, sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
            self.root.iconbitmap(ruta)
        except Exception:
            pass

    # ---- servidor
    def encender(self):
        if self.srv:
            return
        self.srv = H.Servidor(args_de(self.cfg), self.cfg["clave"], al_evento=lambda a, b: self.eventos.put((a, b)))
        modo = self.cfg["internet"]
        self.srv.iniciar(lan=True, relay=(self.cfg["relay"] or None) if modo == "relay" else None, sala=self.cfg["sala"])
        if modo == "upnp":
            threading.Thread(target=self._abrir_router, daemon=True).start()
        elif modo == "tunel":
            srv = self.srv
            self.tunel = tunel.Tunel(lambda: srv.args.puerto, self.cfg["tunel_servidor"] or "bore.pub",
                                     puerto_tunel(self.cfg["clave"]), lambda: self.eventos.put(("dibujar", "")))
            self.tunel.iniciar()

    def apagar(self):
        if not self.srv:
            return
        self.srv.detener()
        self.srv.iny.soltar_todo()
        self.srv = None
        if self.tunel:
            self.tunel.detener()
            self.tunel = None
        if self.upnp_estado == "abierto" and self.router:
            threading.Thread(target=self._cerrar_router, daemon=True).start()

    def reiniciar(self):
        estaba = self.srv is not None
        self.apagar()
        if estaba:
            self.root.after(1200, lambda: (self.encender(), self.dibujar()))

    def alternar_servidor(self):
        self.apagar() if self.srv else self.encender()
        self.dibujar()
        if self.bandeja:
            self.bandeja.update_menu()

    def _abrir_router(self):
        self.upnp_estado = "probando"
        self.eventos.put(("dibujar", ""))
        try:
            r = upnp.Router()
            if not r.encontrar():
                self.upnp_estado = "no"
            else:
                ip = r.ip_externa()
                if not ip or upnp.es_privada(ip):
                    self.upnp_estado = "cgnat"      # la IP "publica" es compartida: abrir el puerto no sirve
                else:
                    r.abrir(int(self.cfg["puerto"]))
                    self.router, self.upnp_ip, self.upnp_estado = r, ip, "abierto"
        except Exception:
            self.upnp_estado = "no"
        self.eventos.put(("dibujar", ""))

    def _cerrar_router(self):
        try:
            self.router.cerrar(int(self.cfg["puerto"]))
        except Exception:
            pass
        self.upnp_estado = "off"

    # ---- acciones
    def guardar(self):
        H.guardar_cfg(self.cfg)

    def _valor_entrada(self):
        return self.cfg["tunel_servidor"] if self.cfg["internet"] == "tunel" else self.cfg["relay"]

    def _guardar_relay(self):
        nuevo = self.entrada_relay.get().strip()
        clave = "tunel_servidor" if self.cfg["internet"] == "tunel" else "relay"
        if nuevo != self.cfg[clave]:
            self.cfg[clave] = nuevo
            self.guardar()
            self.reiniciar()

    def modo_internet(self, i):
        self._guardar_relay()
        nuevo = MODOS_INTERNET[i]
        if nuevo == self.cfg["internet"]:
            return
        if self.upnp_estado == "abierto" and self.router:
            threading.Thread(target=self._cerrar_router, daemon=True).start()
        self.cfg["internet"] = nuevo
        self.cfg["upnp"] = nuevo == "upnp"
        self.guardar()
        self.entrada_relay.delete(0, "end")
        self.entrada_relay.insert(0, self._valor_entrada())
        self.reiniciar()
        self.dibujar()

    def copiar_clave(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(H.clave_bonita(self.cfg["clave"]))
        self.copiado_hasta = self.root.tk.call("clock", "milliseconds") + 1500
        self.dibujar()

    def clave_nueva(self):
        if messagebox.askyesno("Mirezepam", self.t("clave_nueva_q")):
            self.cfg["clave"] = H.nueva_clave()
            self.guardar()
            self.reiniciar()
            self.dibujar()

    def alternar(self, clave):
        self.cfg[clave] = not self.cfg[clave]
        if clave == "iniciar_windows":
            try:
                poner_inicio_windows(self.cfg[clave])
            except OSError:
                self.cfg[clave] = not self.cfg[clave]
        if clave == "auto" and self.srv:
            self.srv.estado["auto"] = self.cfg["auto"]
            self.srv.args.sin_auto = not self.cfg["auto"]
        self.guardar()
        self.dibujar()

    def activar_internet(self):
        self.cfg["upnp"] = True
        self.guardar()
        if self.srv:
            threading.Thread(target=self._abrir_router, daemon=True).start()
        self.dibujar()

    def aplicar_config(self, nueva):
        if nueva["upnp"] != self.cfg["upnp"]:
            nueva["internet"] = "upnp" if nueva["upnp"] else "no"
        reiniciar = any(nueva[k] != self.cfg[k] for k in ("puerto", "relay", "clave", "mando", "internet", "tunel_servidor"))
        idioma = nueva["idioma"] != self.cfg["idioma"]
        if nueva["iniciar_windows"] != self.cfg["iniciar_windows"]:
            try:
                poner_inicio_windows(nueva["iniciar_windows"])
            except OSError:
                nueva["iniciar_windows"] = self.cfg["iniciar_windows"]
        if not nueva["upnp"] and self.upnp_estado == "abierto" and self.router:
            threading.Thread(target=self._cerrar_router, daemon=True).start()
        self.cfg = nueva
        self.guardar()
        if idioma:
            self.t.fijar(self.cfg["idioma"])
            self.fuentes()
            self.entrada_relay.config(font=self.f_texto)
            self._crear_bandeja(rehacer=True)
        self.entrada_relay.delete(0, "end")
        self.entrada_relay.insert(0, self._valor_entrada())
        if self.srv and not reiniciar:               # cambios que no necesitan reiniciar el servidor
            a = self.srv.args
            a.calidad, a.fps = int(self.cfg["calidad"]), float(self.cfg["fps"])
            a.sin_realce, a.sin_cursor = not self.cfg["realce"], not self.cfg["cursor"]
            a.mapa, a.atajos = dict(self.cfg["mapa"]), [list(x) for x in self.cfg["atajos"]]
            self.srv.iny.mapa = dict(self.cfg["mapa"])
            if self.srv.sesion is not None:
                self.srv.sesion.enviar_atajos()          # la 3DS conectada ve los atajos nuevos ya
            self.srv.estado["monitor"] = int(self.cfg["monitor"])
            self.srv.estado["auto"] = self.cfg["auto"]
        if reiniciar:
            self.reiniciar()
        self.dibujar()

    # ---- bandeja del sistema
    def _crear_bandeja(self, rehacer=False):
        try:
            import pystray
        except ImportError:
            return
        if rehacer and self.bandeja:
            self.bandeja.stop()
        t = self.t
        menu = pystray.Menu(
            pystray.MenuItem(t("abrir"), lambda i, it: self.root.after(0, self.mostrar), default=True),
            pystray.MenuItem(t("servidor"), lambda i, it: self.root.after(0, self.alternar_servidor),
                             checked=lambda it: self.srv is not None),
            pystray.MenuItem(t("salir"), lambda i, it: self.root.after(0, self.salir)))
        self.bandeja = pystray.Icon("Mirezepam", imagen_pastilla(3), "Mirezepam", menu)
        self.bandeja.run_detached()

    def avisar(self, texto):
        if self.cfg["aviso"] and self.bandeja:
            try:
                self.bandeja.notify(texto, "Mirezepam")
            except Exception:
                pass

    def mostrar(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def cerrar_ventana(self):
        if self.cfg["bandeja_cerrar"] and self.bandeja:
            self.root.withdraw()
        else:
            self.salir()

    # ---- actualizaciones
    def buscar_actualizacion(self, manual=False):
        def trabajo():
            try:
                info = actualizador.buscar(VERSION)
            except Exception:
                info = "error"
            try:
                self.root.after(0, lambda: self._resultado_act(info, manual))
            except (RuntimeError, tk.TclError):
                pass                                   # la app ya se cerro
        threading.Thread(target=trabajo, daemon=True).start()

    def _resultado_act(self, info, manual):
        if info == "error":
            if manual:
                messagebox.showinfo("Mirezepam", self.t("act_sin_red"))
        elif info is None:
            if manual:
                messagebox.showinfo("Mirezepam", self.t("act_al_dia", v=VERSION))
        elif manual or self.cfg.get("omitir_version") != info["version"]:
            DialogoActualizar(self, info)

    def salir(self):
        self.apagar()
        if self.bandeja:
            self.bandeja.stop()
        self.root.destroy()

    # ---- bucle
    def _sondeo(self):
        cambio = False
        while not self.eventos.empty():
            tipo, info = self.eventos.get()
            cambio = True
            if tipo == "conectada":
                self.avisar(self.t("notif_conectada", m=info))
            elif tipo == "clave_mala":
                self.avisar(self.t("notif_clave", o=info))
            elif tipo == "puerto_cambiado":
                self.avisar(self.t("puerto_cambiado", p=info))
            elif tipo == "puerto_ocupado":
                messagebox.showwarning("Mirezepam", self.t("puerto_ocupado", p=info))
        if self.root.state() != "withdrawn" and (cambio or (self.srv and self.srv.ui.get("conectado"))):
            self.dibujar()
        elif self.copiado_hasta and self.root.tk.call("clock", "milliseconds") > self.copiado_hasta:
            self.copiado_hasta = 0
            self.dibujar()
        self.root.after(700, self._sondeo)

    # ------------------------------------------------------------ dibujo ----
    def dibujar(self):
        cv, t = self.cv, self.t
        cv.delete("all")
        cv._n = 0
        # ---- caja (lateral azul)
        cv.create_rectangle(0, 0, 290, self.H, fill=AZUL, outline=AZUL)
        for i in range(0, 280, 40):
            cv.create_rectangle(i + 20, 0, i + 40, 14, fill=AZUL_CLARO, outline=AZUL_CLARO)
        cv.pastilla_pixel(32, 48, 7)
        cv.create_text(30, 152, text="Mirezepam", anchor="w", fill=BLANCO, font=self.f_titulo)
        cv.create_text(30, 205, text="0,5 mg", anchor="w", fill=BLANCO, font=self.f_dosis)
        cv.texto_partido(30, 236, 230, t("subtitulo"), CELESTE, self.f_texto)
        cv.create_text(30, 430, text=t("servidor"), anchor="w", fill=CELESTE, font=self.f_etiqueta)
        on = self.srv is not None
        tag = cv._id()
        cv.capsula(30, 448, 230, 58, VERDE if on else BLANCO, BLANCO if on else ROJO, MARINO, 3, 115, tags=(tag,))
        cv.create_text(87, 477, text="ON", fill=BLANCO if on else GRIS_CLARO, font=self.f_grande, tags=(tag,))
        cv.create_text(202, 477, text="off" if on else "OFF", fill=GRIS_CLARO if on else BLANCO, font=self.f_grande, tags=(tag,))
        cv.clic(tag, self.alternar_servidor)
        cv.create_text(30, 524, text=t("encendido", p=self.cfg["puerto"]) if on else t("apagado"),
                       anchor="w", fill=CELESTE, font=self.f_chico)
        cv.create_rectangle(0, self.H - 40, 290, self.H, fill=AZUL_OSC, outline=AZUL_OSC)
        cv.create_text(20, self.H - 20, text=t("lote"), anchor="w", fill=CELESTE, font=self.f_chico)
        cv.create_text(270, self.H - 20, text=t("caducidad"), anchor="e", fill=CELESTE, font=self.f_chico)

        x1, x2, w = 310, 650, 310
        # ---- clave
        cv.tarjeta(x1, 20, w, 236, t("clave_tit"))
        cv.create_text(x1 + 20, 72, text=H.clave_bonita(self.cfg["clave"]), anchor="w", fill=AZUL_OSC, font=self.f_clave)
        cv.texto_partido(x1 + 20, 104, w - 40, t("clave_nota"))
        copiado = self.copiado_hasta and self.root.tk.call("clock", "milliseconds") < self.copiado_hasta
        cv.boton(x1 + 20, 186, 116, 44, t("copiado") if copiado else t("copiar"), self.copiar_clave,
                 VERDE if copiado else AZUL)
        cv.boton(x1 + 146, 186, 144, 44, t("clave_nueva"), self.clave_nueva, BLANCO, ROJO, ROJO_OSC)

        # ---- en uso
        ui = self.srv.ui if self.srv else {}
        cv.tarjeta(x2, 20, w, 236, t("en_uso"))
        conectado = bool(ui.get("conectado"))
        if conectado:
            cv.capsula(x2 + 20, 48, 40, 22, VERDE, BLANCO, VERDE_OSC, 2)
            cv.create_text(x2 + 70, 59, text=t("conectada", m=ui.get("modelo", "3DS")), anchor="w", fill=TINTA, font=self.f_grande)
        else:
            cv.capsula(x2 + 20, 48, 40, 22, GRIS_CLARO if on else ROJO, BLANCO, GRIS if on else ROJO_OSC, 2)
            cv.create_text(x2 + 70, 59, text=t("esperando") if on else t("apagado_largo"), anchor="w", fill=GRIS, font=self.f_texto)
        stats = [(ui.get("fps", "-"), "fps"), (ui.get("lat", "-"), "ms"), (ui.get("calidad", "-"), "calidad"),
                 (ui.get("imagen") if ui.get("imagen") in ("HD", "ULTRA") else ("400" if conectado else "-"), "imagen")]
        for i, (v, k) in enumerate(stats):
            sx = x2 + 20 + i * 69
            cv.capsula(sx, 86, 62, 56, BLANCO, BLANCO, GRIS_CLARO if not conectado else CELESTE, 2)
            cv.create_text(sx + 31, 106, text=str(v), fill=AZUL_OSC, font=self.f_grande)
            cv.create_text(sx + 31, 128, text=t(k), fill=GRIS, font=self.f_mini)
        if conectado:
            modo = t("modo_mando") if ui.get("modo") == "mando" else t("modo_raton")
            cv.create_text(x2 + 20, 162, text=t("desde", o=ui.get("origen", ""), modo=modo), anchor="w", fill=GRIS, font=self.f_chico)
        cv.boton(x2 + 20, 186, w - 40, 44, t("desconectar"), lambda: self.srv and self.srv.desconectar(),
                 ROJO, BLANCO, ROJO_OSC, activo=conectado)

        # ---- donde te encuentra
        cv.tarjeta(x1, 272, w, 318, t("donde_tit"))
        ips = H.ips_locales()
        puerto_real = self.srv.args.puerto if self.srv else self.cfg["puerto"]
        cv.create_text(x1 + 20, 310, text=t("en_casa"), anchor="w", fill=TINTA, font=self.f_texto)
        self._chip(x1 + w - 20, 310, t("automatico"), True)
        cv.create_text(x1 + 20, 334, text=f"{ips[0] if ips else '?'} : {puerto_real}", anchor="w",
                       fill=AZUL_OSC, font=self.f_boton)
        cv.create_text(x1 + 20, 366, text=t("desde_internet"), anchor="w", fill=TINTA, font=self.f_texto)
        modo = self.cfg["internet"]
        cv.segmentos(x1 + 20, 382, w - 40, 34, [t("int_off"), t("int_router"), t("int_tunel"), t("int_relay")],
                     MODOS_INTERNET.index(modo), self.modo_internet)
        # estado del modo elegido y lo que hay que escribir en la 3DS
        texto, bien, direccion = t("upnp_off"), False, ""
        if modo == "upnp":
            texto, bien = {"abierto": (t("upnp_abierto", ip=self.upnp_ip), True), "probando": (t("upnp_probando"), None),
                           "cgnat": (t("upnp_cgnat"), False)}.get(self.upnp_estado, (t("upnp_no"), False))
            if self.upnp_estado == "abierto":
                direccion = f"{self.upnp_ip} : {puerto_real}"
        elif modo == "tunel":
            tn = self.tunel
            if tn and tn.estado == "activo":
                texto, bien, direccion = t("tunel_activo"), True, tn.direccion().replace(":", " : ")
            elif tn and tn.estado == "error":
                texto, bien = t("tunel_error"), False
            else:
                texto, bien = t("tunel_conectando"), None
        elif modo == "relay":
            if self.cfg["relay"]:
                texto, bien = t("relay_listo", s=self.cfg["sala"]), True
                direccion = f"{self.cfg['relay']} · {t('sala')} {self.cfg['sala']}"
            else:
                texto, bien = t("relay_falta"), False
        if modo != "no":
            self._chip(x1 + w - 20, 438, texto, bien)
        if direccion:
            cv.create_text(x1 + 20, 462, text=t("en_3ds", d=direccion), anchor="w", fill=AZUL_OSC, font=self.f_boton)
        if modo in ("tunel", "relay"):
            cv.create_text(x1 + 20, 488, text=t("tunel_srv") if modo == "tunel" else t("relay_tit"), anchor="w",
                           fill=GRIS, font=self.f_chico)
            cv.redondeado(x1 + 20, 500, w - 40, 32, 16, CELESTE2)
            cv.create_window(x1 + 38, 516, window=self.entrada_relay, anchor="w", width=w - 76, height=24)
        else:
            self.entrada_relay.place_forget()
        cv.texto_partido(x1 + 20, 540, w - 40, t("internet_nota"), GRIS, self.f_mini)

        # ---- posologia
        cv.tarjeta(x2, 272, w, 318, t("posologia"))
        cv.fila_interruptor(x2 + 20, 304, w - 40, t("iniciar_windows"), self.cfg["iniciar_windows"],
                            lambda: self.alternar("iniciar_windows"))
        cv.fila_interruptor(x2 + 20, 350, w - 40, t("bandeja_cerrar"), self.cfg["bandeja_cerrar"],
                            lambda: self.alternar("bandeja_cerrar"))
        cv.fila_interruptor(x2 + 20, 396, w - 40, t("calidad_auto"), self.cfg["auto"], lambda: self.alternar("auto"))
        cv.boton(x2 + 20, 526, w - 40, 46, t("config_avanzada"), self.abrir_configuracion)
        cv.create_text(x1, self.H - 22, text=t("pie"), anchor="w", fill=GRIS, font=self.f_chico)

    def _chip(self, xder, y, texto, bien):
        color, tinta = (VERDE_CLARO, VERDE_OSC) if bien else ((CELESTE, AZUL_OSC) if bien is None else ("#fbe7e9", ROJO_OSC))
        ancho = min(200, len(texto) * 7 + 30)
        self.cv.capsula(xder - ancho, y - 12, ancho, 24, color, borde=color, g=1)
        self.cv.create_text(xder - ancho / 2, y, text="● " + texto, fill=tinta, font=self.f_chico)

    def abrir_configuracion(self):
        Configuracion(self)


# ------------------------------------------------------ actualizar ----
class DialogoActualizar:
    W, H = 500, 270

    def __init__(self, app, info):
        self.app, self.info = app, info
        self.estado, self.fraccion = "pregunta", 0.0
        self.win = tk.Toplevel(app.root)
        self.win.title(f"Mirezepam · {app.t('act_tit')}")
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        try:
            self.win.iconbitmap(os.path.join(H.DIR_CFG, "mirezepam.ico"))
        except Exception:
            pass
        x = app.root.winfo_screenwidth() // 2 - self.W // 2
        y = app.root.winfo_screenheight() // 3 - self.H // 2
        self.win.geometry(f"{self.W}x{self.H}+{x}+{y}")
        self.cv = Lienzo(self.win, app, width=self.W, height=self.H, bg=FONDO)
        self.cv.pack(fill="both", expand=True)
        self.dibujar()

    def dibujar(self):
        cv, t, a = self.cv, self.app.t, self.app
        cv.delete("all")
        cv._n = 0
        for i in range(0, self.W, 40):
            cv.create_rectangle(i, 0, i + 20, 10, fill=AZUL, outline=AZUL)
            cv.create_rectangle(i + 20, 0, i + 40, 10, fill=AZUL_CLARO, outline=AZUL_CLARO)
        cv.pastilla_pixel(24, 34, 3)
        cv.create_text(90, 48, text=t("act_tit"), anchor="w", fill=AZUL_OSC, font=a.f_grande)
        if self.estado == "pregunta":
            cv.texto_partido(24, 86, self.W - 48, t("act_texto", n=self.info["version"], a=VERSION), TINTA, a.f_texto)
            cv.boton(self.W - 24 - 170, self.H - 66, 170, 44, t("act_si") + "  ↓", self.actualizar, VERDE, BLANCO, VERDE_OSC)
            cv.boton(self.W - 24 - 170 - 12 - 130, self.H - 66, 130, 44, t("act_luego"), self.win.destroy,
                     BLANCO, AZUL_OSC, GRIS_CLARO)
            cv.boton(24, self.H - 66, 130, 44, t("act_omitir"), self.omitir, BLANCO, GRIS, GRIS_CLARO)
        elif self.estado == "bajando":
            cv.create_text(self.W / 2, 120, text=t("act_bajando", p=int(self.fraccion * 100)), fill=TINTA, font=a.f_texto)
            cv.redondeado(40, 150, self.W - 80, 26, 13, CELESTE)
            ancho = max(26, int((self.W - 80) * self.fraccion))
            cv.redondeado(40, 150, ancho, 26, 13, AZUL)
        else:
            cv.texto_partido(24, 90, self.W - 48, t("act_error"), ROJO_OSC, a.f_texto)
            cv.boton(self.W - 24 - 170, self.H - 66, 170, 44, t("act_github"), self.abrir_github, AZUL)
            cv.boton(24, self.H - 66, 130, 44, t("act_luego"), self.win.destroy, BLANCO, AZUL_OSC, GRIS_CLARO)

    def omitir(self):
        self.app.cfg["omitir_version"] = self.info["version"]
        H.guardar_cfg(self.app.cfg)
        self.win.destroy()

    def abrir_github(self):
        import webbrowser
        webbrowser.open(actualizador.PAGINA)
        self.win.destroy()

    def actualizar(self):
        if not getattr(sys, "frozen", False):          # desde el codigo fuente: solo se abre la pagina
            self.abrir_github()
            return
        self.estado = "bajando"
        self.dibujar()

        def progreso(f):
            self.fraccion = f
            self.win.after(0, self.dibujar)

        def trabajo():
            try:
                ruta = actualizador.descargar(self.info, progreso)
            except Exception:
                self.estado = "error"
                self.win.after(0, self.dibujar)
                return
            self.win.after(0, lambda: self._instalar(ruta))
        threading.Thread(target=trabajo, daemon=True).start()

    def _instalar(self, ruta):
        import subprocess
        subprocess.Popen([ruta, "--actualizar"], close_fds=True)
        self.app.salir()


# ------------------------------------------------------ configuracion ----
class Configuracion:
    W, H = 880, 560
    PESTANAS = ["general", "imagen_tab", "controles", "mapeo", "atajos", "red", "seguridad", "acerca"]
    ENTRADAS_MAPA = [("A", "A"), ("B", "B"), ("X", "X"), ("Y", "Y"), ("UP", "↑"), ("DOWN", "↓"),
                     ("LEFT", "←"), ("RIGHT", "→"), ("START", "START"), ("SELECT", "SELECT"), ("L", "L"), ("R", "R")]
    NOMBRE_XBOX = {"UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→", "START": "Start", "BACK": "Back",
                   "GUIDE": "Guide"}

    def __init__(self, app):
        self.app = app
        self.cfg = dict(app.cfg)
        self.pestana = 0
        self.win = tk.Toplevel(app.root)
        self.win.title(f"Mirezepam · {app.t('configuracion')}")
        self.win.geometry(f"{self.W}x{self.H}")
        self.win.resizable(False, False)
        self.win.transient(app.root)
        try:
            self.win.iconbitmap(os.path.join(H.DIR_CFG, "mirezepam.ico"))
        except Exception:
            pass
        self.cv = Lienzo(self.win, app, width=self.W, height=self.H, bg=FONDO)
        self.cv.pack(fill="both", expand=True)
        self.entradas = {}
        for k in ("puerto", "relay", "sala"):
            e = tk.Entry(self.win, relief="flat", font=app.f_texto, fg=TINTA, bg=CELESTE2, insertbackground=TINTA)
            e.insert(0, str(self.cfg[k]))
            self.entradas[k] = e
        self.cfg["mapa"] = dict(self.cfg.get("mapa") or {})
        self.cfg["atajos"] = [list(a) for a in (self.cfg.get("atajos") or [])]
        for i in range(8):                        # 8 atajos: nombre escrito + teclas elegidas con botones
            e = tk.Entry(self.win, relief="flat", font=app.f_texto, fg=TINTA, bg=CELESTE2, insertbackground=TINTA)
            self.entradas[f"at_n{i}"] = e
        self._llenar_atajos()
        self.dibujar()

    MODIFICADORES = [("ctrl", "Ctrl"), ("shift", "Shift"), ("alt", "Alt"), ("win", "Win")]
    GRUPOS_TECLAS = [
        ("A – Z", [chr(c) for c in range(ord("a"), ord("z") + 1)]),
        ("0 – 9", [str(n) for n in range(10)]),
        ("F1 – F12", [f"f{n}" for n in range(1, 13)]),
        ("Tab · Enter · Esc…", ["tab", "enter", "esc", "space", "backspace", "del", "ins", "prtsc", "menu"]),
        ("↑ ↓ ← → · Home…", ["up", "down", "left", "right", "home", "end", "pgup", "pgdn"]),
        ("+ − , .", ["plus", "minus", "comma", "period"]),
        ("♪ Media", ["volup", "voldown", "mute", "play", "next", "prev"]),
    ]
    TECLAS = [""] + [k for _, g in GRUPOS_TECLAS for k in g]

    @staticmethod
    def nombre_tecla(k):
        especiales = {"": "—", "plus": "+", "minus": "−", "comma": ",", "period": ".", "up": "↑", "down": "↓",
                      "left": "←", "right": "→", "space": "Space", "backspace": "Bksp", "pgup": "PgUp",
                      "pgdn": "PgDn", "prtsc": "PrtSc", "volup": "Vol +", "voldown": "Vol −", "esc": "Esc"}
        return especiales.get(k, k.upper() if len(k) <= 3 else k.capitalize())

    def _combo_texto(self, i):
        d = self._teclas[i]
        return "+".join([m for m, _ in self.MODIFICADORES if m in d["mods"]] + ([d["tecla"]] if d["tecla"] else []))

    def _llenar_atajos(self):
        lista = self.cfg["atajos"]
        self._teclas = []
        for i in range(8):
            nombre, teclas = lista[i] if i < len(lista) else ("", "")
            partes = [p for p in teclas.lower().replace(" ", "").split("+") if p]
            mods = {p for p in partes if p in dict(self.MODIFICADORES)}
            resto = [p for p in partes if p not in mods]
            tecla = resto[-1] if resto else ""
            if tecla and tecla not in self.TECLAS:
                self.TECLAS = self.TECLAS + [tecla]          # p. ej. f13 escrito en una version anterior
            self._teclas.append({"mods": mods, "tecla": tecla})
            e = self.entradas[f"at_n{i}"]
            e.delete(0, "end")
            e.insert(0, nombre)

    def _tocar_atajo(self):
        self._leer_entradas()
        self.dibujar()

    def _alternar_mod(self, i, mod):
        mods = self._teclas[i]["mods"]
        mods.symmetric_difference_update({mod})
        self._tocar_atajo()

    def _poner_tecla(self, i, tecla):
        self._teclas[i]["tecla"] = tecla
        self._tocar_atajo()

    def _mover_tecla(self, i, d):
        ops = self.TECLAS
        actual = self._teclas[i]["tecla"]
        self._poner_tecla(i, ops[(ops.index(actual) + d) % len(ops)] if actual in ops else ops[0])

    def _menu_teclas(self, i, ev):
        m = tk.Menu(self.win, tearoff=0, font=self.app.f_chico)
        m.add_command(label="— " + self.app.t("mapeo_ninguno"), command=lambda: self._poner_tecla(i, ""))
        for titulo, grupo in self.GRUPOS_TECLAS:
            sub = tk.Menu(m, tearoff=0, font=self.app.f_chico)
            for k in grupo:
                sub.add_command(label=self.nombre_tecla(k), command=lambda k=k: self._poner_tecla(i, k))
            m.add_cascade(label=titulo, menu=sub)
        m.tk_popup(ev.x_root, ev.y_root)

    def _leer_entradas(self):
        atajos = []
        for i in range(8):                       # se guardan en su sitio (huecos incluidos) para no reordenar
            nombre = self.entradas[f"at_n{i}"].get().strip()[:20]
            teclas = self._combo_texto(i)
            if self._teclas[i]["tecla"] and H.teclas_atajo(teclas):
                if not nombre:                   # sin nombre: se usa la combinacion
                    nombre = "+".join(self.nombre_tecla(p) if p == self._teclas[i]["tecla"] else p.capitalize()
                                      for p in teclas.split("+"))[:20]
                atajos.append([nombre, teclas])
            else:
                atajos.append([nombre, ""])
        self.cfg["atajos"] = atajos
        for k, e in self.entradas.items():
            if k.startswith("at_"):
                continue
            v = e.get().strip()
            if k == "puerto":
                self.cfg[k] = int(v) if v.isdigit() and 1 <= int(v) <= 65535 else self.cfg[k]
            else:
                self.cfg[k] = v
        if not self.cfg["sala"]:
            self.cfg["sala"] = self.app.cfg["sala"]

    def cambiar(self, clave, valor):
        self._leer_entradas()
        self.cfg[clave] = valor
        self.dibujar()

    def paso(self, clave, d, minimo, maximo, salto):
        self.cambiar(clave, max(minimo, min(maximo, int(self.cfg[clave]) + d * salto)))

    def guardar(self):
        self._leer_entradas()
        self.app.aplicar_config(dict(self.cfg))
        self.win.destroy()

    def fabrica(self):
        for k, v in DEFECTO.items():
            if k not in ("relay",):
                self.cfg[k] = v
        self.cfg["mapa"] = {}
        self.cfg["atajos"] = [list(a) for a in H.ATAJOS_DEFECTO]
        self._llenar_atajos()
        for k in ("puerto",):
            self.entradas[k].delete(0, "end")
            self.entradas[k].insert(0, str(self.cfg[k]))
        self.dibujar()

    def dibujar(self):
        cv, t, a = self.cv, self.app.t, self.app
        cv.delete("all")
        cv._n = 0
        for e in self.entradas.values():
            e.place_forget()
        cv.create_rectangle(0, 0, 230, self.H, fill=CELESTE2, outline=CELESTE2)
        cv.create_rectangle(230, 0, 232, self.H, fill=BORDE_TARJ, outline=BORDE_TARJ)
        for i in range(0, 230, 40):
            cv.create_rectangle(i, 0, i + 20, 10, fill=AZUL, outline=AZUL)
            cv.create_rectangle(i + 20, 0, i + 40, 10, fill=AZUL_CLARO, outline=AZUL_CLARO)
        for i, p in enumerate(self.PESTANAS):
            sel = i == self.pestana
            cv.boton(18, 26 + i * 54, 194, 44, t(p), lambda i=i: (self._leer_entradas(), setattr(self, "pestana", i), self.dibujar()),
                     AZUL if sel else BLANCO, BLANCO if sel else AZUL_OSC, MARINO if sel else GRIS_CLARO)
        x, w = 256, self.W - 256 - 24
        p = self.PESTANAS[self.pestana]
        c = self.cfg
        if p == "general":
            cv.tarjeta(x, 24, w, 150, t("idioma_tit"))
            ops = [t("automatico_idioma"), "English", "Español", "日本語"]
            cv.segmentos(x + 20, 52, w - 40, 48, ops, textos_pc.IDIOMAS.index(c["idioma"]),
                         lambda i: self.cambiar("idioma", textos_pc.IDIOMAS[i]))
            ahora = textos_pc.NOMBRE_IDIOMA[textos_pc.idioma_windows()]
            cv.texto_partido(x + 20, 114, w - 40, t("idioma_nota", i=ahora))
            cv.tarjeta(x, 190, w, 270, t("al_arrancar"))
            filas = [("iniciar_windows", "iniciar_windows"), ("empezar_bandeja", "empezar_bandeja"),
                     ("servidor_al_abrir", "servidor_al_abrir"), ("aviso", "aviso"), ("buscar_act", "buscar_act")]
            for k, (clave, texto) in enumerate(filas):
                cv.fila_interruptor(x + 20, 222 + k * 46, w - 40, t(texto), c[clave],
                                    lambda clave=clave: self.cambiar(clave, not self.cfg[clave]))
        elif p == "imagen_tab":
            cv.tarjeta(x, 24, w, 416, t("imagen_detalle"))
            cv.create_text(x + 20, 72, text=t("calidad_max"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.pasos(x + w - 200, 56, 180, 34, c["calidad"], lambda d: self.paso("calidad", d, 20, 95, 5))
            cv.create_text(x + 20, 122, text=t("fps_max"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.pasos(x + w - 200, 106, 180, 34, c["fps"], lambda d: self.paso("fps", d, 5, 30, 5))
            n_mon = 1
            try:
                with H._MSS() as s:
                    n_mon = len(s.monitors) - 1
            except Exception:
                pass
            cv.create_text(x + 20, 172, text=t("monitor"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.pasos(x + w - 200, 156, 180, 34, f"{c['monitor']} / {n_mon}", lambda d: self.paso("monitor", d, 1, n_mon, 1))
            cv.fila_interruptor(x + 20, 208, w - 40, t("calidad_auto"), c["auto"], lambda: self.cambiar("auto", not c["auto"]))
            cv.fila_interruptor(x + 20, 256, w - 40, t("realzar"), c["realce"], lambda: self.cambiar("realce", not c["realce"]))
            cv.fila_interruptor(x + 20, 304, w - 40, t("cursor"), c["cursor"], lambda: self.cambiar("cursor", not c["cursor"]))
            cv.texto_partido(x + 20, 360, w - 40, t("imagen_nota"))
        elif p == "controles":
            cv.tarjeta(x, 24, w, 200, t("controles").upper())
            cv.fila_interruptor(x + 20, 60, w - 40, t("mando_virtual"), c["mando"], lambda: self.cambiar("mando", not c["mando"]))
            ok = H.vg is not None
            cv.capsula(x + 20, 116, 40, 22, VERDE if ok else ROJO, BLANCO, VERDE_OSC if ok else ROJO_OSC, 2)
            cv.texto_partido(x + 70, 118, w - 100, t("vigem_ok") if ok else t("vigem_no"), TINTA, a.f_texto)
        elif p == "mapeo":
            cv.tarjeta(x, 24, w, 456, t("mapeo_tit"))
            mapa = c["mapa"]
            defecto = H.mapa_defecto(c.get("layout", "etiqueta"))
            col_w = (w - 60) // 2
            for k, (entrada, etiqueta) in enumerate(self.ENTRADAS_MAPA):
                cx = x + 20 + (k // 6) * (col_w + 20)
                cy = 56 + (k % 6) * 46
                destino = mapa.get(entrada, defecto[entrada])
                cambiado = entrada in mapa and mapa[entrada] != defecto[entrada]
                cv.capsula(cx, cy, 96, 36, AZUL if cambiado else CELESTE, borde=AZUL_OSC, g=2)
                nombre_3ds = etiqueta + (f" ({t('mapeo_toque')})" if entrada == "SELECT" else "")
                cv.create_text(cx + 48, cy + 18, text=nombre_3ds, fill=BLANCO if cambiado else AZUL_OSC,
                               font=a.f_chico if entrada == "SELECT" else a.f_boton)
                cv.create_text(cx + 108, cy + 18, text="→", fill=GRIS, font=a.f_boton)
                if destino == "AUTO":
                    valor = "LT · ↓LB" if entrada == "L" else "RT · ↓RB"
                else:
                    valor = t("mapeo_ninguno") if destino == "NONE" else self.NOMBRE_XBOX.get(destino, destino)

                def mover(d, entrada=entrada, destino=destino, defecto_e=defecto[entrada]):
                    ops = H.destinos_de(entrada)
                    nuevo = ops[(ops.index(destino) + d) % len(ops)]
                    m = dict(self.cfg["mapa"])
                    if nuevo == defecto_e:
                        m.pop(entrada, None)
                    else:
                        m[entrada] = nuevo
                    self.cambiar("mapa", m)
                cv.pasos(cx + 120, cy + 1, col_w - 120, 34, valor, mover)
            cv.texto_partido(x + 20, 336, w - 40, t("mapeo_nota"))
            cv.boton(x + 20, 420, 220, 44, t("mapeo_reset"), lambda: self.cambiar("mapa", {}), BLANCO, AZUL_OSC, GRIS_CLARO)
        elif p == "atajos":
            cv.tarjeta(x, 24, w, 456, t("atajos_tit"))
            cv.create_text(x + 50, 58, text=t("atajo_nombre"), anchor="w", fill=GRIS, font=a.f_chico)
            cv.create_text(x + 206, 58, text=t("atajo_teclas"), anchor="w", fill=GRIS, font=a.f_chico)
            for i in range(8):
                y = 72 + i * 38
                d = self._teclas[i]
                activo = bool(d["tecla"])
                cv.create_text(x + 28, y + 15, text=f"★{i + 1}", fill=AZUL if activo else GRIS_CLARO, font=a.f_chico)
                cv.redondeado(x + 46, y, 150, 30, 15, CELESTE2)
                self.entradas[f"at_n{i}"].place(x=x + 58, y=y + 3, width=126, height=24)
                for j, (mod, etiqueta) in enumerate(self.MODIFICADORES):
                    on = mod in d["mods"]
                    bx = x + 206 + j * 50
                    tag = f"mod{i}_{j}"
                    cv.capsula(bx, y + 1, 46, 28, AZUL if on else CELESTE2, borde=AZUL_OSC if on else GRIS_CLARO, g=2)
                    cv.create_text(bx + 23, y + 15, text=etiqueta, fill=BLANCO if on else GRIS, font=a.f_chico, tags=(tag,))
                    cv.create_rectangle(bx, y + 1, bx + 46, y + 29, fill="", outline="", tags=(tag,))
                    cv.clic(tag, lambda i=i, mod=mod: self._alternar_mod(i, mod))
                cv.create_text(x + 407, y + 15, text="+", fill=GRIS, font=a.f_chico)
                kx, kw = x + 414, w - 414 - 18
                cv.pasos(kx, y, kw, 30, self.nombre_tecla(d["tecla"]), lambda dd, i=i: self._mover_tecla(i, dd))
                tag_c = f"tecla{i}"                    # clic en el centro: lista de teclas
                cv.create_rectangle(kx + 38, y, kx + kw - 38, y + 30, fill="", outline="", tags=(tag_c,))
                cv.tag_bind(tag_c, "<Button-1>", lambda ev, i=i: self._menu_teclas(i, ev))
                cv.tag_bind(tag_c, "<Enter>", lambda ev: cv.config(cursor="hand2"))
                cv.tag_bind(tag_c, "<Leave>", lambda ev: cv.config(cursor=""))
            cv.texto_partido(x + 20, 380, w - 40, t("atajos_nota"))
            def reset_atajos():
                self.cfg["atajos"] = [list(a) for a in H.ATAJOS_DEFECTO]
                self._llenar_atajos()
                self.dibujar()
            cv.boton(x + 20, 430, 220, 40, t("atajos_reset"), reset_atajos, BLANCO, AZUL_OSC, GRIS_CLARO)
        elif p == "red":
            cv.tarjeta(x, 24, w, 416, t("red").upper())
            cv.create_text(x + 20, 72, text=t("puerto"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.redondeado(x + w - 200, 56, 180, 34, 17, CELESTE2)
            self.entradas["puerto"].place(x=x + w - 184, y=61, width=148, height=24)
            cv.fila_interruptor(x + 20, 110, w - 40, t("upnp"), c["upnp"], lambda: self.cambiar("upnp", not c["upnp"]))
            cv.texto_partido(x + 20, 150, w - 40, t("upnp_nota"))
            cv.create_text(x + 20, 226, text=t("relay_tit"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.redondeado(x + 20, 244, w - 40, 36, 18, CELESTE2)
            self.entradas["relay"].place(x=x + 38, y=249, width=w - 76, height=26)
            cv.create_text(x + 20, 306, text=t("sala"), anchor="w", fill=TINTA, font=a.f_texto)
            cv.redondeado(x + 20, 324, w - 40, 36, 18, CELESTE2)
            self.entradas["sala"].place(x=x + 38, y=329, width=w - 76, height=26)
        elif p == "seguridad":
            cv.tarjeta(x, 24, w, 230, t("seguridad").upper())
            cv.create_text(x + 20, 76, text=H.clave_bonita(c["clave"]), anchor="w", fill=AZUL_OSC, font=a.f_clave)
            cv.texto_partido(x + 20, 108, w - 40, t("seguridad_nota"), TINTA, a.f_texto)
            def nueva():
                if messagebox.askyesno("Mirezepam", t("clave_nueva_q"), parent=self.win):
                    self.cambiar("clave", H.nueva_clave())
            cv.boton(x + 20, 186, 200, 44, t("clave_nueva"), nueva, BLANCO, ROJO, ROJO_OSC)
        else:
            cv.tarjeta(x, 24, w, 230, t("acerca").upper())
            cv.pastilla_pixel(x + 20, 56, 5)
            cv.create_text(x + 130, 80, text=f"Mirezepam {VERSION}", anchor="w", fill=AZUL_OSC, font=a.f_grande)
            cv.texto_partido(x + 20, 130, w - 40, t("acerca_nota"), TINTA, a.f_texto)
            cv.boton(x, 272, 280, 46, t("buscar_ahora") + "  ↻", lambda: self.app.buscar_actualizacion(True),
                     BLANCO, AZUL_OSC, GRIS_CLARO)
        cv.boton(self.W - 24 - 360, self.H - 70, 200, 46, t("valores_fabrica"), self.fabrica, BLANCO, AZUL_OSC, GRIS_CLARO)
        cv.boton(self.W - 24 - 150, self.H - 70, 150, 46, t("guardar") + "  ✓", self.guardar, AZUL)


def una_sola_vez():
    """Evita abrir dos Mirezepam a la vez (los dos querrian el mismo puerto)."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "Mirezepam_app_unica")
    return ctypes.windll.kernel32.GetLastError() != 183      # ERROR_ALREADY_EXISTS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bandeja", action="store_true", help="arrancar escondida en la bandeja")
    a = ap.parse_args()
    if not una_sola_vez():
        t = textos_pc.Textos(H.cargar_cfg().get("idioma", "auto"))
        ctypes.windll.user32.MessageBoxW(None, t("ya_abierta"), "Mirezepam", 0x40)
        return
    app = App(a.bandeja)
    app.root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # sin consola (exe con ventana): dejar el error en un archivo para poder diagnosticarlo
        import traceback
        os.makedirs(H.DIR_CFG, exist_ok=True)
        with open(os.path.join(H.DIR_CFG, "error.log"), "a", encoding="utf-8") as f:
            f.write(traceback.format_exc() + "\n")
        raise
