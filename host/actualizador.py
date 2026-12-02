"""Busca versiones nuevas en las releases de GitHub y descarga el instalador.

Solo pregunta por la ultima release publica del proyecto: no envia nada del PC
(ni clave, ni sala, ni nombre). La peticion lleva un User-Agent generico.
"""
import json
import os
import tempfile
import urllib.request

REPO = "Mirezepam/mirezepam-3ds"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGINA = f"https://github.com/{REPO}/releases/latest"
INSTALADOR = "MirezepamSetup.exe"
AGENTE = "Mirezepam-updater"


def _numeros(v):
    """'v0.10.1' -> (0, 10, 1) para comparar bien (0.10 > 0.9)."""
    v = str(v).strip().lstrip("vV")
    partes = []
    for p in v.split("."):
        n = "".join(ch for ch in p if ch.isdigit())
        partes.append(int(n) if n else 0)
    return tuple(partes) or (0,)


def es_mas_nueva(remota, local):
    a, b = _numeros(remota), _numeros(local)
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))


def buscar(version_local, timeout=8):
    """Devuelve {'version', 'url', 'tam', 'notas'} si hay una version mas nueva; None si no (o sin red)."""
    req = urllib.request.Request(API, headers={"User-Agent": AGENTE, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        datos = json.loads(r.read().decode("utf-8"))
    if datos.get("draft") or datos.get("prerelease"):
        return None
    version = str(datos.get("tag_name", "")).lstrip("vV")
    if not version or not es_mas_nueva(version, version_local):
        return None
    for a in datos.get("assets", []):
        if a.get("name") == INSTALADOR:
            url = a.get("browser_download_url", "")
            if url.startswith(f"https://github.com/{REPO}/releases/download/"):
                return {"version": version, "url": url, "tam": int(a.get("size") or 0),
                        "notas": str(datos.get("body") or "")}
    return None


def descargar(info, progreso=None):
    """Baja el instalador a %TEMP% y devuelve su ruta. progreso(fraccion 0..1)."""
    destino = os.path.join(tempfile.gettempdir(), f"MirezepamSetup_v{info['version']}.exe")
    parcial = destino + ".part"
    req = urllib.request.Request(info["url"], headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=30) as r, open(parcial, "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("tam") or 0)
        hecho = 0
        while True:
            trozo = r.read(256 * 1024)
            if not trozo:
                break
            f.write(trozo)
            hecho += len(trozo)
            if progreso and total:
                progreso(min(1.0, hecho / total))
    with open(parcial, "rb") as f:
        cabeza = f.read(2)
    tam = os.path.getsize(parcial)
    if cabeza != b"MZ" or tam < 1_000_000 or (info.get("tam") and tam != info["tam"]):
        os.remove(parcial)
        raise IOError("download incomplete")
    if os.path.exists(destino):
        os.remove(destino)
    os.replace(parcial, destino)
    return destino
