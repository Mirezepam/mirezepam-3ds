"""Instalador de Mirezepam para Windows (sin permisos de administrador).

  MirezepamSetup.exe               -> asistente: carpeta, acceso directo en el escritorio, etc.
  <carpeta>\\Uninstall.exe          -> desinstalador (es este mismo programa con --desinstalar)

Instala en %LOCALAPPDATA%\\Programs\\Mirezepam (por usuario, como Discord o VS Code), crea el
acceso del menu Inicio, opcionalmente el del escritorio, y se registra en
"Aplicaciones instaladas" de Windows. La configuracion y la clave (%APPDATA%\\Mirezepam) se
conservan al actualizar y al desinstalar (para no obligar a las 3DS a escribir otra clave).
"""
import ctypes
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

VERSION = "0.8"
NOMBRE = "Mirezepam"
EXE = "Mirezepam.exe"
DESINSTALADOR = "Uninstall.exe"
CLAVE_DESINST = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Mirezepam"
CLAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"

AZUL, AZUL_OSC, MARINO, AZUL_CLARO = "#1e5aa8", "#123d78", "#0b2a57", "#3d8bd9"
CIELO, CELESTE, CELESTE2, BLANCO = "#8ec1f2", "#cfe3f8", "#eef3f9", "#ffffff"
TINTA, GRIS, GRIS_CLARO, VERDE = "#14365f", "#5e7a9c", "#b4c3d6", "#2f9e62"
PASTILLA = [
    "..OOOOOOOOOOOOOO..", ".OAAAAAAAAWWWWWWO.", "OAWWWAAAAWWWWWWWWO", "OAWAAAAAAWWWWWWWWO",
    "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO", "OAAAAAAAAWWWWWWWWO",
    ".OAAAAAAAWWWWWWWO.", "..OOOOOOOOOOOOOO..",
]

TEXTOS = {
    "titulo": ("Install Mirezepam", "Instalar Mirezepam", "Mirezepamをインストール"),
    "sub": ("Remote desktop server for your Old 3DS", "Servidor de escritorio remoto para tu Old 3DS",
            "Old 3DS用リモートデスクトップサーバー"),
    "carpeta": ("INSTALL FOLDER", "CARPETA DE INSTALACIÓN", "インストール先"),
    "cambiar": ("Change", "Cambiar", "変更"),
    "opciones": ("OPTIONS", "OPCIONES", "オプション"),
    "escritorio": ("Create a desktop shortcut", "Crear acceso directo en el escritorio", "デスクトップにショートカットを作成"),
    "inicio": ("Start with Windows (in the tray)", "Iniciar con Windows (en la bandeja)", "Windows起動時に開始（トレイ）"),
    "abrir": ("Open Mirezepam when done", "Abrir Mirezepam al terminar", "完了後にMirezepamを開く"),
    "nota": ("No admin rights needed. Your key and settings are kept.",
             "No necesita administrador. Tu clave y tus ajustes se conservan.",
             "管理者権限は不要。キーと設定は保持されます。"),
    "instalar": ("Install", "Instalar", "インストール"),
    "actualizar": ("Update", "Actualizar", "アップデート"),
    "cancelar": ("Cancel", "Cancelar", "キャンセル"),
    "instalando": ("Installing...", "Instalando...", "インストール中…"),
    "listo": ("Mirezepam is installed!", "¡Mirezepam está instalado!", "インストールが完了しました！"),
    "listo_nota": ("Find it in the Start menu. Uninstall it from Windows Settings → Apps.",
                   "Lo tienes en el menú Inicio. Se desinstala desde Configuración → Aplicaciones.",
                   "スタートメニューから起動できます。アンインストールは設定→アプリから。"),
    "cerrar": ("Close", "Cerrar", "閉じる"),
    "error": ("Could not install", "No se pudo instalar", "インストールできませんでした"),
    "desinst_q": ("Uninstall Mirezepam?\n\nYour key and settings stay in %APPDATA%\\Mirezepam "
                  "(delete that folder to remove them too).",
                  "¿Desinstalar Mirezepam?\n\nTu clave y tus ajustes quedan en %APPDATA%\\Mirezepam "
                  "(borra esa carpeta para quitarlos también).",
                  "Mirezepamをアンインストールしますか？\n\nキーと設定は %APPDATA%\\Mirezepam に残ります。"),
    "desinst_ok": ("Mirezepam was uninstalled.", "Mirezepam se desinstaló.", "アンインストールしました。"),
}


def idioma():
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x0A: 1, 0x11: 2}.get(lid, 0)
    except Exception:
        return 0


IDI = idioma()


def t(clave):
    return TEXTOS[clave][IDI]


