#!/usr/bin/env python3
"""Mirezepam - host para Windows.

Captura la pantalla del PC, la manda a la 3DS (dos JPEG, uno por pantalla) y
convierte los controles de la 3DS en mando virtual (ViGEm), raton y teclado.

Uso rapido:
    python mirezepam_host.py                          # LAN, puerto 47900
    python mirezepam_host.py --relay mivps.com        # ademas, por internet via relay
"""
import argparse
import ctypes
import io
import json
import os
import secrets
import socket
import struct
import sys
import threading
import time
from ctypes import wintypes

import mss
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from cryptography.exceptions import InvalidTag

import protocolo as P
from codificador import Codificador

_MSS = getattr(mss, "MSS", None) or mss.mss
if sys.stdout is not None:               # en el exe con ventana no hay consola
    sys.stdout.reconfigure(line_buffering=True)

# ---------------------------------------------------------------- Win32 ----
user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _UNION)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)

MOUSE_MOVE, LDOWN, LUP, RDOWN, RUP, WHEEL = 0x1, 0x2, 0x4, 0x8, 0x10, 0x800
KEY_EXT, KEY_UP, KEY_UNICODE = 0x1, 0x2, 0x4
VK_BACK, VK_RETURN, VK_ESC, VK_LWIN = 0x08, 0x0D, 0x1B, 0x5B
VK_LEFT, VK_UP, VK_RIGHT, VK_DOWN = 0x25, 0x26, 0x27, 0x28


def _enviar(*entradas):
    arr = (INPUT * len(entradas))(*entradas)
    user32.SendInput(len(entradas), arr, ctypes.sizeof(INPUT))


def raton(flags, dx=0, dy=0, data=0):
    i = INPUT(type=0)
    i.u.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)
    _enviar(i)


MDOWN, MUP = 0x20, 0x40
# teclas que Windows trata como "extendidas" (flechas, navegacion, Win, Supr, ...)
EXTENDIDAS = {VK_LEFT, VK_UP, VK_RIGHT, VK_DOWN, VK_LWIN, 0x21, 0x22, 0x23, 0x24, 0x2D, 0x2E, 0x2C,
              0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3}


def tecla(vk, arriba=False):
    i = INPUT(type=1)
    ext = KEY_EXT if vk in EXTENDIDAS else 0
    i.u.ki = KEYBDINPUT(vk, 0, ext | (KEY_UP if arriba else 0), 0, 0)
    _enviar(i)


def _ev_tecla(vk=0, scan=0, flags=0):
    i = INPUT(type=1)
    i.u.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return i


def escribir_texto(texto):
    """Escribe texto Unicode (acentos, n, emojis) con un solo SendInput por bloque."""
    eventos = []
    for ch in texto.replace("\r\n", "\n"):
        if ch == "\n":
            eventos += [_ev_tecla(VK_RETURN), _ev_tecla(VK_RETURN, flags=KEY_UP)]
            continue
        datos = ch.encode("utf-16-le")
        for k in range(0, len(datos), 2):
            u = int.from_bytes(datos[k:k + 2], "little")
            eventos += [_ev_tecla(0, u, KEY_UNICODE), _ev_tecla(0, u, KEY_UNICODE | KEY_UP)]
    for k in range(0, len(eventos), 200):
        _enviar(*eventos[k:k + 200])


def pos_cursor():
    p = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


# --------------------------------------------------------- mando virtual ----
try:
    import vgamepad as vg
    _XB = vg.XUSB_BUTTON
except Exception as e:  # ViGEmBus no instalado o vgamepad ausente
    vg = None
    _VG_ERROR = e


# ------------------------------------------------- remapeo y atajos ----
# Botones de la 3DS que se pueden remapear en modo mando. L/R en "AUTO" = gatillos con Shift (abajo + L/R)
ENTRADAS = {"A": P.K_A, "B": P.K_B, "X": P.K_X, "Y": P.K_Y, "UP": P.K_DUP, "DOWN": P.K_DDOWN,
            "LEFT": P.K_DLEFT, "RIGHT": P.K_DRIGHT, "START": P.K_START, "SELECT": None, "L": P.K_L, "R": P.K_R}
if vg is not None:
    XBOX = {"A": _XB.XUSB_GAMEPAD_A, "B": _XB.XUSB_GAMEPAD_B, "X": _XB.XUSB_GAMEPAD_X, "Y": _XB.XUSB_GAMEPAD_Y,
            "LB": _XB.XUSB_GAMEPAD_LEFT_SHOULDER, "RB": _XB.XUSB_GAMEPAD_RIGHT_SHOULDER,
            "UP": _XB.XUSB_GAMEPAD_DPAD_UP, "DOWN": _XB.XUSB_GAMEPAD_DPAD_DOWN,
            "LEFT": _XB.XUSB_GAMEPAD_DPAD_LEFT, "RIGHT": _XB.XUSB_GAMEPAD_DPAD_RIGHT,
            "START": _XB.XUSB_GAMEPAD_START, "BACK": _XB.XUSB_GAMEPAD_BACK,
            "L3": _XB.XUSB_GAMEPAD_LEFT_THUMB, "R3": _XB.XUSB_GAMEPAD_RIGHT_THUMB,
            "GUIDE": _XB.XUSB_GAMEPAD_GUIDE, "LT": None, "RT": None, "NONE": None}
else:
    XBOX = {k: None for k in ("A", "B", "X", "Y", "LB", "RB", "UP", "DOWN", "LEFT", "RIGHT", "START", "BACK",
                              "L3", "R3", "GUIDE", "LT", "RT", "NONE")}
DESTINOS = list(XBOX)                    # orden para elegir en la app del PC
DESTINOS_LR = ["AUTO"] + DESTINOS        # L/R ademas pueden quedarse en automatico


def destinos_de(entrada):
    return DESTINOS_LR if entrada in ("L", "R") else DESTINOS


def mapa_defecto(layout="etiqueta"):
    caras = {"A": "B", "B": "A", "X": "Y", "Y": "X"} if layout == "posicion" else {k: k for k in "ABXY"}
    m = dict(caras)
    m.update({"UP": "UP", "DOWN": "DOWN", "LEFT": "LEFT", "RIGHT": "RIGHT", "START": "START", "SELECT": "BACK",
              "L": "AUTO", "R": "AUTO"})
    return m


# Teclas para los atajos ("ctrl+shift+t", "win+d", "alt+f4", "f11"...)
_VK_NOMBRES = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "esc": 0x1B, "escape": 0x1B,
    "tab": 0x09, "enter": 0x0D, "space": 0x20, "backspace": 0x08, "bksp": 0x08, "del": 0x2E, "delete": 0x2E,
    "ins": 0x2D, "insert": 0x2D, "home": 0x24, "end": 0x23, "pgup": 0x21, "pgdn": 0x22, "up": 0x26,
    "down": 0x28, "left": 0x25, "right": 0x27, "prtsc": 0x2C, "printscreen": 0x2C, "volup": 0xAF,
    "voldown": 0xAE, "mute": 0xAD, "play": 0xB3, "next": 0xB0, "prev": 0xB1, "plus": 0xBB, "minus": 0xBD,
    "comma": 0xBC, "period": 0xBE, "menu": 0x5D,
}


_NOMBRE_DE_VK = {}
for _n, _v in _VK_NOMBRES.items():                      # el nombre mas corto de cada tecla
    if _v not in _NOMBRE_DE_VK or len(_n) < len(_NOMBRE_DE_VK[_v]):
        _NOMBRE_DE_VK[_v] = _n
_NOMBRE_DE_VK.update({0x11: "ctrl", 0x2C: "prtsc", 0x08: "backspace", 0x2E: "del", 0x1B: "esc"})


def nombre_vk(vk):
    """Codigo de tecla de Windows -> nombre para un atajo ('t', 'f11', 'tab'...). None si no se usa."""
    if 0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39:
        return chr(vk).lower()
    if 0x70 <= vk <= 0x87:
        return f"f{vk - 0x6F}"
    if 0x60 <= vk <= 0x69:                               # teclado numerico = numeros normales
        return str(vk - 0x60)
    if vk == 0x6B:
        return "plus"
    if vk == 0x6D:
        return "minus"
    return _NOMBRE_DE_VK.get(vk)


def teclas_atajo(texto):
    """'ctrl+shift+t' -> [0x11, 0x10, 0x54]. None si no se entiende."""
    vks = []
    for parte in texto.lower().replace(" ", "").split("+"):
        if not parte:
            return None
        if parte in _VK_NOMBRES:
            vks.append(_VK_NOMBRES[parte])
        elif len(parte) == 1 and (parte.isalpha() or parte.isdigit()):
            vks.append(ord(parte.upper()))
        elif parte[0] == "f" and parte[1:].isdigit() and 1 <= int(parte[1:]) <= 24:
            vks.append(0x6F + int(parte[1:]))
        else:
            return None
    return vks if 0 < len(vks) <= 4 else None


