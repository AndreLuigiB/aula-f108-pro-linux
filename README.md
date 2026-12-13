# AULA F108 Pro on Linux — RGB, per-key colors, animations and screen

**[Leia em português](README.pt-BR.md)**

A Linux desktop app (GTK 4, Python) to control the **AULA F108 Pro** keyboard **without the vendor software, without Windows and
without root**:

- all 19 built-in effects, with color, brightness, speed and direction;
- per-key colors saved on the keyboard, with rainbow and gradient presets;
- real-time animations computed on the PC: ambient, **reactive** (light follows the keys you press), **music** (reacts to whatever
  is playing), **screen mirroring** (ambilight) and **your own animations** made in a built-in editor;
- images, GIFs and videos on the keyboard's 240×135 screen, and clock sync;
- Windows-key lock and a sleep timer.

Supported hardware: **AULA F108 Pro** with the LCD screen, wired (USB `0c45:800a`). The 2.4 GHz dongle (`05ac:024f`) works for
the built-in effects only. This is **not** the "V2" model with a 7×7 dot-matrix display (USB `38a6:2739`); for that one see
[ViktorGozhiy/aula-f108-pro-v2](https://github.com/ViktorGozhiy/aula-f108-pro-v2).

The protocol was reverse engineered from USB captures of the official Windows software, building on
[parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT). Details: [docs/PROTOCOL.md](docs/PROTOCOL.md).

The interface is in **English** and **Brazilian Portuguese**: it follows the system language (English when there is no translation
for it) and the 🌐 menu in the tab bar switches it.

---

## Contents
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Installation](#installation)
- [Using the app](#using-the-app)
- [Lamp sync](#lamp-sync)
- [Command line and library](#command-line-and-library)
- [Where settings are stored](#where-settings-are-stored)
- [Safety: things not to do](#safety-things-not-to-do)
- [Known limitations](#known-limitations)
- [Translations](#translations)
- [Files](#files)
- [Credits and license](#credits-and-license)

## Screenshots

| Effects | Per-key colors | Real-time animations |
|---|---|---|
| ![](docs/img/teclado-efeitos.png) | ![](docs/img/teclado-teclas.png) | ![](docs/img/teclado-animacoes.png) |
| **Create your own animation** | **Keyboard screen** | **Shortcuts** |
| ![](docs/img/teclado-criar.png) | ![](docs/img/teclado-tela.png) | ![](docs/img/teclado-atalhos.png) |

## Requirements

- Linux with **GTK 4** and **PyGObject** (Python 3.10+). Developed and tested on Ubuntu with GNOME (Wayland).
- **GStreamer** + **PipeWire** for screen mirroring and the music animations (`pw-record`).
- **Pillow** for images/GIFs on the keyboard screen.

Ubuntu/Debian:

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil pipewire-bin
```

Fedora: `sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils`
Arch: `sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire`

Screen mirroring uses GNOME's own screencast interface (`org.gnome.Mutter.ScreenCast`, no permission dialog) and falls back to the
`xdg-desktop-portal` ScreenCast portal on other desktops (it asks for permission once).

## Installation

```bash
git clone https://github.com/AndreLuigiB/aula-f108-pro-linux.git
cd aula-f108-pro-linux
./install.sh
```

The installer:
1. checks the system packages above;
2. adds **AULA F108 Pro controller** to your application menu (in `~/.local/share`, no root);
3. offers to install the **udev rule** in `udev/` (asks for `sudo`). It gives the logged-in user access to the keyboard's HID
   interfaces, so the app never needs root. If the keyboard was already plugged in, unplug and replug it once afterwards.

Manual udev install:

```bash
sudo cp udev/60-aula-f108.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add
```

The rule file must keep the `60-` prefix: rules numbered 70 or higher run after `uaccess` is applied and have no effect.

**Update:** `git pull` in the folder (the menu entry runs straight from it). **Uninstall:** `./uninstall.sh` (your settings in
`~/.config` are kept).

## Using the app

Every change is sent to the keyboard immediately; there is no "apply" button.

### Effects
The 19 built-in effects of the keyboard (Static, SingleOn, SingleOff, Glittering, Falling, Colourful, Breath, Spectrum, Outward,
Scrolling, Rolling, Rotating, Explode, Launch, Ripples, Flowing, Pulsating, Tilt, Shuttle) plus Off, with color, "Colorful"
(rainbow), brightness 1–5, speed 1–5 and direction. Combinations can be saved by name.
This is the only tab that also works over the 2.4 GHz dongle.

### Keys (per-key colors)
Click a key or drag a rectangle to select; Shift/Ctrl adds or removes keys. With "Paint on select" checked, selected keys take the
current color at once. The two squares, **Key color** and **Background color** (for keys without their own color), share one color
wheel: click a square to choose which one the wheel edits. Presets: **rainbow** and **gradient**, each horizontal or vertical,
starting from either edge or from the center. Profiles can be saved by name. The result is written into the keyboard's memory and
survives unplugging.

### Animations (real time)
Animations computed on the PC and streamed to the keyboard at about 15–20 frames per second:
- **Ambient**: rainbow wave, breathing, two-color wave, rain, fire, twinkling stars;
- **Reactive** (react to the keys you press): glow, waves, rainbow;
- **Music** (react to whatever is playing on the PC): spectrum bars, bass pulse, rainbow by volume, colored columns, flash on beat,
  waves on beat;
- **Mirror the screen** (ambilight): each key shows the average color of the matching area of your screen;
- your own animations from the **Create** tab, marked with ★.

Main color, second color, speed and brightness are adjustable live. When the animation stops, the keyboard returns to the profile
saved in it.

### Create
An editor for your own animations, saved in `~/.config/aula-animacoes/`. "Test on keyboard" shows edits live.
- **Reactive**: a background (solid, gradient, rainbow…) plus a shape that runs from each key you press: key, circular wave,
  explosion, row, column, cross, X, sweep or comet. Speed, size, duration and **trail**.
- **Text**: the keyboard "types" a text by itself, lighting the key of each character, with color rules, regular or human-like
  rhythm, and letters that fade or stay lit.
- **Music**: the sound draws a shape (bars, rows, columns, VU meter, circle, pulse, twinkle) with a color rule (fixed, gradient,
  by frequency, by level, cycling, change on beat) and an optional beat effect (flash, wave, X, sweep).
- **Frames**: paint keys frame by frame, set each frame's duration, hard or smooth transitions.
- **Video**: a video, GIF or image mirrored onto the keys.

Every gradient (backgrounds and color rules) can be horizontal or vertical and start from either edge or from the center.

### Screen
Upload an image, GIF or video to the keyboard's 240×135 screen (up to 255 frames; about 2 s per frame to upload), with fill/stretch
options, and sync the keyboard clock with the PC. Uploading pauses a running animation and resumes it afterwards.

### Shortcuts
- Buttons that do the same as the backlight Fn shortcuts (on/off, next/previous effect, next color, brightness ±, speed ±).
- **Windows-key lock** (Fn + Win).
- **Sleep timer**: turn the keyboard lighting off after 1, 5 or 30 minutes of inactivity, or never.
- A reference of all Fn shortcuts of the keyboard.

The side light strips, the logo bar, the screen settings, connection and OS mode are handled inside the keyboard: the Fn key never
reaches the PC and no USB command for them is known (the official software disables side-light control for this model too).

## Lamp sync

While the app runs, it publishes the keyboard's current color (effect, per-key profile or the current animation frame) in
`$XDG_RUNTIME_DIR/luzes-teclado.json`. The companion app [tuya-lamp-linux](https://github.com/AndreLuigiB/tuya-lamp-linux) reads
it and makes a **Tuya / Smart Life Wi-Fi bulb follow the keyboard lighting**, including music animations and screen mirroring.

## Command line and library

```bash
LUZES_LANG=en ./aula-controlador      # force a language (en, pt)
python3 aula_calibrar.py              # re-map light index -> key
python3 aula_semfio_teste.py          # 2.4 GHz dongle test
```

The Python modules can be used as a library:

```python
import aula_f108 as aula
with aula.abrir() as t:                       # wired if present, otherwise the 2.4 GHz dongle (effects only)
    t.efeito("breath", 254, 0, 120, brilho=5, velocidade=3)
    t.perfil({39: (254, 0, 0)})               # per-key colors saved in the keyboard (index 39 = W; missing keys = off)
    t.modo_personalizado()                    # show the saved per-key profile
    t.relogio()                               # sync the clock
```

Color values go from 0 to 254 (the official software never sends 255).

## Where settings are stored

| Path | Content |
|---|---|
| `~/.config/aula-controlador.json` | current colors, profiles, saved effects/animations, options |
| `~/.config/aula-animacoes/*.json` | animations made in the Create tab |
| `~/.config/aula-f108-pro-linux.json` | interface language |
| `$XDG_RUNTIME_DIR/luzes-teclado.json` | current keyboard color, for lamp sync (in memory, lost on logout) |

## Safety: things not to do

- **Do not** use Reset Keyboard / Factory Reset, and do not hold **Fn + Esc for 3 s** (resets the keyboard).
- **Do not** send key-remap commands (`04 11`, `04 27`) unless you know the format; a wrong table breaks keys until reset.
- Two programs streaming frames to the keyboard at the same time interfere with each other (there is no lock between processes).

## Known limitations

- While a real-time animation runs, the keyboard's command interface (interface 3) is detached from `usbhid` and driven through usbfs
  with a 120 ms timeout, because through hidraw a request the keyboard drops (about once every 4–8 minutes) froze the animation for
  the kernel's fixed 5 s timeout. It is handed back when the animation stops. Typing and the screen are not affected.
- **2.4 GHz dongle**: effects only. Per-key colors, animations, screen and clock need the cable. Bluetooth: no command channel known.
- Side strips and logo bar: Fn shortcuts only (see above).
- Reactive animations read key presses from the keyboard's own HID interface to know which key to light. Nothing is stored or sent
  anywhere; the reader exists only while a reactive animation runs.
- Tested on one keyboard (F108 Pro, wired, firmware as shipped in 2026), GNOME on Ubuntu. Other AULA models may share the protocol
  but are untested. Reports from other keyboards and desktops are welcome in the issues.

## Translations

Portuguese is the source language in the code; each translation is a JSON file in `locale/` mapping the Portuguese text to the
translated one. To add a language, copy `locale/en.json` to `locale/<code>.json` (for example `es.json`), translate the values,
keep the `{placeholders}` as they are, and add the language to `IDIOMAS` in `i18n.py`.
`LUZES_I18N_FALTAM=/tmp/missing.txt ./aula-controlador` logs any text that still has no translation.

## Files

| File | Purpose |
|---|---|
| `aula_controlador.py` / `aula-controlador` | the app |
| `aula_f108.py` | protocol library (effects, per-key, real-time frames, screen, clock, functions) |
| `aula_animacoes.py` | real-time animation engine (ambient, reactive, music, screen mirroring) |
| `aula_criador.py`, `aula_criar_aba.py` | custom animation engine and the Create tab |
| `aula_tela.py` | screen capture (Mutter ScreenCast / portal + PipeWire + GStreamer) and video/GIF sources |
| `aula_teclas.py`, `aula_mapa.json`, `aula_calibrar.py` | light index → key names, and the calibration tool that produced the map |
| `aula_semfio_teste.py` | 2.4 GHz dongle test |
| `luzes_estado.py` | publishes the current color for lamp sync |
| `i18n.py`, `locale/` | translations |
| `udev/` | udev rule for access without root |
| `docs/PROTOCOL.md` | the keyboard protocol |
| `docs/NOTAS-DESENVOLVIMENTO.md` | development notes and measurements (Portuguese) |

## Credits and license

- [parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT): reverse engineering of the F108 Pro protocol that this project
  builds on.

Not affiliated with AULA or Epomaker. Use at your own risk.

License: [MIT](LICENSE).