def recurso(nombre):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre)


def carpeta_defecto():
    return os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Programs", NOMBRE)


def carpeta_especial(nombre):
    """Escritorio / Menu Inicio reales del usuario (pueden estar en OneDrive o en otro idioma)."""
    ids = {"escritorio": 0x0010, "programas": 0x0002}
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, ids[nombre], None, 0, buf)
    return buf.value


def crear_acceso(lnk, destino, carpeta, descripcion, args=""):
    """Acceso directo .lnk con el objeto WScript.Shell de Windows (sin dependencias)."""
    lnk, destino, carpeta = (os.path.normpath(p) for p in (lnk, destino, carpeta))
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    ps = ("$ErrorActionPreference='Stop';$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:MZ_LNK);"
          "$s.TargetPath=$env:MZ_DEST;$s.WorkingDirectory=$env:MZ_DIR;"
          "if($env:MZ_ARGS){$s.Arguments=$env:MZ_ARGS};"
          "$s.IconLocation=$env:MZ_DEST+',0';$s.Description=$env:MZ_DESC;$s.Save()")
    env = dict(os.environ, MZ_LNK=lnk, MZ_DEST=destino, MZ_DIR=carpeta, MZ_ARGS=args or "", MZ_DESC=descripcion)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                       capture_output=True, text=True, creationflags=0x08000000, timeout=60)
    if r.returncode != 0 or not os.path.exists(lnk):
        raise OSError(f"shortcut: {(r.stderr or r.stdout).strip()[:200]}")


def cerrar_app():
    subprocess.run(["taskkill", "/F", "/IM", EXE], capture_output=True, creationflags=0x08000000)


def instalado_en():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_DESINST) as k:
            return winreg.QueryValueEx(k, "InstallLocation")[0]
    except OSError:
        return None


def lnk_escritorio():
    return os.path.join(carpeta_especial("escritorio"), NOMBRE + ".lnk")


def lnk_menu():
    return os.path.join(carpeta_especial("programas"), NOMBRE + ".lnk")


def arranca_con_windows():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN) as k:
            winreg.QueryValueEx(k, NOMBRE)
            return True
    except OSError:
        return False


def instalar(destino, escritorio, inicio_windows):
    import winreg
    os.makedirs(destino, exist_ok=True)
    cerrar_app()                                     # actualizar: el exe no puede estar en uso
    exe = os.path.join(destino, EXE)
    for _ in range(20):                              # Windows tarda un poco en soltar el archivo
        try:
            shutil.copy2(recurso(EXE), exe)
            break
        except PermissionError:
            threading.Event().wait(0.25)
    else:
        shutil.copy2(recurso(EXE), exe)
    desinst = os.path.join(destino, DESINSTALADOR)
    if getattr(sys, "frozen", False) and os.path.abspath(sys.executable) != os.path.abspath(desinst):
        shutil.copy2(sys.executable, desinst)
    crear_acceso(lnk_menu(), exe, destino, t("sub"))
    if escritorio:
        crear_acceso(lnk_escritorio(), exe, destino, t("sub"))
    elif os.path.exists(lnk_escritorio()):
        os.remove(lnk_escritorio())
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
        if inicio_windows:
            winreg.SetValueEx(k, NOMBRE, 0, winreg.REG_SZ, f'"{exe}" --bandeja')
        else:
            try:
                winreg.DeleteValue(k, NOMBRE)
            except FileNotFoundError:
                pass
    tam = sum(os.path.getsize(os.path.join(destino, f)) for f in os.listdir(destino)) // 1024
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLAVE_DESINST) as k:
        for nombre, valor in (("DisplayName", NOMBRE), ("DisplayVersion", VERSION), ("Publisher", NOMBRE),
                              ("DisplayIcon", exe), ("InstallLocation", destino),
                              ("UninstallString", f'"{desinst}" --desinstalar'),
                              ("URLInfoAbout", "https://github.com/Mirezepam/mirezepam-3ds")):
            winreg.SetValueEx(k, nombre, 0, winreg.REG_SZ, valor)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, tam)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    return exe


def desinstalar():
    import winreg
    if not messagebox.askyesno(NOMBRE, t("desinst_q")):
        return
    cerrar_app()
    destino = instalado_en() or os.path.dirname(os.path.abspath(sys.executable))
    for lnk in (lnk_escritorio(), lnk_menu()):
        try:
            os.remove(lnk)
        except OSError:
            pass
    for clave, valor in ((CLAVE_RUN, NOMBRE),):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, valor)
        except OSError:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CLAVE_DESINST)
    except OSError:
        pass
    messagebox.showinfo(NOMBRE, t("desinst_ok"))
    # este mismo Uninstall.exe esta en la carpeta: se borra cuando el proceso termine
    if os.path.basename(destino).lower() == NOMBRE.lower() and os.path.isdir(destino):
        subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 3 >nul & rmdir /s /q "{destino}"',
                         creationflags=0x08000000, close_fds=True)