ATAJOS_DEFECTO = [["Snip", "win+shift+s"], ["Task view", "win+tab"], ["Close tab", "ctrl+w"],
                  ["Reopen tab", "ctrl+shift+t"], ["Full screen", "f11"], ["Rename", "f2"],
                  ["Zoom +", "ctrl+plus"], ["Zoom -", "ctrl+minus"]]


class Inyector:
    """Convierte el estado de la 3DS en mando / raton / teclado."""

    def __init__(self, layout, permitir_mando=True):
        self.mando = None
        self.permitir_mando = permitir_mando
        if not permitir_mando:
            pass
        elif vg is None:
            print(f"[!] Mando virtual desactivado ({_VG_ERROR}). Instala ViGEmBus + 'pip install vgamepad'.")
        else:
            self._crear_mando()
        self.layout = layout
        self.escritorio = self.mando is None   # sin ViGEm, arrancamos en modo escritorio
        self.perfil_gatillos = False
        # "Shift" en modo mando: mantener abajo en la cruceta cambia L/R al otro par
        # (gatillos LT/RT <-> bumpers LB/RB). Tocar o mantener abajo solo = abajo normal.
        self._shift_t = None           # cuando se pulso abajo (None = no pulsado)
        self._shift_usado = False      # se uso como Shift (se pulso L o R mientras)
        self._abajo_real = False       # se mantuvo sin L/R: es "abajo" de verdad
        self._pulso_abajo = 0.0        # hasta cuando mandar un toque corto de "abajo"
        self._pulso_select = 0.0       # hasta cuando mandar el toque de SELECT (Back)
        self.mapa = {}                 # remapeo del usuario: {"A": "B", ...} (vacio = de fabrica)
        self._destino_lr = {}          # L/R -> boton de Xbox elegido al apretarlo (fijo hasta soltar)
        self._previas = 0
        self.teclas = 0
        self.cpad = (0, 0)
        self.cstick = (0, 0)
        self.tocando = False
        self.rect_tactil = None        # (x, y, w, h) en coordenadas de escritorio
        self.botones_panel = 0
        self._resto = [0.0, 0.0]
        self._rueda_t = 0.0
        self._vivo = True
        self._lock = threading.Lock()
        threading.Thread(target=self._bucle, daemon=True).start()

    # ---- entrada de la 3DS
    def entrada(self, teclas, cpx, cpy, csx, csy, toca, tx, ty):
        with self._lock:
            antes = self.teclas
            self.teclas, self.cpad, self.cstick = teclas, (cpx, cpy), (csx, csy)
            if self.escritorio:
                self._escritorio_botones(antes, teclas)
            else:
                self._actualizar_mando()
            self._tactil(bool(toca), tx, ty)

    def _escritorio_botones(self, antes, ahora):
        cambio = antes ^ ahora
        if not cambio:
            return
        mapa_raton = {P.K_A: (LDOWN, LUP), P.K_B: (RDOWN, RUP)}
        for bit, (d, u) in mapa_raton.items():
            if cambio & bit:
                raton(d if ahora & bit else u)
        mapa_tecla = {P.K_DUP: VK_UP, P.K_DDOWN: VK_DOWN, P.K_DLEFT: VK_LEFT, P.K_DRIGHT: VK_RIGHT,
                      P.K_X: VK_RETURN, P.K_Y: VK_BACK, P.K_START: VK_LWIN, P.K_ZL: VK_ESC}
        for bit, vk in mapa_tecla.items():
            if cambio & bit:
                tecla(vk, arriba=not (ahora & bit))

    def destino(self, entrada):
        """Boton de Xbox para un boton de la 3DS: el remapeo del usuario o el de fabrica."""
        if self.mapa and self.mapa.get(entrada) in destinos_de(entrada):
            return self.mapa[entrada]
        return mapa_defecto(self.layout)[entrada]

    def _actualizar_mando(self):
        m = self.mando
        if m is None:
            return
        t = self.teclas
        ahora = time.perf_counter()
        pulsados = set()                                     # nombres de botones de Xbox a pulsar
        for nombre, bit in ENTRADAS.items():
            if nombre in ("DOWN", "SELECT", "L", "R"):
                continue
            if t & bit:
                pulsados.add(self.destino(nombre))

        # ---- abajo en la cruceta: Shift o "abajo" normal (va a lo que tenga asignado ABAJO)
        abajo = bool(t & P.K_DDOWN)
        if abajo and self._shift_t is None:                       # se acaba de pulsar
            self._shift_t, self._shift_usado, self._abajo_real = ahora, False, False
        elif not abajo and self._shift_t is not None:             # se acaba de soltar
            if not self._shift_usado and not self._abajo_real:
                self._pulso_abajo = ahora + 0.08                  # fue un toque: mandar "abajo" corto
            self._shift_t = None
            self._abajo_real = False
        if abajo and not self._shift_usado and ahora - self._shift_t > 0.25:
            self._abajo_real = True                               # mantenido sin L/R: abajo de verdad
        shift = abajo and not self._abajo_real
        if self._abajo_real or ahora < self._pulso_abajo:
            pulsados.add(self.destino("DOWN"))
        if ahora < self._pulso_select:                            # SELECT tocado (sin atajo)
            pulsados.add(self.destino("SELECT"))

        # ---- botones traseros: L/R = par base; Shift + L/R = el otro par; ZL/ZR (New 3DS) = el otro par
        gatillos_base = self.perfil_gatillos
        for bit, lado, (gat, hombro) in ((P.K_L, "L", ("LT", "LB")), (P.K_R, "R", ("RT", "RB"))):
            fijo = self.destino(lado)
            if fijo != "AUTO":                                    # remapeado: siempre ese boton, sin Shift
                if t & bit:
                    pulsados.add(fijo)
                    if abajo and not self._shift_usado:          # aqui abajo no es Shift: es abajo de verdad
                        self._abajo_real = True
                        pulsados.add(self.destino("DOWN"))
                continue
            if t & bit:
                if not (self._previas & bit) or bit not in self._destino_lr:
                    # se decide al apretar y se mantiene hasta soltar (no cambia a mitad de accion)
                    self._destino_lr[bit] = gatillos_base != shift
                    if shift:
                        self._shift_usado = True
                pulsados.add(gat if self._destino_lr[bit] else hombro)
            else:
                self._destino_lr.pop(bit, None)
        if t & P.K_ZL:
            pulsados.add("LB" if gatillos_base else "LT")
        if t & P.K_ZR:
            pulsados.add("RB" if gatillos_base else "RT")
        self._previas = t

        for nombre, boton in XBOX.items():
            if boton is not None:
                (m.press_button if nombre in pulsados else m.release_button)(button=boton)
        m.left_trigger(value=255 if "LT" in pulsados else 0)
        m.right_trigger(value=255 if "RT" in pulsados else 0)
        m.left_joystick(x_value=_eje(self.cpad[0], 150), y_value=_eje(self.cpad[1], 150))
        m.right_joystick(x_value=_eje(self.cstick[0], 140), y_value=_eje(self.cstick[1], 140))
        m.update()

    def pulsar_back(self):
        """SELECT tocado solo (sin atajo): Esc en modo raton; en modo mando, su boton asignado (Back)."""
        if self.escritorio or self.mando is None:
            tecla(VK_ESC)
            tecla(VK_ESC, True)
            return
        with self._lock:
            self._pulso_select = time.perf_counter() + 0.12
            self._actualizar_mando()

    # ---- panel de la 3DS: trackpad y atajos
    def raton_panel(self, dx, dy, rueda, botones):
        with self._lock:
            if dx or dy:
                raton(MOUSE_MOVE, dx, dy)
            if rueda:
                raton(WHEEL, data=120 * rueda)
            cambio = self.botones_panel ^ botones
            for bit, (d, u) in ((1, (LDOWN, LUP)), (2, (RDOWN, RUP)), (4, (MDOWN, MUP))):
                if cambio & bit:
                    raton(d if botones & bit else u)
            self.botones_panel = botones

    def texto(self, flags, txt):
        """Teclado de la 3DS -> PC. Puede abrir antes la busqueda de Windows o la barra del navegador."""
        if flags & P.TXT_BUSCAR:
            tecla(VK_LWIN)
            tecla(VK_LWIN, True)
            time.sleep(0.7)                 # que se abra Inicio con el cuadro de busqueda
        if flags & P.TXT_WEB:
            self.combo([0x11, 0x4C])        # Ctrl+L
            time.sleep(0.15)
        escribir_texto(txt)
        if flags & P.TXT_ENTER:
            time.sleep(0.12 if flags & P.TXT_BUSCAR else 0.03)
            tecla(VK_RETURN)
            tecla(VK_RETURN, True)

    @staticmethod
    def combo(vks):
        for vk in vks:
            tecla(vk)
        for vk in reversed(vks):
            tecla(vk, True)

    # ---- tactil absoluto (cuando la pantalla de abajo muestra el PC)
    def _tactil(self, toca, tx, ty):
        r = self.rect_tactil
        if r is None:
            return
        if toca:
            x = r[0] + int(min(max(tx, 0), 319) * r[2] / 320)
            y = r[1] + int(min(max(ty, 0), 239) * r[3] / 240)
            user32.SetCursorPos(x, y)
            if not self.tocando:
                raton(LDOWN)
        elif self.tocando:
            raton(LUP)
        self.tocando = toca

    # ---- movimiento continuo del raton (modo escritorio)
    def _bucle(self):
        ultimo = time.perf_counter()
        while self._vivo:
            time.sleep(0.01)
            ahora = time.perf_counter()
            dt, ultimo = ahora - ultimo, ahora
            with self._lock:
                if not self.escritorio:
                    # el "abajo" mantenido o el toque corto dependen del tiempo, no solo de la entrada
                    if self.mando is not None and (self._shift_t is not None or self._pulso_abajo > 0
                                                   or self._pulso_select > 0):
                        if self._pulso_abajo and ahora > self._pulso_abajo + 0.05:
                            self._pulso_abajo = 0.0
                        if self._pulso_select and ahora > self._pulso_select + 0.05:
                            self._pulso_select = 0.0
                        self._actualizar_mando()
                    continue
                x, y = self.cpad
                mag = (x * x + y * y) ** 0.5
                if mag > 18:
                    f = min((mag - 18) / 130, 1.0) ** 1.7 * 1500 * dt / mag
                    self._resto[0] += x * f
                    self._resto[1] -= y * f
                    dx, dy = int(self._resto[0]), int(self._resto[1])
                    self._resto[0] -= dx
                    self._resto[1] -= dy
                    if dx or dy:
                        raton(MOUSE_MOVE, dx, dy)
                rueda = 0
                if self.teclas & P.K_L or self.cstick[1] > 40:
                    rueda = 1
                if self.teclas & P.K_R or self.cstick[1] < -40:
                    rueda = -1
                if rueda and ahora - self._rueda_t > 0.09:
                    self._rueda_t = ahora
                    raton(WHEEL, data=120 * rueda)

    def soltar_todo(self):
        with self._lock:
            if self.escritorio:
                self._escritorio_botones(self.teclas, 0)
            self.teclas, self.cpad, self.cstick = 0, (0, 0), (0, 0)
            self._shift_t, self._shift_usado, self._abajo_real = None, False, False
            self._pulso_abajo, self._pulso_select, self._previas = 0.0, 0.0, 0
            self._destino_lr.clear()
            if self.mando is not None:
                self.mando.reset()
                self.mando.update()
            if self.tocando:
                raton(LUP)
            self.tocando = False
            for bit, u in ((1, LUP), (2, RUP), (4, MUP)):
                if self.botones_panel & bit:
                    raton(u)
            self.botones_panel = 0

    def _crear_mando(self, intentos=4):
        """ViGEm a veces falla justo despues de cerrar otro mando virtual: reintentar."""
        for i in range(intentos):
            try:
                self.mando = vg.VX360Gamepad()
                return True
            except Exception as e:
                ultimo = e
                time.sleep(0.5 * (i + 1))
        print(f"[!] No se pudo crear el mando virtual: {ultimo}")
        return False

    def cambiar_modo(self):
        """Devuelve la clave del mensaje (MSG)."""
        if self.mando is None and (vg is None or not self.permitir_mando or not self._crear_mando(2)):
            return "modo_sin"
        self.soltar_todo()
        with self._lock:
            self.escritorio = not self.escritorio
        return "modo_esc" if self.escritorio else "modo_mando"

    def configurar(self, mando, nintendo, gatillos):
        """Ajustes que manda la 3DS al conectarse."""
        self.soltar_todo()
        if mando and self.mando is None and vg is not None and self.permitir_mando:
            self._crear_mando(2)
        with self._lock:
            self.escritorio = not (mando and self.mando is not None)
            self.layout = "posicion" if nintendo else "etiqueta"
            self.perfil_gatillos = gatillos


