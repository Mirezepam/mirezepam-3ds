<p align="center">
  <img src="docs/img/banner.png" alt="Mirezepam — remote desktop for the Old 3DS" width="100%">
</p>

<p align="center">
  <b>Use your Windows PC from an Old 3DS.</b><br>
  A lightweight alternative to Moonlight + Sunshine for 3DS models that don't have the New 3DS video decoder.
</p>

<p align="center">
  <a href="https://github.com/Mirezepam/mirezepam-3ds/releases/latest"><img alt="Download" src="https://img.shields.io/badge/download-latest%20release-1e5aa8?style=for-the-badge"></a>
  <img alt="Made for Old 3DS" src="https://img.shields.io/badge/made%20for-Old%203DS%20%2F%202DS-0b2a57?style=for-the-badge">
  <img alt="Windows" src="https://img.shields.io/badge/PC-Windows%2010%20%2F%2011-3d8bd9?style=for-the-badge">
</p>

> 🎮 **Have an original Nintendo DS, DS Lite or DSi XL?** Use **[Mirezepam Lite](https://github.com/Mirezepam/mirezepam-lite-stream-your-PC-to-your-DS-Lite-XL)**: a smaller version for the DS that works with this same PC app (v0.8 or newer), on your home Wi-Fi.

<p align="center">
  <a href="#-download">Download</a> ·
  <a href="#-install">Install</a> ·
  <a href="#-first-connection">First connection</a> ·
  <a href="#-how-to-use-it">How to use it</a> ·
  <a href="#-playing-away-from-home">Away from home</a> ·
  <a href="#-troubleshooting">Troubleshooting</a>
</p>

---

## 💊 Why Mirezepam?

[Moonlight-N3DS](https://github.com/zoeyjodon/moonlight-N3DS) works great on a **New** 3DS because it uses the New 3DS hardware H.264 video decoder. The original **3DS, 3DS XL and 2DS** don't have that chip. On those models the decoder has to be turned off and the frame rate drops a lot (people report around 5 fps), so it isn't really usable.

**Mirezepam is built the other way around: for the Old 3DS first.**

- It doesn't stream full-screen video. Only the **rectangles of the screen that changed** travel, as small JPEGs that the 3DS decodes straight into its screen memory. A still desktop costs zero traffic.
- The **bottom screen is a local touch panel** (trackpad, keyboard, shortcuts), so the console never has to decode two screens of video.
- The **3DS draws the mouse cursor itself**, so moving the mouse feels instant and costs no video.

<p align="center"><img src="docs/img/comparacion.png" alt="Moonlight on an Old 3DS vs Mirezepam" width="88%"></p>

<p align="center"><img src="docs/img/steam.png" alt="A real PC streamed to the 3DS: Steam with Monster Hunter Wilds" width="80%"></p>

<p align="center"><img src="docs/img/capturas.png" alt="Screenshots: home, before connecting, session with the trackpad panel, PC on both screens" width="100%"></p>

## ✨ Features

- **Three image "doses"** you can switch at any time:
  - **Stable (400 px):** the smoothest option.
  - **HD (800 px):** uses the 3DS wide mode, twice as sharp.
  - **Ultra (800 px):** full color at quality 95, the sharpest. When the 3DS can't keep up, moving parts go lighter for a moment and are refined back to exact Ultra quality as soon as they stop.
- **Choose where the PC shows up:**
  - **Top screen**, with the control panel below.
  - **Bottom screen only:** the top screen isn't even captured, which saves work.
  - **Both screens.**
- **Bottom-screen control panel:**
  - Trackpad (tap = click, double-tap and drag), a scroll wheel, zoom, and left/right click.
  - The 3DS keyboard: type anything, search Windows, or open a web page.
  - Shortcuts: Alt+Tab, copy/paste, undo, volume, Task Manager and more.
- **Gamepad mode:** the 3DS becomes an Xbox controller for your PC games (needs [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases)).
  - **All four shoulder buttons:** L / R = LT / RT, and hold ↓ + L / R = LB / RB.
  - **Right stick on the touch screen**, for moving the camera.
  - **Button remapping** from the PC app.
- **Your own shortcuts:** create them in the PC app (for example `ctrl+shift+t` or `win+d`) and they appear as buttons on the 3DS.
- **Type the key only once.** Save up to 8 PCs. The app connects to your favorite PC by itself when it opens, and finds the PC again by name if your router changes its IP.
- **Home and away:** automatic Wi-Fi discovery at home; UPnP, a tunnel or your own free relay when you're away (works even behind CGNAT).
- **End-to-end encrypted** with ChaCha20-Poly1305.
- **English, Spanish and Japanese:** follows the language of your console and of Windows.

---

## 📥 Download

Everything is on the **[latest release page](https://github.com/Mirezepam/mirezepam-3ds/releases/latest)**:

| File | Where it goes | Direct link |
|---|---|---|
| **`MirezepamSetup.exe`** | Your Windows PC. The installer for the PC app, which is the **server**. | [MirezepamSetup.exe](https://github.com/Mirezepam/mirezepam-3ds/releases/latest/download/MirezepamSetup.exe) |
| **`mirezepam.cia`** | Your 3DS. Install it with FBI and it shows up on the HOME Menu. **Recommended.** | [mirezepam.cia](https://github.com/Mirezepam/mirezepam-3ds/releases/latest/download/mirezepam.cia) |
| `mirezepam.3dsx` | Your 3DS, if you prefer the Homebrew Launcher. | [mirezepam.3dsx](https://github.com/Mirezepam/mirezepam-3ds/releases/latest/download/mirezepam.3dsx) |

### What you need

- **A 3DS with custom firmware (Luma3DS).** Any model works: Old 3DS, 3DS XL, 2DS, New 3DS or New 2DS XL. If yours isn't modded yet, follow the official guide at **[3ds.hacks.guide](https://3ds.hacks.guide/)**. That guide also installs **FBI**, which you'll use below.
- **A Windows 10 or 11 PC** on the same Wi-Fi network as the 3DS. To play from outside your home, see [Playing away from home](#-playing-away-from-home).
- *Optional:* **[ViGEmBus](https://github.com/nefarius/ViGEmBus/releases)** on the PC, if you want to use the 3DS as an Xbox controller. Mouse and keyboard work without it.

---

## 🛠 Install

### On the PC

1. Download **`MirezepamSetup.exe`** and double-click it.
   - If Windows shows **"Windows protected your PC"**, click **More info → Run anyway**. The installer isn't code-signed; this warning is normal for small open-source apps.
2. Choose your options:
   - **Install folder:** by default `%LOCALAPPDATA%\Programs\Mirezepam`. No admin rights are needed.
   - **Create a desktop shortcut:** on by default; turn it off if you don't want one.
   - **Start with Windows (in the tray):** keeps the server ready all the time.
   - **Open Mirezepam when done.**
3. Click **Install**. Mirezepam is now in the **Start menu**, and on your desktop if you chose the shortcut.
4. The first time the app opens, the **Windows Firewall** asks for permission: allow it on **private networks**. Without this, the 3DS can't find your PC.
5. A blue and white window opens, and the server **turns on by itself**. Under **KEY FOR THE 3DS** you'll see a key like `k7qm-2xpd-9hwa`. Keep the window open, or let it sit in the system tray.

> **Updating:** from v0.7 on, the PC app checks GitHub when it opens and asks **"Update available — Update?"**. Click **Update**: it downloads the new installer, closes, updates itself and reopens, keeping your key and settings, so your 3DS doesn't need to type the key again. You can turn the check off in **Advanced settings… → General**, or check by hand in **About → Check for updates**. The check only asks GitHub for the latest release; it sends nothing about your PC. You can also just run a newer `MirezepamSetup.exe` yourself.
>
> **Uninstalling:** go to *Windows Settings → Apps → Installed apps → Mirezepam → Uninstall*. Your key and settings stay in `%APPDATA%\Mirezepam`; delete that folder to remove them too.

### On the 3DS (CIA, recommended)

1. Turn off the 3DS and put its **SD card** in your PC.
2. Copy **`mirezepam.cia`** to the SD card, for example into a folder called `cias`.
3. Put the SD card back in the 3DS and turn it on.
4. Open **FBI**, then go to **SD → cias → mirezepam.cia → Install and delete CIA**.
5. Press HOME. **Mirezepam** (the blue pill icon) is now on your HOME Menu.

### On the 3DS (3DSX, alternative)

Copy **`mirezepam.3dsx`** to the **`/3ds/`** folder of the SD card, then open it from the **Homebrew Launcher**.

---

## 🔌 First connection

1. Make sure the PC app is open and shows **On · port 47900** under **SERVER**.
2. On the 3DS, open **Mirezepam** and tap **Add PC**.
3. Tap **Search my Wi-Fi**. Your PC appears by name. If you have several PCs, pick one.
4. The 3DS keyboard opens: type the **key** shown on the PC. Dashes, spaces and capital letters don't matter.
5. Done. You're back on the **Home** screen with your PC saved. Tap the big **Connect** pill.
6. The **Before connecting** screen lets you choose:
   - the **image dose** (Stable, HD or Ultra);
   - **where the PC appears** (top, bottom or both);
   - whether the buttons act as a **mouse** or a **gamepad**;
   - the starting **zoom**.

   Tap **Connect now**.

From now on, opening Mirezepam **connects to your ★ PC by itself** after a 3-second countdown. Press any button to cancel it.

> If **Search my Wi-Fi** doesn't find your PC, use **Add PC → Type the IP** and enter the IP shown by `ipconfig` on the PC (for example `192.168.1.20`).

---

## 🎮 How to use it

### The bottom-screen panel

| Page | What's on it |
|---|---|
| **Mouse** (main page) | **Trackpad:** tap = left click; double-tap and hold to drag. The strip on the right is the **scroll wheel**. **Z+ / Z−** zoom the top screen and **Esc** is Escape. **Type** opens the 3DS keyboard; it has a **+ Enter** button to send Enter too. **Search** types into the Windows search. **Enter**, **Bksp**, **Copy**, **Paste**, and the two half-painted pills are **left and right click**. |
| **More** | Tab, Alt+Tab, Undo, Del, Select all, Save, F5, Alt+F4, Win, Go to web, Page Up/Down, Volume −/+, Mute, Play, Task Manager, Show desktop, and **★ Mine ›**: your own shortcuts (see below). |
| **Setup ›** | Zoom, Mouse/Gamepad mode, Triggers, Monitor (for several screens), Quality −/+, Auto quality, Refresh, **Image** (Stable → HD → Ultra), Trackpad speed, **Both** (PC on both screens), **PC below** (PC on the bottom screen only), **Exit**. |

**Trackpad | Stick:** the switch at the top of the trackpad changes what the touch screen does.
- **Trackpad:** moves the mouse.
- **Stick:** the touch screen becomes the **right joystick**, so you can move the camera in games. Put your finger down anywhere and drag; where you touched is the center. Let go and the stick goes back to the middle.

In gamepad mode the panel starts in **Stick**, so you don't mix mouse and gamepad by accident.

When the PC is shown on the bottom screen, **touch it directly** to click where you touch. The small **‹ Panel** pill in the corner brings the panel back.

### Buttons

| Button | Mouse mode | Gamepad mode |
|---|---|---|
| Circle Pad | move the pointer | left stick |
| A / B | left / right click | A / B (Xbox or Nintendo layout, in Settings) |
| X / Y | Enter / Backspace | X / Y |
| D-Pad | arrow keys | D-Pad |
| L / R | scroll up / down | **LT / RT** triggers (or LB / RB if **L/R as triggers** is off) |
| START | Windows key | Start |
| SELECT (tap) | Esc | Back |
| **Hold D-Pad ↓ + L / R** | — | **LB / RB** bumpers (the other pair) |
| C-Stick, ZL / ZR (New 3DS) | scroll; ZL = Esc | right stick, the other pair (LB / RB) |

### All four shoulder buttons on an Old 3DS

An Xbox controller has four shoulder buttons (LB, RB, LT, RT), but the Old 3DS only has L and R. In gamepad mode:

- **L / R** = the triggers **LT / RT**, which is what most games use.
- **Hold ↓ on the D-Pad + L / R** = the bumpers **LB / RB**.
- **Tapping ↓**, or **holding it** without touching L/R, still works as a normal **Down** in the game.
- Each button keeps what it was when you pressed it. If you're holding LT and then press ↓, LT isn't released halfway through an action.

Prefer it the other way round (L/R = bumpers, ↓ + L/R = triggers)? Turn off **L/R as triggers** in *Settings → Input*, or press **SELECT + Y** during a session. On a New 3DS, ZL / ZR give you the other pair directly.

### SELECT shortcuts (hold SELECT and press…)

| Shortcut | Action |
|---|---|
| **SELECT + A** | switch between the panel and the PC on the bottom screen |
| **SELECT + X** | open the 3DS keyboard |
| **SELECT + R** | zoom |
| **SELECT + L** | mouse ↔ gamepad mode |
| **SELECT + Y** | L/R as bumpers ↔ triggers |
| **SELECT + ↑ / ↓** | quality up / down |
| **SELECT + ← / →** | next monitor |
| **SELECT + B** | refresh the image |
| **SELECT + START** | disconnect |

### Button mapping (PC app)

In the PC app, open **Advanced settings… → Mapping** to change what each 3DS button does in gamepad mode.
- **What you can remap:** A, B, X, Y, the D-Pad, START, SELECT, **L and R**.
- **What you can assign:** any Xbox button, including **L3 / R3**, **Guide**, the **LT / RT** triggers, or *none*.
- **How:** use − / + to pick a button. Changed buttons turn blue, and **Reset mapping** brings back the defaults.
- **When it applies:** right away, even during a session.

L and R start on **automatic** (`LT · ↓LB` / `RT · ↓RB`): the trigger behavior described above. Give L or R a fixed button (for example L → LB) and it always sends that button, with no Shift. If you remap ↓, holding it still works as the Shift for LB / RB while L / R are on automatic.

### Your own shortcuts (PC app → 3DS)

In **Advanced settings… → Shortcuts**, create up to **8 shortcuts**.
- **No typing needed:** turn on the keys to hold (**Ctrl**, **Shift**, **Alt**, **Win**) and pick the last key with **− / +**, or click its name for a list (letters, numbers, F1–F12, Tab, Enter, arrows, volume…). For example Ctrl + Shift + **T**, or Win + **D**.
- **Name:** optional. If you leave it empty, the combination is used as the name (`Ctrl+Shift+T`).
- **On the 3DS:** they show up as soon as you **Save**, under **More › ★ Mine**. Tap one and the PC presses those keys.

In `config.json` shortcuts are stored as text (`ctrl+shift+t`), and `f13`–`f24` also work there.

### Which image dose should I use?

| Dose | Best for | Notes |
|---|---|---|
| **Stable · 400 px** | browsing, menus, a weak Wi-Fi signal | the smoothest |
| **HD · 800 px** | reading text, everyday use | twice as sharp; capped at 20 fps on an Old 3DS so the controls stay responsive |
| **Ultra · 800 px** | reading small text, mostly still screens | the sharpest; heavy when the whole screen moves |

Not available on the **Old 2DS**, which has no 800 px mode: HD and Ultra.

### Settings on the 3DS

**Settings** has four tabs; switch between them with **L / R**:
- **General:** language, connect on open, countdown, ask before connecting, find the PC if its IP changes.
- **Image:** dose, max quality, max FPS, auto quality, starting zoom.
- **Input:** mouse or gamepad, A/B layout, L/R as triggers, trackpad speed, where the PC appears.
- **Network:** port, retries, timeout, reset.

### Settings on the PC

The main window shows the key, whether a 3DS is connected (fps, latency, quality) and a **Disconnect 3DS** button. **Advanced settings…** has:
- **General:** language, start in the tray, check for updates when it opens.
- **Image:** max quality, max FPS, sharpen text, show the mouse pointer, monitor.
- **Controls:** the virtual Xbox gamepad.
- **Mapping:** remap the 3DS buttons in gamepad mode.
- **Shortcuts:** your own shortcuts for the 3DS panel.
- **Network:** port, UPnP, tunnel, relay.
- **Security:** make a new key (every 3DS then types the new one).

---

## 🌍 Playing away from home

In the PC app, open **WHERE THE 3DS FINDS YOU → From the internet** and choose a mode. The app shows exactly what to type on the 3DS. On the 3DS, add the PC with **Add PC → Over the internet**.

| Mode | How it works | Use it when |
|---|---|---|
| **Router** (UPnP) | The app opens a port on your router by itself. | Your internet provider gives you a public IP. The app tells you if you're behind **CGNAT**, in which case this mode won't work. |
| **Tunnel** | The PC connects out to a [bore](https://github.com/ekzhang/bore) server and gets a fixed `server:port` address. | You can't or don't want to open ports. The public `bore.pub` server is free but not always online; you can also run your own. |
| **Relay** | The PC and the 3DS both connect out to your own tiny relay server. | **Always works**, CGNAT included. |

### Free relay in 5 minutes

You can run the relay on Oracle Cloud Free Tier or any small Linux VPS:
1. Copy the [`relay/`](relay) folder to the server and run `sh instalar_relay.sh`. It installs a small service with no dependencies.
2. Open **TCP port 47901** in the server's firewall or security list.
3. In the PC app, choose **Relay** and type the server's IP. The app shows a **room** name.
4. On the 3DS, go to **Add PC → Over the internet** and enter the server IP, port **47901** and that **room**.

Everything is encrypted end to end with your key, so the relay or tunnel can't see your screen or your input.

---

## 🩺 Troubleshooting

<details>
<summary><b>"Search my Wi-Fi" doesn't find my PC</b></summary>

- Is the PC app open and showing **On · port …** under **SERVER**?
- Are the 3DS and the PC on the **same network**? Guest Wi-Fi networks often block devices from seeing each other.
- Did you allow the app in the **Windows Firewall** on private networks? If you clicked "Cancel", open *Windows Security → Firewall → Allow an app through firewall* and tick Mirezepam.
- Make sure Windows treats your network as **Private**, not Public.
- As a last resort, use **Add PC → Type the IP**.
</details>

<details>
<summary><b>"Wrong key"</b></summary>

Check the key shown in the PC window. Only letters and numbers count, and you can fix the saved key by adding the PC again. If you pressed **New key** on the PC, every 3DS has to type the new one.
</details>

<details>
<summary><b>It's slow or choppy</b></summary>

- Try the **Stable** dose, or turn on **Auto quality**.
- Stay close to the router. The 3DS has 2.4 GHz Wi-Fi only, so a 2.4 GHz network that isn't crowded helps a lot.
- Videos and games that move the whole screen are the heaviest case; menus, text and the desktop are where Mirezepam shines.
- **Zoom** (Z+) shows a smaller part of the screen in more detail.
</details>

<details>
<summary><b>The 3DS buttons don't work as a gamepad</b></summary>

Install **[ViGEmBus](https://github.com/nefarius/ViGEmBus/releases)** on the PC and restart Mirezepam. The PC app shows *"ViGEmBus installed and working"* in Advanced settings → Controls.
</details>

<details>
<summary><b>My antivirus flags the installer or Mirezepam.exe</b></summary>

The PC app and its installer are Python programs packed with PyInstaller, which some antivirus tools flag by mistake. You can read the full source in [`host/`](host) and build both yourself with `host\hacer_instalador.bat`.
</details>

<details>
<summary><b>The PC's IP changed and the 3DS can't connect</b></summary>

Leave **Find PC if IP changes** on, in Settings → General. The 3DS searches for the PC by its name and updates the address by itself.
</details>

---

## 📊 Status

| Console | Status |
|---|---|
| **Old 3DS / 3DS XL** | target platform |
| **Old 2DS** | works without HD/Ultra (no 800 px mode) |
| **New 3DS / New 2DS XL** | works and runs faster |

Tested end to end in the **Azahar** emulator and with a test client on Windows; **not yet tested on a real Old 3DS**. Real-hardware reports are very welcome: please [open an issue](https://github.com/Mirezepam/mirezepam-3ds/issues) with your model, your Wi-Fi setup and what you saw.

## 🧪 Building from source

- **3DS app:**
  1. Install [devkitPro](https://devkitpro.org/wiki/Getting_Started) with 3DS support, then run `pacman -S 3ds-libjpeg-turbo`.
  2. Run `powershell -File cliente3ds\hacer_cia.ps1`. It builds both the `.3dsx` and the `.cia`; packaging the `.cia` needs `makerom` and `bannertool`.
- **PC app:** run `host\hacer_instalador.bat` to build `dist\Mirezepam.exe` and the installer `dist\MirezepamSetup.exe` with Python 3 and PyInstaller. You can also run the server directly with `python host\mirezepam_host.py`.
- **Artwork:** run `python herramientas\generar_marca.py capturas` to regenerate everything in `docs/img`.

Folder and code names are in Spanish (`cliente3ds` = 3DS client, `host` = PC server, `herramientas` = tools); the app itself speaks English, Spanish and Japanese.

## 🙏 Credits

[libctru](https://github.com/devkitPro/libctru) · [libjpeg-turbo](https://libjpeg-turbo.org/) · [Monocypher](https://monocypher.org/) · [Pillow](https://python-pillow.org/) · [mss](https://github.com/BoboTiG/python-mss) · [vgamepad](https://github.com/yannbouteiller/vgamepad) / [ViGEmBus](https://github.com/nefarius/ViGEmBus) · [pystray](https://github.com/moses-palmer/pystray). Fonts: [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) and [DotGothic16](https://fonts.google.com/specimen/DotGothic16) (SIL Open Font License).

<sub>Not affiliated with Nintendo, Moonlight or Sunshine. "Nintendo 3DS" is a trademark of Nintendo. Monster Hunter Wilds and Steam are trademarks of their owners and appear only in a screenshot of a real PC.</sub>