# ------------------------------------------------------------------ ventana ----
class Asistente:
    W, H = 560, 470

    def __init__(self, auto=False):
        self.auto = auto                                  # --actualizar: lo lanza la app, sin preguntar nada
        self.root = tk.Tk()
        self.root.title(t("titulo"))
        self.root.resizable(False, False)
        self.root.configure(bg=CELESTE2)
        try:
            self.root.iconbitmap(recurso("mirezepam.ico"))
        except tk.TclError:
            pass
        for f in ("PixelifySans.ttf",):
            if os.path.exists(recurso(f)):
                ctypes.windll.gdi32.AddFontResourceExW(recurso(f), 0x10, 0)
        self.f_titulo = ("Pixelify Sans", -34)
        self.f_texto = ("Pixelify Sans", -17)
        self.f_peq = ("Pixelify Sans", -14)
        self.previo = instalado_en()
        self.destino = tk.StringVar(value=self.previo or carpeta_defecto())
        self.op = {"escritorio": True, "inicio": False, "abrir": True}
        if self.previo:
            self.op["escritorio"] = os.path.exists(lnk_escritorio())
            self.op["inicio"] = arranca_con_windows()
        self.cv = tk.Canvas(self.root, width=self.W, height=self.H, bg=CELESTE2, highlightthickness=0)
        self.cv.pack()
        self.estado = "opciones"
        self.dibujar()
        x = (self.root.winfo_screenwidth() - self.W) // 2
        y = (self.root.winfo_screenheight() - self.H) // 3
        self.root.geometry(f"+{x}+{y}")
        if self.auto:
            self.root.after(400, self.instalar)

    # ---- piezas
    def pildora(self, x, y, w, h, fondo, borde=MARINO, tag=None, parte=None, fondo2=None):
        r = h / 2
        cv = self.cv
        for (xx, yy, ww, hh, c) in ((x, y, w, h, borde), (x + 3, y + 3, w - 6, h - 6, fondo)):
            rr = hh / 2
            cv.create_oval(xx, yy, xx + hh, yy + hh, fill=c, outline=c, tags=tag)
            cv.create_oval(xx + ww - hh, yy, xx + ww, yy + hh, fill=c, outline=c, tags=tag)
            cv.create_rectangle(xx + rr, yy, xx + ww - rr, yy + hh, fill=c, outline=c, tags=tag)
        if fondo2 and parte:
            cv.create_rectangle(x + parte, y + 3, x + w - r, y + h - 3, fill=fondo2, outline=fondo2, tags=tag)
            cv.create_oval(x + w - h + 3, y + 3, x + w - 3, y + h - 3, fill=fondo2, outline=fondo2, tags=tag)
            cv.create_rectangle(x + parte - 1, y, x + parte + 2, y + h, fill=borde, outline=borde, tags=tag)

    def boton(self, x, y, w, h, texto, fn, fondo=AZUL, tinta=BLANCO, borde=MARINO):
        tag = f"b{x}_{y}"
        self.pildora(x, y, w, h, fondo, borde, tag)
        self.cv.create_text(x + w / 2, y + h / 2, text=texto, fill=tinta, font=self.f_texto, tags=tag)
        self.cv.tag_bind(tag, "<Button-1>", lambda e: fn())
        self.cv.tag_bind(tag, "<Enter>", lambda e: self.cv.config(cursor="hand2"))
        self.cv.tag_bind(tag, "<Leave>", lambda e: self.cv.config(cursor=""))

    def casilla(self, y, clave):
        on = self.op[clave]
        tag = f"c_{clave}"
        self.pildora(self.W - 104, y - 2, 62, 30, BLANCO if on else GRIS_CLARO, MARINO, tag, 31,
                     AZUL if on else BLANCO)
        self.cv.create_text(48, y + 13, text=t(clave), anchor="w", fill=TINTA, font=self.f_texto, tags=tag)

        def cambiar():
            self.op[clave] = not self.op[clave]
            self.dibujar()
        self.cv.tag_bind(tag, "<Button-1>", lambda e: cambiar())

    def pastilla(self, x, y, e):
        col = {"O": MARINO, "A": CIELO, "W": BLANCO}
        for j, fila in enumerate(PASTILLA):
            for i, c in enumerate(fila):
                if c != ".":
                    self.cv.create_rectangle(x + i * e, y + j * e, x + (i + 1) * e, y + (j + 1) * e,
                                             fill=col[c], outline=col[c])

    def cabecera(self):
        cv = self.cv
        for i in range(0, self.W, 16):
            cv.create_rectangle(i, 0, i + 16, 10, fill=AZUL if (i // 16) % 2 == 0 else AZUL_CLARO, width=0)
        cv.create_rectangle(0, 10, self.W, 118, fill=BLANCO, width=0)
        self.pastilla(28, 34, 5)
        cv.create_text(140, 46, text="Mirezepam", anchor="w", fill=MARINO, font=self.f_titulo)
        cv.create_text(142, 84, text=t("sub"), anchor="w", fill=GRIS, font=self.f_peq)
        cv.create_text(self.W - 18, 100, text="v" + VERSION, anchor="e", fill=GRIS_CLARO, font=self.f_peq)

    def tarjeta(self, y, h, titulo):
        self.cv.create_rectangle(24, y, self.W - 24, y + h, fill=BLANCO, outline="#dcebfa", width=2)
        self.cv.create_text(40, y + 16, text=titulo, anchor="w", fill=AZUL, font=self.f_peq)

    # ---- pantallas
    def dibujar(self):
        cv = self.cv
        cv.delete("all")
        self.cabecera()
        if self.estado == "opciones":
            self.tarjeta(134, 84, t("carpeta"))
            ruta = self.destino.get()
            if len(ruta) > 44:
                ruta = "…" + ruta[-43:]
            cv.create_text(40, 186, text=ruta, anchor="w", fill=TINTA, font=self.f_peq)
            self.boton(self.W - 132, 168, 92, 34, t("cambiar"), self.elegir, BLANCO, AZUL_OSC, AZUL_OSC)
            self.tarjeta(232, 136, t("opciones"))
            self.casilla(260, "escritorio")
            self.casilla(296, "inicio")
            self.casilla(332, "abrir")
            cv.create_text(self.W / 2, 388, text=t("nota"), fill=GRIS, font=self.f_peq)
            self.boton(self.W - 228, 412, 200, 44, t("actualizar") if self.previo else t("instalar"),
                       self.instalar, VERDE, BLANCO, "#1e5f3d")
            self.boton(28, 412, 140, 44, t("cancelar"), self.root.destroy, BLANCO, GRIS, GRIS)
        elif self.estado == "instalando":
            cv.create_text(self.W / 2, 280, text=t("instalando"), fill=AZUL, font=self.f_titulo)
        elif self.estado == "listo":
            self.pastilla(self.W / 2 - 60, 160, 6.7)
            cv.create_text(self.W / 2, 270, text=t("listo"), fill=VERDE, font=("Pixelify Sans", -28))
            cv.create_text(self.W / 2, 318, text=t("listo_nota"), fill=GRIS, font=self.f_peq, width=480,
                           justify="center")
            self.boton(self.W / 2 - 100, 400, 200, 44, t("cerrar"), self.root.destroy)
        else:
            cv.create_text(self.W / 2, 240, text=t("error"), fill="#c8424f", font=("Pixelify Sans", -28))
            cv.create_text(self.W / 2, 290, text=self.estado, fill=TINTA, font=self.f_peq, width=480)
            self.boton(self.W / 2 - 100, 400, 200, 44, t("cerrar"), self.root.destroy)

    def elegir(self):
        d = filedialog.askdirectory(initialdir=self.destino.get(), parent=self.root)
        if d:
            d = os.path.normpath(d)
            if os.path.basename(d).lower() != NOMBRE.lower():
                d = os.path.join(d, NOMBRE)            # siempre en su propia carpeta
            self.destino.set(d)
            self.dibujar()

    def instalar(self):
        self.estado = "instalando"
        self.dibujar()

        def trabajo():
            try:
                exe = instalar(self.destino.get(), self.op["escritorio"], self.op["inicio"])
                if self.op["abrir"]:
                    subprocess.Popen([exe], cwd=os.path.dirname(exe), close_fds=True)
                self.estado = "listo"
                if self.auto:
                    self.root.after(2000, self.root.destroy)
            except Exception as e:  # noqa: BLE001 - se le ensena al usuario
                self.estado = f"{type(e).__name__}: {e}"
            self.root.after(0, self.dibujar)
        threading.Thread(target=trabajo, daemon=True).start()


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    if "--desinstalar" in sys.argv:
        r = tk.Tk()
        r.withdraw()
        desinstalar()
        r.destroy()
        return
    Asistente(auto="--actualizar" in sys.argv).root.mainloop()


if __name__ == "__main__":
    main()