def _eje(v, rango):
    if abs(v) < 12:
        return 0
    return int(max(-32767, min(32767, v * 32767 / rango)))


# ---------------------------------------------------------------- video ----
# Mensajes que se ven en la 3DS, en su idioma: (ingles, espanol, japones)
MSG = {
    "conectado": ("Connected  (SELECT+R: zoom)", "Conectado  (SELECT+R: zoom)", "接続しました（SELECT+R：ズーム）"),
    "zoom": ("Zoom {z}", "Zoom {z}", "ズーム {z}"),
    "sigue": ("  (follows the mouse)", "  (sigue al ratón)", "（マウス追従）"),
    "vista": ("View: {v}", "Vista: {v}", "表示: {v}"),
    "abajo_pc": ("Bottom: PC (SELECT+A: panel)", "Abajo: PC (SELECT+A: panel)", "下画面：PC（SELECT+Aで戻る）"),
    "calidad_max": ("Max quality: {q}", "Calidad máxima: {q}", "最大画質: {q}"),
    "auto_si": ("Auto quality ON", "Calidad automática SÍ", "自動画質 オン"),
    "auto_no": ("Auto quality OFF", "Calidad automática NO", "自動画質 オフ"),
    "monitor": ("Monitor {a} of {b}", "Monitor {a} de {b}", "モニター {a}/{b}"),
    "modo_esc": ("Mouse mode", "Modo ratón/teclado", "マウスモード"),
    "modo_mando": ("Gamepad mode", "Modo mando", "パッドモード"),
    "modo_sin": ("Mouse mode (no ViGEm)", "Modo ratón (sin ViGEm)", "マウスモード（ViGEmなし）"),
    "gat_lt": ("L/R = triggers LT/RT · Down+L/R = LB/RB", "L/R = gatillos LT/RT · abajo+L/R = LB/RB",
               "L/R＝LT/RT・下+L/R＝LB/RB"),
    "gat_lb": ("L/R = bumpers LB/RB · Down+L/R = LT/RT", "L/R = bumpers LB/RB · abajo+L/R = LT/RT",
               "L/R＝LB/RB・下+L/R＝LT/RT"),
    "hd": ("HD image 800x240", "Imagen HD 800x240", "HD画質 800x240"),
    "estable": ("Stable image 400x240", "Imagen estable 400x240", "安定画質 400x240"),
    "w_esc": ("Mouse", "Ratón", "マウス"),
    "w_mando": ("Pad", "Mando", "パッド"),
    "w_est": ("Std", "Est", "安定"),
    "w_abajo": ("Bottom", "Abajo", "下画面"),
    "ultra": ("ULTRA image: max sharpness, may stutter", "Imagen ULTRA: máxima nitidez, puede ir a tirones", "ULTRA画質：最高画質（不安定）"),
    "solo_abajo": ("PC on the bottom screen only", "PC solo en la pantalla de abajo", "PCを下画面だけに表示"),
}

VISTAS = ["espejo", "lupa", "extendida"]
VISTAS_PANEL = ["espejo", "lupa"]         # con el panel abajo solo importa la pantalla de arriba
NOMBRE_VISTA = {"espejo": "Completa", "lupa": "Lupa (zoom al cursor)", "extendida": "Extendida"}
# Cursor de pixel (el mismo que dibuja la 3DS en cursor.c): W blanco, B negro
FLECHA = [
    "B..........", "BB.........", "BWB........", "BWWB.......", "BWWWB......", "BWWWWB.....",
    "BWWWWWB....", "BWWWWWWB...", "BWWWWWWWB..", "BWWWWWWWWB.", "BWWWWWBBBBB", "BWWBWWB....",
    "BWB.BWWB...", "BB..BWWB...", "B....BWWB..", ".....BWWB..", "......BB...",
]
_FLECHA_IMG = {}


