<p align="center">
  <img src="docs/img/banner.png" alt="Mirezepam — remote desktop for the Old 3DS" width="100%">
</p>

<p align="center">
  <b>Use your Windows PC from an Old 3DS.</b><br>
  A lightweight alternative to Moonlight + Sunshine for consoles that don't have the New 3DS video decoder.
</p>

<p align="center">
  <a href="https://github.com/Mirezepam/mirezepam-3ds/releases/latest"><img alt="Download" src="https://img.shields.io/badge/download-.cia%20%2B%20.exe-1e5aa8?style=for-the-badge"></a>
  <img alt="Old 3DS" src="https://img.shields.io/badge/made%20for-Old%203DS%20%2F%202DS-0b2a57?style=for-the-badge">
  <img alt="Windows" src="https://img.shields.io/badge/PC-Windows-3d8bd9?style=for-the-badge">
  <a href="README.es.md"><img alt="Español" src="https://img.shields.io/badge/leer%20en-espa%C3%B1ol-8ec1f2?style=for-the-badge"></a>
</p>

---

## Why?

[Moonlight-N3DS](https://github.com/zoeyjodon/moonlight-N3DS) is great on a **New** 3DS. It relies on the New 3DS hardware H.264 decoder. The original 3DS, 3DS XL and 2DS don't have that chip, so the decoder has to be turned off and the frame rate drops a lot. People report around 5 fps, which isn't really usable.

**Mirezepam is built the other way around: for the Old 3DS first.** It doesn't push a full video stream. It sends only the parts of the screen that changed, as small JPEGs that the 3DS decodes straight into its screen memory. The bottom screen is a local touch panel, so the console never has to decode two screens of video.

<p align="center"><img src="docs/img/comparacion.png" alt="Moonlight on Old 3DS vs Mirezepam" width="88%"></p>

<p align="center"><img src="docs/img/steam.png" alt="A real PC streamed to the 3DS: Steam with Monster Hunter Wilds" width="80%"></p>

<p align="center"><img src="docs/img/capturas.png" alt="Screenshots: home, before connecting, session with the trackpad panel, PC on both screens" width="100%"></p>

## Features

- **Made for the Old 3DS.** Everything is tuned for a 268 MHz ARM11. Only the rectangles that changed travel, so a still desktop costs zero traffic. The 3DS draws the mouse cursor itself, so moving it doesn't resend video. The whole UI is drawn in software and fits in about 400 KB.
- **Three image "doses":**
  - **Stable 400 px:** smooth.
  - **HD 800 px:** uses the 3DS wide mode, twice as sharp.
  - **Ultra:** HD with full color, quality 95. If the 3DS falls behind, moving parts go lighter for a moment and are refined back to exact Ultra once they stop.
- **Choose where the PC shows up:** the top screen with a control panel below, the **bottom screen only** (the top one isn't even captured), or **both**.
- **The bottom screen is a control panel:** trackpad (tap = click, double-tap and drag), scroll wheel, zoom, left and right click, the 3DS keyboard (type, search Windows, open a web page) and shortcuts (Alt+Tab, Ctrl+C/V, volume, Task Manager...).
- **Or use it as a gamepad:** the 3DS buttons become an Xbox controller (ViGEmBus).
- **Type the key once.** Save up to 8 PCs; the app connects by itself when it opens. If your router changes the PC's IP, it finds the PC again by name.
- **Home and away:**
  - **Home:** Wi-Fi discovery, no setup.
  - **Away:** UPnP, a [bore](https://github.com/ekzhang/bore) tunnel, or your own tiny relay. The relay works even behind CGNAT.
- **End-to-end encrypted** (ChaCha20-Poly1305). A relay or tunnel can't see anything.
- **English, Español, 日本語:** follows the console's (and Windows') language.

## Quick start

1. **PC:** download `Mirezepam.exe` from [Releases](https://github.com/Mirezepam/mirezepam-3ds/releases/latest) and open it. That's the server: it starts by itself and shows a key like `k7qm-2xpd-9hwa`. Allow it on **private networks** when Windows asks.
2. **3DS:** install `mirezepam.cia` with **FBI**, or copy `mirezepam.3dsx` to `sd:/3ds/`.
3. On the 3DS, go to **Add PC → Search my Wi-Fi**, pick your PC and type the key. Done.

From then on, opening the app connects to your ★ PC after a 3-second countdown.

> Want the 3DS buttons to act as an Xbox controller? Install [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases) on the PC. Mouse and keyboard work without it.

## Playing from anywhere

In the PC app, open **From the internet** and pick a mode. The app tells you exactly what to type on the 3DS.

| Mode | How | When |
|---|---|---|
| **Router (UPnP)** | The app opens the port by itself. | Your ISP gives you a public IP. The app warns you if you're behind CGNAT. |
| **Tunnel** | The PC connects out to a bore server and gets a fixed `server:port`. | No port forwarding needed. |
| **Relay** | The PC and the 3DS both connect out to your relay. | **Always works**, CGNAT included. |

**Free relay (Oracle Cloud Free Tier or any small VPS):** copy `relay/` to the server, run `sh instalar_relay.sh` and open TCP 47901. Then choose **Relay** in the PC app.

## Status

Tested end to end in the **Azahar** emulator and with a test client on Windows; **not yet on a real Old 3DS**. Real-hardware reports are very welcome: please open an issue with your model and what you saw.

| | |
|---|---|
| Old 3DS / 3DS XL | target platform |
| Old 2DS | works, but without HD (no 800 px mode on that model) |
| New 3DS / 2DS XL | works and runs faster |
| PC | Windows 10/11 |

## Building

- **3DS:** devkitPro, plus `pacman -S 3ds-libjpeg-turbo`. Then run `powershell -File cliente3ds\hacer_cia.ps1`, which builds both the `.3dsx` and the `.cia`.
- **PC:** run `host\hacer_exe.bat` to build `dist\Mirezepam.exe` (Python 3 + PyInstaller). You can also run `python host\mirezepam_host.py` directly.
- **Artwork:** run `python herramientas\generar_marca.py capturas` to regenerate everything in `docs/img`.

The code and comments are in Spanish; the app itself is in English, Spanish and Japanese.

## Credits

[libctru](https://github.com/devkitPro/libctru) · [libjpeg-turbo](https://libjpeg-turbo.org/) · [Monocypher](https://monocypher.org/) · [Pillow](https://python-pillow.org/) · [mss](https://github.com/BoboTiG/python-mss) · [vgamepad](https://github.com/yannbouteiller/vgamepad). Fonts: Pixelify Sans and DotGothic16 (SIL Open Font License).

*Not affiliated with Nintendo, Moonlight or Sunshine. "Nintendo 3DS" is a trademark of Nintendo.*