def _flecha(ex):
    """Imagen RGBA del cursor (ex = 2: pixeles la mitad de anchos en HD)."""
    if ex not in _FLECHA_IMG:
        img = Image.new("RGBA", (11 * ex, len(FLECHA)), (0, 0, 0, 0))
        for y, fila in enumerate(FLECHA):
            for x in range(11 * ex):
                c = fila[x // ex]
                if c != ".":
                    img.putpixel((x, y), (255, 255, 255, 255) if c == "W" else (0, 0, 0, 255))
        _FLECHA_IMG[ex] = img
    return _FLECHA_IMG[ex]
# Zoom de la pantalla de arriba con el panel: fraccion del ancho del monitor que se ve
ZOOMS = [1.0, 0.66, 0.5, 0.36, 0.25]
ZOOM_TXT = ["x1", "x1.5", "x2", "x3", "x4"]


_PATRON = {}


def _patron(w, h):
    """Imagen de prueba: 8 columnas numeradas de colores y lineas finas para ver la nitidez."""
    if (w, h) not in _PATRON:
        img = Image.new("RGB", (w, h), (20, 20, 20))
        d = ImageDraw.Draw(img)
        colores = [(220, 60, 60), (230, 150, 40), (220, 210, 50), (70, 200, 80),
                   (60, 190, 210), (60, 100, 230), (150, 80, 220), (220, 80, 170)]
        try:
            f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", h // 5)
            fp = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", max(12, h // 54))
        except OSError:
            f = fp = ImageFont.load_default()
        for i, c in enumerate(colores):
            x0 = w * i // 8
            d.rectangle((x0, 0, w * (i + 1) // 8 - 1, h // 3), fill=c)
            d.text((x0 + w // 40, h // 14), str(i + 1), font=f, fill=(0, 0, 0))
        for x in range(0, w, 4):                       # lineas verticales de 1 px cada 4 px
            d.line((x, h // 3 + 10, x, h // 2), fill=(255, 255, 255))
        texto = "Mirezepam - prueba de nitidez: si lees esta frase, el texto chico se ve bien. 0123456789"
        for k in range(6):
            d.text((w // 40, h // 2 + 20 + k * (h // 12)), texto, font=fp, fill=(255, 255, 255))
        _PATRON[(w, h)] = img
    return _PATRON[(w, h)].copy()


DIR_APP = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def _fuente():
    """DotGothic16: pixelada y con japones, igual que la app de la 3DS."""
    try:
        return ImageFont.truetype(os.path.join(DIR_APP, "fuentes", "DotGothic16.ttf"), 16)
    except OSError:
        try:
            return ImageFont.load_default(size=14)
        except TypeError:
            return ImageFont.load_default()


class Sesion:
    """Una conexion con una 3DS: captura, codifica por bandas y atiende los controles.

    Optimizaciones pensadas para la Old 3DS (CPU de 268 MHz, Wi-Fi 802.11g):
      * La imagen se manda ya rotada: la 3DS decodifica directo a su framebuffer.
      * Solo viajan las bandas de 16 columnas de pantalla que cambiaron. Mover el
        cursor o escribir en una ventana suele tocar 1-3 bandas de 25: la 3DS
        decodifica mucho menos y el Wi-Fi descansa.
      * Calidad automatica: si la 3DS o la red no dan abasto (el host pasa mucho
        tiempo esperando confirmaciones) baja la calidad; si sobra, la sube.
      * Con la pantalla quieta, se reenvia una vez a calidad maxima (texto nitido).
    """

    def __init__(self, canal, args, inyector, estado, ui=None):
        self.ui = ui if ui is not None else {}
        self.idioma = 0                 # 0 ingles, 1 espanol, 2 japones (lo dice la 3DS)
        self.fps_cliente = 30
        self.c = canal
        self.args = args
        self.iny = inyector
        self.estado = estado            # dict compartido entre sesiones
        self.vivo = True
        self.en_vuelo = 0
        self.cond = threading.Condition()
        self.ultimo_ack = time.time()
        # que trozos viajan, por pantalla. Sin recortes hasta que el cliente diga que los entiende (M_CONFIG)
        self.cod = [Codificador(recortes=False), Codificador(recortes=False)]
        self.recortes = False           # la 3DS entiende recortes (lo dice en M_CONFIG)
        self.saturacion = 0.0           # 0..1: cuanto tiempo la 3DS no da abasto (media movil)
        self.ligero = False             # Ultra saturado: lo que se mueve va ligero (con histeresis)
        self.cursor_local = False       # la 3DS dibuja el cursor de arriba (solo se manda su posicion)
        self._r_top = None              # zona del PC que se ve arriba (para situar el cursor)
        self._cache = None              # (clave, top, bot) de la ultima composicion
        # captura en paralelo: un hilo captura el cuadro siguiente mientras se codifica este
        self._cap_cond = threading.Condition()
        self._cap = None                # (instante, monitor, tamano, bgra)
        self._cap_pedida = False
        self.forzar = True
        self.osd = ("", 0.0)
        self.frame_id = 0
        self.enviados = {}              # frame_id -> instante de envio (para medir latencia)
        self.lat_ms = 0.0
        self.dec_ms = 0
        self.stats = {"frames": 0, "bytes": 0, "bandas": 0, "t": time.time()}
        self.fuente = _fuente()
        self.espera = 0.0
        self.t_ventana = time.perf_counter()
        self.t_ultimo_cambio = time.perf_counter()
        self.ultimo_estado = ""
        self.ancho_top = 400            # 800 = modo HD (pantalla de arriba en 800x240)
        self.ultra = False              # modo Ultra (HD + color completo + calidad 95)
        self.es_new = False
        self.ds = False                 # Mirezepam Lite: Nintendo DS (256x192 sin rotar, panel siempre abajo)
        self.alto_top = 240
        self.region = None              # zona del escritorio que se ve con zoom (x, y, w, h)
        self.t_estado = 0.0

    # ---- mensajes a la 3DS
    def t(self, clave, **kw):
        return MSG[clave][self.idioma].format(**kw)

    def mensaje(self, texto, seg=2.5):
        self.osd = (texto, time.time() + seg)
        print(f"\n    {texto}")
        self.enviar_estado(forzar=True)

    def _lista_atajos(self):
        lista = getattr(self.args, "atajos", None)
        if not isinstance(lista, list):
            return ATAJOS_DEFECTO
        # solo los que tienen teclas validas (la app guarda tambien los huecos vacios)
        return [a for a in lista if isinstance(a, (list, tuple)) and len(a) == 2 and a[0] and teclas_atajo(str(a[1]))]

    def enviar_atajos(self):
        """Nombres de los atajos del usuario para los botones '★' del panel de la 3DS."""
        partes = []
        for nombre, _ in self._lista_atajos()[:8]:
            b = str(nombre).encode("utf-8")[:15]
            while b and (b[-1] & 0xC0) == 0x80:      # no cortar una letra a medias
                b = b[:-1]
            if b and (b[-1] & 0xC0) == 0xC0:
                b = b[:-1]
            partes.append(bytes([len(b)]) + b)
        try:
            self.c.enviar(bytes([P.M_ATAJOS, len(partes)]) + b"".join(partes))
        except OSError:
            pass

    def _atajo(self, i):
        lista = self._lista_atajos()
        if i < len(lista):
            vks = teclas_atajo(lista[i][1])
            if vks:
                self.iny.combo(vks)
                self.mensaje(str(lista[i][0]), 1.2)

    def enviar_estado(self, forzar=False):
        e = self.estado
        modo = self.t("w_esc") if self.iny.escritorio else self.t("w_mando")
        if e["abajo"] in ("panel", "solo"):
            nombre = "ULTRA" if self.ultra else "HD" if self.ancho_top > 400 else self.t("w_est")
            if e["abajo"] == "solo":
                nombre = self.t("w_abajo")
            vista = f"{nombre} {ZOOM_TXT[e['zoom']]}"
        else:
            vista = NOMBRE_VISTA[e["vista"]].split(" ")[0]
        if self.ds:
            vista = ZOOM_TXT[e["zoom"]]
        q = f"Q{e['calidad']}{'a' if e['auto'] else ''}"
        txt = f"{modo} · {vista} · {q} · {int(self.lat_ms)}ms"
        if not forzar and txt == self.ultimo_estado:
            return
        self.ultimo_estado = txt
        self.t_estado = time.time()
        try:
            self.c.enviar(bytes([P.M_ESTADO]) + txt.encode("utf-8"))
        except OSError:
            pass

    # ---- hilo receptor
    def _recibir(self):
        try:
            while self.vivo:
                m = self.c.recibir()
                t = m[0]
                if t == P.M_ACK:
                    _, fid, ms = P.ACK.unpack_from(m)
                    ahora = time.perf_counter()
                    with self.cond:
                        t_envio = self.enviados.pop(fid, None)
                        if t_envio is not None:
                            rtt = (ahora - t_envio) * 1000
                            self.lat_ms = rtt if not self.lat_ms else self.lat_ms * 0.8 + rtt * 0.2
                        self.en_vuelo = max(0, self.en_vuelo - 1)
                        self.ultimo_ack = time.time()
                        self.dec_ms = ms
                        self.cond.notify_all()
                elif t == P.M_INPUT:
                    _, k, cx, cy, sx, sy, toca, tx, ty = P.INPUT.unpack_from(m)
                    self.iny.entrada(k, cx, cy, sx, sy, toca, tx, ty)
                elif t == P.M_RATON:
                    _, dx, dy, rueda, botones = P.RATON.unpack_from(m)
                    self.iny.raton_panel(dx, dy, rueda, botones)
                elif t == P.M_COMBO:
                    n = m[1]
                    self.iny.combo(list(m[2:2 + n]))
                elif t == P.M_TEXTO and len(m) >= 2:
                    # en otro hilo: la busqueda espera a que abra el menu Inicio
                    threading.Thread(target=self.iny.texto, daemon=True,
                                     args=(m[1], m[2:].decode("utf-8", "replace"))).start()
                elif t == P.M_CMD:
                    self._comando(m[1])
                elif t == P.M_ATAJO and len(m) >= 2:
                    self._atajo(m[1])
                elif t == P.M_CONFIG and len(m) >= P.CONFIG.size:
                    self._config(*P.CONFIG.unpack_from(m)[1:])
        except Exception as e:
            if self.vivo:
                print(f"\n[-] Conexion terminada: {e}")
        finally:
            self.vivo = False
            with self.cond:
                self.cond.notify_all()

    def _config(self, ancho, idioma, qmax, fps, zoom, flags):
        """Ajustes de la 3DS (Antes de conectar / Ajustes): imagen, idioma y controles."""
        e = self.estado
        self.idioma = min(idioma, 2)
        self.ancho_top = 256 if self.ds else 800 if ancho >= 800 else 400
        self.ultra = bool(flags & P.CFG_ULTRA) and self.ancho_top > 400 and not self.ds
        self.recortes = bool(flags & P.CFG_RECORTES)
        self.cursor_local = bool(flags & P.CFG_CURSOR)
        for c in self.cod:
            c.recortes = self.recortes
        e["calidad_max"] = max(20, min(95, qmax, self.args.calidad))    # el PC pone el tope
        e["auto"] = bool(flags & P.CFG_AUTO)
        if self.ultra:
            # Ultra: lo mas nitido posible aunque vaya a tirones: color completo, calidad 95,
            # sin bajar calidad automaticamente
            e["calidad_max"] = 95
            e["auto"] = False
        e["calidad"] = e["calidad_max"]
        self.fps_cliente = max(5, min(30, fps))
        e["zoom"] = min(zoom, len(ZOOMS) - 1)
        self.region = None
        self.iny.configurar(bool(flags & P.CFG_MANDO), bool(flags & P.CFG_NINTENDO), bool(flags & P.CFG_GATILLOS))
        self.ui.update(imagen="DS" if self.ds else "ULTRA" if self.ultra else "HD" if self.ancho_top > 400 else "400",
                       modo="mando" if not self.iny.escritorio else "raton")
        self._refrescar()
        if not self.ds:
            self.mensaje(self.t("ultra" if self.ultra else "hd" if self.ancho_top > 400 else "estable"), 2)

    def _comando(self, cmd):
        e = self.estado
        if cmd in (P.CMD_ZOOM_MAS, P.CMD_ZOOM_MENOS) or (cmd == P.CMD_VISTA and e["abajo"] in ("panel", "solo")):
            if cmd == P.CMD_VISTA:
                e["zoom"] = (e["zoom"] + 1) % len(ZOOMS)
            else:
                d = 1 if cmd == P.CMD_ZOOM_MAS else -1
                e["zoom"] = max(0, min(len(ZOOMS) - 1, e["zoom"] + d))
            self.region = None
            self.mensaje(self.t("zoom", z=ZOOM_TXT[e["zoom"]]) + (self.t("sigue") if e["zoom"] else ""), 1.5)
        elif cmd == P.CMD_VISTA:
            lista = VISTAS_PANEL if e["abajo"] == "panel" else VISTAS
            i = lista.index(e["vista"]) if e["vista"] in lista else -1
            e["vista"] = lista[(i + 1) % len(lista)]
            self.mensaje(self.t("vista", v=NOMBRE_VISTA[e["vista"]]))
        elif cmd in (P.CMD_ABAJO_PANEL, P.CMD_ABAJO_PC, P.CMD_SOLO_ABAJO):
            e["abajo"] = {P.CMD_ABAJO_PANEL: "panel", P.CMD_ABAJO_PC: "pc", P.CMD_SOLO_ABAJO: "solo"}[cmd]
            if e["abajo"] != "pc" and e["vista"] not in VISTAS_PANEL:
                e["vista"] = "espejo"
            self.region = None
            self._refrescar()
            if e["abajo"] == "pc":
                self.mensaje(self.t("abajo_pc"), 3)
            elif e["abajo"] == "solo":
                self.mensaje(self.t("solo_abajo"), 2)
            else:
                self.enviar_estado(forzar=True)
        elif cmd in (P.CMD_CALIDAD_MAS, P.CMD_CALIDAD_MENOS):
            d = 10 if cmd == P.CMD_CALIDAD_MAS else -10
            e["calidad_max"] = max(20, min(95, e["calidad_max"] + d))
            e["calidad"] = e["calidad_max"]
            self._refrescar()
            self.mensaje(self.t("calidad_max", q=e["calidad_max"]))
        elif cmd == P.CMD_CALIDAD_AUTO:
            e["auto"] = not e["auto"]
            if not e["auto"]:
                e["calidad"] = e["calidad_max"]
            self.mensaje(self.t("auto_si" if e["auto"] else "auto_no"))
        elif cmd == P.CMD_MONITOR:
            with _MSS() as s:
                n = len(s.monitors) - 1
            e["monitor"] = e["monitor"] % n + 1
            self._refrescar()
            self.mensaje(self.t("monitor", a=e["monitor"], b=n))
        elif cmd == P.CMD_MODO:
            self.mensaje(self.t(self.iny.cambiar_modo()))
            self.ui["modo"] = "raton" if self.iny.escritorio else "mando"
        elif cmd == P.CMD_PERFIL:
            self.iny.perfil_gatillos = not self.iny.perfil_gatillos
            self.mensaje(self.t("gat_lt" if self.iny.perfil_gatillos else "gat_lb"))
        elif cmd == P.CMD_SELECT:
            self.iny.pulsar_back()
        elif cmd == P.CMD_REFRESCAR:
            self._refrescar()

    def _refrescar(self):
        for c in self.cod:
            c.reiniciar()
        self.forzar = True

    # ---- render
    def _hilo_captura(self):
        """Captura la pantalla cuando se la piden (asi va en paralelo con escalar/codificar).
        A 2560x1440, capturar cuesta ~30 ms: solaparlo casi duplica los fps que da el PC."""
        with _MSS() as sct:
            while self.vivo:
                with self._cap_cond:
                    while self.vivo and not self._cap_pedida:
                        self._cap_cond.wait(0.2)
                    self._cap_pedida = False
                if not self.vivo:
                    break
                mons = sct.monitors
                mon = mons[min(self.estado["monitor"], len(mons) - 1)]
                try:
                    g = sct.grab(mon)
                    cap = (time.perf_counter(), mon, g.size, g.bgra)
                except Exception:
                    cap = None
                with self._cap_cond:
                    self._cap = cap
                    self._cap_cond.notify_all()

    def pedir_captura(self):
        with self._cap_cond:
            self._cap_pedida = True
            self._cap_cond.notify_all()

    def _captura_reciente(self, max_edad=0.04):
        """La ultima captura si es de hace menos de max_edad; si no, pide una y la espera."""
        with self._cap_cond:
            cap = self._cap
            if cap is None or time.perf_counter() - cap[0] > max_edad:
                self._cap = None
                self._cap_pedida = True
                self._cap_cond.notify_all()
                while self.vivo and self._cap is None:
                    self._cap_cond.wait(0.5)
                cap = self._cap
            self._cap = None            # cada captura se usa una vez
            return cap

    def _componer(self, sct=None):
        e = self.estado
        if self.args.patron or getattr(self.args, "imagen", None):
            with _MSS() as s:
                mons = s.monitors
            mon = mons[min(e["monitor"], len(mons) - 1)]
            crudo, tam = None, None
        else:
            cap = self._captura_reciente()
            if cap is None:
                return None, None
            _, mon, tam, crudo = cap
        mx, my, mw, mh = mon["left"], mon["top"], mon["width"], mon["height"]
        if crudo is None and getattr(self.args, "imagen", None):
            if getattr(self, "_demo", None) is None or self._demo.size != (mw, mh):
                self._demo = Image.open(self.args.imagen).convert("RGB").resize((mw, mh), Image.LANCZOS)
            full = self._demo
        elif crudo is None:
            full = _patron(mw, mh)
        cur = pos_cursor()
        # nada cambio (pantalla, cursor si se dibuja aqui, vista, zoom...): reutilizar lo ultimo
        # y ahorrarse escalar, realzar y rotar (la CPU del PC queda libre)
        texto_osd = self.osd[0] if self.osd[0] and time.time() < self.osd[1] else ""
        cursor_cuenta = not self.cursor_local or e["abajo"] != "panel" or e["zoom"] > 0
        clave = (e["vista"], e["zoom"], e["abajo"], e["monitor"], self.ancho_top, self.ultra,
                 texto_osd, cur if cursor_cuenta else None)
        if crudo is not None and self._cache and self._cache[0] == clave and self._cache[1] == crudo and not self.forzar:
            return self._cache[2], self._cache[3]
        if crudo is not None:
            full = Image.frombytes("RGB", tam, crudo, "raw", "BGRX")
        vista = e["vista"]
        rect_full = (mx, my, mw, mh)
        panel = e["abajo"] == "panel"
        solo = e["abajo"] == "solo"
        if self.ds:
            e["abajo"] = "panel"
            panel, solo = True, False
            r_top, r_bot = self._region_zoom(mon, cur, 4, 3), rect_full
        elif solo:
            # solo abajo: la pantalla de arriba no se captura, ni escala ni codifica (CPU y Wi-Fi libres)
            r_top, r_bot = None, self._region_zoom(mon, cur, 4, 3)
        elif panel:
            r_top, r_bot = self._region_zoom(mon, cur), rect_full
        elif vista == "lupa":
            zw = min(mw, 800)
            zh = min(mh, zw * 240 // 400)
            cx = min(max(cur[0] - mx - zw // 2, 0), mw - zw)
            cy = min(max(cur[1] - my - zh // 2, 0), mh - zh)
            r_top, r_bot = (mx + cx, my + cy, zw, zh), rect_full
        elif vista == "extendida":
            r_top = (mx, my, mw, mh // 2)
            r_bot = (mx, my + mh // 2, mw, mh - mh // 2)
        else:
            r_top = r_bot = rect_full
        self._r_top = r_top
        top = None if solo else self._escalar(full, mon, r_top, (self.ancho_top, self.alto_top), None if self.cursor_local else cur)
        bot = None if panel else self._escalar(full, mon, r_bot, (320, 240), cur)
        self.iny.rect_tactil = None if panel else r_bot
        texto, hasta = self.osd
        if texto and time.time() < hasta:
            self._osd(top if top is not None else bot, texto)
        elif texto:
            self.osd = ("", 0.0)
        self._cache = (clave, crudo, top, bot) if crudo is not None else None
        return top, bot

    def _osd(self, top, texto):
        d = ImageDraw.Draw(top)
        d.fontmode = "1"
        caja = d.textbbox((6, 0), texto, font=self.fuente)
        alto = caja[3] - caja[1]
        if top.width > 400:
            # en HD los pixeles son la mitad de anchos: dibujar el texto a 400 y estirarlo
            capa = Image.new("RGB", (caja[2] + 6, alto + 10))
            dc = ImageDraw.Draw(capa)
            dc.fontmode = "1"
            dc.text((6, 4 - caja[1]), texto, fill=(255, 230, 80), font=self.fuente)
            capa = capa.resize((capa.width * 2, capa.height), Image.NEAREST)
            top.paste(capa, (0, top.height - capa.height))
        else:
            h = top.height
            d.rectangle((0, h - alto - 10, caja[2] + 6, h), fill=(0, 0, 0))
            d.text((6, h - alto - 6 - caja[1]), texto, fill=(255, 230, 80), font=self.fuente)

    def _region_zoom(self, mon, cur, prop_w=5, prop_h=3):
        """Zona visible con zoom. Solo se mueve cuando el cursor se acerca al borde
        (como un juego de estrategia): asi la imagen no tiembla y casi todas las
        bandas siguen iguales mientras mueves el raton dentro de la zona."""
        mx, my, mw, mh = mon["left"], mon["top"], mon["width"], mon["height"]
        f = ZOOMS[self.estado["zoom"]]
        if f >= 1:
            self.region = None
            return (mx, my, mw, mh)
        zw = int(mw * f)
        zh = min(mh, zw * prop_h // prop_w)     # 5:3 arriba, 4:3 abajo
        cx, cy = cur[0] - mx, cur[1] - my
        if self.region is None or self.region[2:] != (zw, zh):
            rx, ry = cx - zw // 2, cy - zh // 2
        else:
            rx, ry = self.region[0], self.region[1]
            bx, by = zw * 18 // 100, zh * 18 // 100   # margen que empuja la zona
            if cx < rx + bx: rx = cx - bx
            if cx > rx + zw - bx: rx = cx - zw + bx
            if cy < ry + by: ry = cy - by
            if cy > ry + zh - by: ry = cy - zh + by
        rx = max(0, min(mw - zw, rx))
        ry = max(0, min(mh - zh, ry))
        self.region = (rx, ry, zw, zh)
        return (mx + rx, my + ry, zw, zh)

    def _escalar(self, full, mon, r, tam, cur):
        x, y, w, h = r[0] - mon["left"], r[1] - mon["top"], r[2], r[3]
        img = full.crop((x, y, x + w, y + h)) if (x, y, w, h) != (0, 0) + full.size else full
        # Lanczos: mas nitido que bilineal para texto; el costo es del PC, no de la 3DS
        img = img.resize(tam, Image.LANCZOS, reducing_gap=3.0)
        if (tam[0] > 400 or self.ds) and w > tam[0] and not getattr(self.args, "sin_realce", False):
            fuerza = 95 if self.ultra else 60
            img = img.filter(ImageFilter.UnsharpMask(radius=0.8, percent=fuerza, threshold=2 if self.ultra else 3))
        if cur is None or getattr(self.args, "sin_cursor", False):
            return img
        px, py = self._pos_en(cur, r, tam)
        ex = 2 if tam[0] > 400 else 1      # pixeles HD: mitad de anchos
        if -11 * ex < px < tam[0] and -17 < py < tam[1]:
            flecha = _flecha(ex)
            img.paste(flecha, (px, py), flecha)
        return img

    @staticmethod
    def _pos_en(cur, r, tam):
        """Posicion del puntero del PC en pixeles de una pantalla que muestra la zona r."""
        return int((cur[0] - r[0]) * tam[0] / r[2]), int((cur[1] - r[1]) * tam[1] / r[3])

    def _hilo_cursor(self):
        """~60 veces/s: manda a la 3DS donde esta el puntero (solo si se movio). Va aparte del
        video, asi el cursor se mueve al instante aunque la imagen vaya cargada."""
        ultimo = None
        while self.vivo:
            time.sleep(1 / 60)
            if not self.cursor_local:
                continue
            r = self._r_top
            pos = (-32768, 0)
            if r is not None and self.estado["abajo"] != "solo" and not getattr(self.args, "sin_cursor", False):
                x, y = self._pos_en(pos_cursor(), r, (self.ancho_top, self.alto_top))
                if -40 < x < self.ancho_top and -40 < y < self.alto_top:
                    pos = (x, y)
            if pos != ultimo:
                try:
                    self.c.enviar(P.CURSOR.pack(P.M_CURSOR, *pos))
                except OSError:
                    return
                ultimo = pos

    def _calidades(self):
        """(calidad, submuestreo) para lo que cambia ahora y (objetivo, sub_objetivo) final.
        Ultra: calidad 95 a color completo mientras la 3DS da abasto; si se satura, lo que se
        mueve va ligero y se refina a Ultra exacto en cuanto se queda quieto."""
        e = self.estado
        if self.ultra:
            obj = (e["calidad_max"], 0)
            # histeresis: entra con saturacion > 0.5 y sale con < 0.15 (no alterna nitido/borroso)
            if self.saturacion > 0.5:
                self.ligero = True
            elif self.saturacion < 0.15:
                self.ligero = False
            return ((75, 2) if self.ligero else obj), obj
        return (e["calidad"], 2), (e["calidad_max"], 2)

    def _ajustar_calidad(self):
        """Cada segundo: si el host paso >45% del tiempo esperando a la 3DS, bajar calidad."""
        ahora = time.perf_counter()
        dt = ahora - self.t_ventana
        if dt < 1.0:
            return
        frac = self.espera / dt
        self.espera, self.t_ventana = 0.0, ahora
        e = self.estado
        if not e["auto"]:
            return
        if frac > 0.45 and e["calidad"] > 25:
            e["calidad"] = max(25, e["calidad"] - 6)
        elif frac < 0.15 and e["calidad"] < e["calidad_max"]:
            e["calidad"] = min(e["calidad_max"], e["calidad"] + 3)

    # ---- bucle principal
    def correr(self):
        threading.Thread(target=self._recibir, daemon=True).start()
        threading.Thread(target=self._hilo_cursor, daemon=True).start()
        threading.Thread(target=self._hilo_captura, daemon=True).start()
        self.mensaje(self.t("conectado"), 4)
        self.enviar_atajos()
        with _MSS() as sct:
            while self.vivo:
                t_espera = time.perf_counter()
                with self.cond:
                    while self.vivo and self.en_vuelo >= self.args.en_vuelo:
                        self.cond.wait(0.5)
                        if time.time() - self.ultimo_ack > 20:
                            print("\n[-] La 3DS dejo de responder")
                            self.vivo = False
                if not self.vivo:
                    break
                t0 = time.perf_counter()
                esperado = t0 - t_espera
                self.espera += esperado
                # la 3DS va saturada si el host tuvo que esperar confirmaciones (con histeresis)
                self.saturacion = self.saturacion * 0.7 + (0.3 if esperado > 0.004 else 0.0)
                self._ajustar_calidad()

                (q, sub), (q_obj, sub_obj) = self._calidades()
                refinar = self.en_vuelo == 0          # hay hueco: reenviar lo pendiente con calidad buena
                presupuesto = (12 if self.ds else 64 if self.es_new else 32) * 1024   # refinar sin frenar los controles
                top, bot = self._componer(sct)
                bandas = []
                for pant, img in ((0, top), (1, bot)):
                    if img is not None:
                        bandas += [(pant,) + t for t in self.cod[pant].codificar(
                            img, q, sub, q_obj, sub_obj, refinar, presupuesto)]
                self.forzar = False
                if bandas:
                    self.t_ultimo_cambio = t0
                    self.frame_id = (self.frame_id + 1) & 0xFFFFFFFF
                    if self.recortes:
                        partes = [P.FRAME_HDR.pack(P.M_FRAME, self.frame_id, len(bandas), P.FR_RECORTES)]
                        partes += [P.BANDA2.pack(s, f, n, x0, w, len(j)) for s, f, n, x0, w, j in bandas]
                    else:
                        partes = [P.FRAME_HDR.pack(P.M_FRAME, self.frame_id, len(bandas), 0)]
                        partes += [P.BANDA.pack(s, f, n, len(j)) for s, f, n, x0, w, j in bandas]
                    partes += [b[-1] for b in bandas]
                    datos = b"".join(partes)
                    with self.cond:
                        self.en_vuelo += 1
                        self.enviados[self.frame_id] = time.perf_counter()
                    try:
                        self.c.enviar(datos)
                    except OSError as e:
                        print(f"\n[-] Error enviando: {e}")
                        break
                    s = self.stats
                    s["frames"] += 1
                    s["bytes"] += len(datos)
                    s["bandas"] += sum(b[2] * b[4] for b in bandas) // (P.ALTO_BANDA * 240)   # en bandas completas
                if time.time() - self.t_estado > 2:
                    self.enviar_estado()
                self._imprimir_stats()
                # Old 3DS en HD: maximo 20 fps para que le quede CPU para el tactil y los botones
                fps = min(self.args.fps, self.fps_cliente)
                if self.ds:
                    fps = min(fps, 15)                   # la DS no decodifica mas; asi le queda CPU al tactil
                elif not self.es_new and self.ancho_top > 400:
                    fps = min(fps, 20)
                # pedir la captura siguiente ~32 ms antes de necesitarla: llega fresca y a tiempo
                espera = 1.0 / fps - (time.perf_counter() - t0)
                if espera > 0.032:
                    time.sleep(espera - 0.032)
                    espera = 0.032
                self.pedir_captura()
                if espera > 0:
                    time.sleep(espera)
        self.vivo = False
        with self._cap_cond:
            self._cap_cond.notify_all()
        self.iny.soltar_todo()
        try:
            self.c.sock.close()
        except OSError:
            pass

    def _imprimir_stats(self):
        s = self.stats
        dt = time.time() - s["t"]
        if dt >= 1.5:
            self.ui.update(fps=round(s["frames"] / dt, 1), kbs=round(s["bytes"] / dt / 1024),
                           lat=int(self.lat_ms), calidad=self.estado["calidad"])
        if dt >= 3:
            bpf = s["bandas"] / s["frames"] if s["frames"] else 0
            print(f"    {s['frames'] / dt:5.1f} fps  {s['bytes'] / dt / 1024:6.1f} KB/s  "
                  f"bandas/frame {bpf:4.1f}  lat {self.lat_ms:4.0f} ms  dec {self.dec_ms:2d} ms  "
                  f"Q{self.estado['calidad']}   ", end="\r")
            s.update(frames=0, bytes=0, bandas=0, t=time.time())


# ------------------------------------------------------------- conexion ----
class Servidor:
    def __init__(self, args, clave, al_evento=None):
        self.args = args
        print("    Preparando clave...", end="\r")
        self.base = P.derivar_base(clave)
        self.iny = Inyector(args.layout, not getattr(args, "sin_mando", False))
        self.iny.mapa = dict(getattr(args, "mapa", None) or {})
        self.ocupado = threading.Lock()
        self.activo = False
        self.sockets = []
        self.sesion = None
        self.al_evento = al_evento or (lambda tipo, info: None)
        self.ui = {"conectado": False}
        self.estado = {"vista": args.vista, "calidad": args.calidad, "calidad_max": args.calidad,
                       "auto": not args.sin_auto, "monitor": args.monitor, "abajo": "panel",
                       "zoom": 0}

    def atender(self, sock, origen):
        """Handshake + sesion. 'sock' ya esta emparejado."""
        if not self.ocupado.acquire(blocking=False):
            print(f"[!] Rechazado {origen}: ya hay una sesion activa")
            sock.close()
            return
        try:
            sock.settimeout(15)
            nh = os.urandom(16)
            sock.sendall(nh)
            nc = P.recibir_exacto(sock, 16)
            k_c2h, k_h2c = P.derivar_claves(self.base, nc, nh)
            canal = P.Canal(sock, k_h2c, k_c2h)
            try:
                hola = canal.recibir()
            except InvalidTag:
                print(f"[!] {origen}: clave incorrecta")
                self.al_evento("clave_mala", origen)
                time.sleep(1)
                return
            if hola[0] != P.M_HELLO_C:
                return
            es_new = len(hola) > 2 and hola[2] == 1
            es_ds = len(hola) > 2 and hola[2] == 2       # Mirezepam Lite (Nintendo DS / DS Lite / DSi)
            canal.enviar(bytes([P.M_HELLO_H, P.VERSION]) + socket.gethostname().encode()[:32])
            if len(hola) < 2 or hola[1] != P.VERSION:
                print(f"[!] {origen}: la app de la 3DS es de otra version ({hola[1] if len(hola) > 1 else '?'}, "
                      f"este host es {P.VERSION}). Copia el .3dsx nuevo a la SD.")
                time.sleep(1)
                return
            sock.settimeout(None)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            modelo = "Nintendo DS" if es_ds else "New 3DS" if es_new else "Old 3DS"
            print(f"[+] {modelo} conectada desde {origen}")
            self.ui.clear()
            self.ui.update(conectado=True, origen=origen, modelo=modelo,
                           fps=0, kbs=0, lat=0, calidad=self.estado["calidad"], imagen="400", modo="raton")
            self.al_evento("conectada", self.ui["modelo"])
            self.estado["abajo"] = "panel"
            if self.estado["vista"] not in VISTAS_PANEL:
                self.estado["vista"] = "espejo"
            ses = Sesion(canal, self.args, self.iny, self.estado, self.ui)
            ses.es_new = es_new
            if es_ds:
                ses.ds, ses.ancho_top, ses.alto_top = True, 256, 192
                ses.cod = [Codificador(False, rotar=False, ancho=256), Codificador(False, rotar=False, ancho=256)]
            self.sesion = ses
            ses.correr()
            print("\n[-] Sesion cerrada")
            self.al_evento("desconectada", "")
        except Exception as e:
            print(f"[-] {origen}: {e}")
        finally:
            try:
                sock.close()
            except OSError:
                pass
            self.sesion = None
            self.ui.clear()
            self.ui["conectado"] = False
            self.ocupado.release()

    # ---- encender / apagar (la app con ventana usa esto)
    def iniciar(self, lan=True, relay=None, sala=None):
        self.activo = True
        if lan:
            threading.Thread(target=self.directo, daemon=True).start()
            threading.Thread(target=self.descubrimiento, daemon=True).start()
        if relay:
            host, _, puerto = relay.partition(":")
            threading.Thread(target=self.relay, args=(host, int(puerto or P.PUERTO_RELAY), sala), daemon=True).start()

    def desconectar(self):
        ses = self.sesion
        if ses:
            ses.vivo = False
            try:
                ses.c.sock.close()
            except OSError:
                pass

    def detener(self):
        self.activo = False
        self.desconectar()
        for s in self.sockets:
            try:
                s.close()
            except OSError:
                pass
        self.sockets = []

    def descubrimiento(self):
        """Responde a la 3DS cuando busca PCs en la red local (UDP, siempre en el puerto pedido)."""
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        puerto_udp = self.args.puerto
        try:
            u.bind(("0.0.0.0", puerto_udp))
        except OSError as e:
            print(f"[!] Busqueda automatica desactivada: {e}")
            return
        nombre = socket.gethostname()[:24].encode("ascii", "replace")
        u.settimeout(1)
        self.sockets.append(u)
        while self.activo:
            try:
                datos, addr = u.recvfrom(64)
                if datos.startswith(P.DESCUBRIR):
                    u.sendto(b"MZP1 %d " % self.args.puerto + nombre, addr)
            except socket.timeout:
                continue
            except OSError:
                if not self.activo:
                    break
                time.sleep(0.5)

    def directo(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        base = self.args.puerto
        for p in range(base, base + 10):          # si el puerto esta ocupado, probar los siguientes
            try:
                srv.bind(("0.0.0.0", p))
                break
            except OSError:
                continue
        else:
            print(f"[!] Puertos {base}-{base + 9} ocupados")
            self.al_evento("puerto_ocupado", str(base))
            return
        if p != base:
            print(f"[!] Puerto {base} ocupado: uso {p}")
            self.args.puerto = p                  # la busqueda por Wi-Fi anuncia el puerto real
            self.al_evento("puerto_cambiado", str(p))
        srv.listen(2)
        srv.settimeout(1)
        self.sockets.append(srv)
        while self.activo:
            try:
                s, addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            s.settimeout(None)
            threading.Thread(target=self._directo_uno, args=(s, addr), daemon=True).start()

    def _directo_uno(self, s, addr):
        try:
            s.settimeout(10)
            linea = P.leer_linea(s)
            if not linea.startswith("MZP1 client"):
                s.close()
                return
            s.sendall(b"OK PAIRED\n")
        except Exception:
            s.close()
            return
        self.atender(s, f"{addr[0]} (LAN)")

    def relay(self, servidor, puerto, sala):
        espera = 2
        while self.activo:
            try:
                s = socket.create_connection((servidor, puerto), timeout=15)
                self.sockets.append(s)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                s.sendall(f"MZP1 host {sala}\n".encode())
                s.settimeout(90)
                while True:
                    linea = P.leer_linea(s)
                    if linea == "OK WAIT":
                        print(f"[*] Registrado en relay {servidor}:{puerto} sala '{sala}'")
                        espera = 2
                    elif linea == "OK PAIRED":
                        break
                    elif linea.startswith("ERR"):
                        raise ConnectionError(f"relay respondio {linea}")
                self.atender(s, f"relay {servidor}")
            except Exception as e:
                if not self.activo:
                    break
                print(f"[!] Relay: {e}. Reintento en {espera}s")
                time.sleep(espera)
                espera = min(espera * 2, 60)


# ----------------------------------------------------------------- main ----
ALFABETO = "abcdefghjkmnpqrstuvwxyz23456789"
DIR_CFG = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Mirezepam")
RUTA_CFG = os.path.join(DIR_CFG, "config.json")
RUTA_VIEJA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mirezepam_host.json")


def cargar_cfg():
    """Configuracion comun de la app con ventana y del host de consola (misma clave)."""
    for ruta in (RUTA_CFG, RUTA_VIEJA):          # la version de antes la guardaba junto al script
        try:
            with open(ruta, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            continue
    return {}


def guardar_cfg(cfg):
    os.makedirs(DIR_CFG, exist_ok=True)
    tmp = RUTA_CFG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp, RUTA_CFG)


def nueva_clave():
    return "".join(secrets.choice(ALFABETO) for _ in range(12))


def clave_bonita(clave):
    c = P.normalizar_clave(clave)
    return "-".join(c[i:i + 4] for i in range(0, len(c), 4))


def ips_locales():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(i for i in ips if not i.startswith("127."))


def main():
    cfg = cargar_cfg()
    ap = argparse.ArgumentParser(description="Mirezepam - host de escritorio remoto para 3DS")
    ap.add_argument("--puerto", type=int, default=cfg.get("puerto", P.PUERTO_DIRECTO), help="puerto LAN")
    ap.add_argument("--relay", default=cfg.get("relay"), help="servidor relay, p. ej. mivps.com o mivps.com:47901")
    ap.add_argument("--sala", default=cfg.get("sala"), help="nombre de sala en el relay")
    ap.add_argument("--clave", default=None, help="clave compartida (por defecto la guardada/generada)")
    ap.add_argument("--fps", type=float, default=cfg.get("fps", 30), help="fps maximos (la 3DS marca el ritmo)")
    ap.add_argument("--calidad", type=int, default=cfg.get("calidad", 60),
                    help="calidad JPEG maxima 20-95 (la automatica baja de aqui si hace falta)")
    ap.add_argument("--sin-auto", action="store_true", help="calidad fija, sin ajuste automatico")
    ap.add_argument("--vista", choices=VISTAS, default=cfg.get("vista", "espejo"))
    ap.add_argument("--monitor", type=int, default=cfg.get("monitor", 1), help="1 = principal")
    ap.add_argument("--layout", choices=["etiqueta", "posicion"], default=cfg.get("layout", "etiqueta"),
                    help="etiqueta: A->A de Xbox; posicion: A (derecha)->B de Xbox")
    ap.add_argument("--en-vuelo", type=int, default=cfg.get("en_vuelo", 2),
                    help="frames enviados sin confirmar (1 = menos latencia, 2-3 = mas fps por internet)")
    ap.add_argument("--sin-lan", action="store_true", help="no escuchar en la red local")
    ap.add_argument("--patron", action="store_true", help="enviar una imagen de prueba en vez de la pantalla")
    ap.add_argument("--imagen", help="enviar esta imagen fija en vez de la pantalla (demos y capturas)")
    ap.add_argument("--nueva-clave", action="store_true", help="generar una clave nueva")
    args = ap.parse_args()

    if args.nueva_clave or not cfg.get("clave"):
        cfg["clave"] = nueva_clave()
    if not args.sala:
        args.sala = cfg.get("sala") or "pc-" + "".join(secrets.choice(ALFABETO) for _ in range(6))
    cfg["sala"] = args.sala
    if args.relay:
        cfg["relay"] = args.relay
    guardar_cfg(cfg)
    clave = args.clave or cfg["clave"]      # --clave es temporal: no pisa la clave guardada

    print("=" * 60)
    print(" MIREZEPAM host  -  escritorio remoto para 3DS")
    print("=" * 60)
    print(f" Clave:  {clave_bonita(clave)}     (escribela en la 3DS; los guiones no importan)")
    if not args.sin_lan:
        print(f" LAN:    {', '.join(ips_locales()) or '?'}  puerto {args.puerto}")
    if args.relay:
        print(f" Relay:  {args.relay}   sala: {args.sala}")
    print(f" {args.fps:g} fps max, calidad {args.calidad} ({'fija' if args.sin_auto else 'automatica'})")
    print("=" * 60)

    srv = Servidor(args, clave)
    srv.iniciar(lan=not args.sin_lan, relay=args.relay, sala=args.sala)
    if not args.sin_lan:
        print(f"[*] Esperando a la 3DS en el puerto {args.puerto}...")
    if args.sin_lan and not args.relay:
        sys.exit("Nada que hacer: usa --relay o quita --sin-lan")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        srv.iny.soltar_todo()
        print("\nSaliendo.")


if __name__ == "__main__":
    main()
