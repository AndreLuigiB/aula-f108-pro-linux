# luzes-rgb — AULA F108 Pro, Maono PD100X and Tuya lamp RGB control on Linux

**[Leia em português](README.pt-BR.md)**

<p align="center"><img src="docs/img/icones.png" alt="App icons: keyboard, microphone and lamp"></p>

Linux desktop apps (GTK 4, Python) to control RGB lighting **without the vendor software, without Windows and without root**:

| Device | What you get |
|---|---|
| **AULA F108 Pro** keyboard (wired, USB `0c45:800a`; 2.4 GHz dongle `05ac:024f` for effects only) | All 19 built-in effects, per-key colors saved on the keyboard, real-time animations computed on the PC (reactive, music, screen mirroring, your own creations), upload of images/GIFs/videos to the 240×135 screen, clock sync, Windows-key lock, sleep timer |
| **Maono PD100X** microphone (USB `352f:0108`) | Light on/off, brightness and the color/effect presets |
| **Tuya Wi-Fi bulb** (tested: Tramontina T-Smart, works with any Tuya/Smart Life bulb) | Color, white with temperature, brightness, daily schedules, animations, and a **sync mode that follows the keyboard lighting** |

The keyboard protocol was reverse engineered from USB captures of the official Windows software, building on
[parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT). The microphone light registers match the ones documented in
[letopg/pd200x-linux](https://github.com/letopg/pd200x-linux). Details: [docs/PROTOCOL.md](docs/PROTOCOL.md).

> **Language:** the keyboard app follows your system language (**English** or **Brazilian Portuguese**) and has a 🌐 menu
> in the tab bar to switch. The microphone and lamp apps are still in Portuguese only (translation in progress).
> To force a language from the terminal: `LUZES_LANG=en ./aula-controlador`. Translations live in `locale/<code>.json`.

---

## Contents
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Installation](#installation)
- [Keyboard app](#keyboard-app-aula-f108-pro-controlador)
- [Microphone app](#microphone-app-maono-pd100x)
- [Lamp app](#lamp-app-lâmpada-controlador)
- [Command line](#command-line)
- [Where settings are stored](#where-settings-are-stored)
- [Safety: things not to do](#safety-things-not-to-do)
- [Known limitations](#known-limitations)
- [Files](#files)
- [Credits and license](#credits-and-license)

## Screenshots

| Effects | Per-key colors | Real-time animations |
|---|---|---|
| ![](docs/img/teclado-efeitos.png) | ![](docs/img/teclado-teclas.png) | ![](docs/img/teclado-animacoes.png) |
| **Create your own animation** | **Keyboard screen** | **Shortcuts** |
| ![](docs/img/teclado-criar.png) | ![](docs/img/teclado-tela.png) | ![](docs/img/teclado-atalhos.png) |

| Lamp: light | Lamp: schedules | Lamp: animations | Lamp: keyboard sync | Microphone |
|---|---|---|---|---|
| ![](docs/img/lampada-luz.png) | ![](docs/img/lampada-horarios.png) | ![](docs/img/lampada-animacoes.png) | ![](docs/img/lampada-teclado.png) | ![](docs/img/microfone.png) |

## Requirements

- Linux with **GTK 4** and **PyGObject** (Python 3.10+). Developed and tested on Ubuntu with GNOME (Wayland).
- **GStreamer** + **PipeWire** for screen mirroring and the music animations (`pw-record`).
- **Pillow** for images/GIFs on the keyboard screen.
- **tinytuya** (installed by the installer into a local `.venv`) for the lamp.

Ubuntu/Debian:

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil python3-venv pipewire-bin
```

Fedora: `sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils`
Arch: `sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire`

Screen mirroring uses GNOME's own screencast interface (`org.gnome.Mutter.ScreenCast`, no permission dialog) and falls back to the
`xdg-desktop-portal` ScreenCast portal on other desktops (it asks for permission once).

## Installation

```bash
git clone https://github.com/AndreLuigiB/luzes-rgb.git
cd luzes-rgb
./install.sh
```

The installer:
1. checks the system packages above;
2. creates `.venv/` with `Pillow` and `tinytuya`;
3. adds **AULA F108 Pro controlador**, **Maono PD100X** and **Lâmpada controlador** to your application menu (in `~/.local/share`, no root);
4. offers to install the **udev rules** in `udev/` (asks for `sudo`). They give the logged-in user access to the devices'
   HID interfaces, so the apps never need root. If the keyboard was already plugged in, unplug and replug it once afterwards.

Manual udev install:

```bash
sudo cp udev/*.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add
```

The rule files must keep the `60-` prefix: rules numbered 70 or higher run after `uaccess` is applied and have no effect.

Uninstall: `./uninstall.sh` (your settings in `~/.config` are kept).

## Keyboard app (AULA F108 Pro controlador)

Every change is sent to the keyboard immediately; there is no "apply" button.

### Efeitos (Effects)
The 19 built-in effects of the keyboard (Static, SingleOn, SingleOff, Glittering, Falling, Colourful, Breath, Spectrum, Outward,
Scrolling, Rolling, Rotating, Explode, Launch, Ripples, Flowing, Pulsating, Tilt, Shuttle) plus Off, with color, "Colorful"
(rainbow), brightness 1–5, speed 1–5 and direction. Combinations can be saved by name.
This is the only tab that also works over the 2.4 GHz dongle.

### Teclas (Per-key colors)
Click a key or drag a rectangle to select; Shift/Ctrl adds or removes keys. With "Pintar ao selecionar" checked, selected keys
take the current color at once. The two squares, **Cor das teclas** (key color) and **Cor de fundo** (background for keys without
their own color), share one color wheel: click a square to choose which one the wheel edits. Presets: rainbow and horizontal/vertical
gradients. Profiles can be saved by name. The result is written into the keyboard's memory and survives unplugging.

### Animações (Real-time animations)
Animations computed on the PC and streamed to the keyboard at about 15–20 frames per second:
- **Ambient**: rainbow wave, breathing, two-color wave, rain, fire, twinkling stars;
- **Reactive** (react to the keys you press): glow, waves, rainbow;
- **Music** (react to whatever is playing on the PC): spectrum bars, bass pulse, rainbow by volume, colored columns, flash on beat, waves on beat;
- **Espelhar a tela** (ambilight): each key shows the average color of the matching area of your screen;
- your own animations from the **Criar** tab, marked with ★.

Main color, second color, speed and brightness are adjustable live. With "Iniciar sozinha quando eu mudar algo" checked, any change starts the
animation. When it stops, the keyboard returns to the profile saved in it.

### Criar (Create)
An editor for your own animations, saved in `~/.config/aula-animacoes/`. "Testar no teclado" shows edits live.
- **Reativa**: a background (solid, gradient, rainbow…) plus a shape that runs from each key you press: key, circular wave, explosion, row,
  column, cross, X, sweep or comet. Speed, size, duration and **trail** (0 = only the front is lit; higher = keys it passed stay lit and fade).
- **Texto**: the keyboard "types" a text by itself, lighting the key of each character, with color rules (fixed, rainbow, per word,
  vowels, per letter, by position, random), regular or human-like rhythm, and letters that fade or stay lit.
- **Música**: the sound draws a shape (bars from the bottom/top/middle, rows, columns, VU meter, circle, pulse, twinkle) with a color rule
  (fixed, by height, by frequency, by level, left-right, cycling, change on beat) and an optional beat effect (flash, wave, X, sweep).
- **Quadros** (frames): paint keys frame by frame, set each frame's duration, hard or smooth transitions.
- **Vídeo**: a video, GIF or image mirrored onto the keys.

### Tela (Screen)
Upload an image, GIF or video to the keyboard's 240×135 screen (up to 255 frames; about 2 s per frame to upload), with fill/stretch
options, and sync the keyboard clock with the PC. Uploading pauses a running animation and resumes it afterwards.

### Atalhos (Shortcuts)
- Buttons that do the same as the backlight Fn shortcuts (on/off, next/previous effect, next color, brightness ±, speed ±).
- **Windows-key lock** (Fn + Win).
- **Sleep timer**: turn the keyboard lighting off after 1, 5 or 30 minutes of inactivity, or never.
- A reference of all Fn shortcuts of the keyboard.

The side light strips, the logo bar, the screen settings, connection and OS mode are handled inside the keyboard: the Fn key never reaches
the PC and no USB command for them is known (the official software disables side-light control for this model too).

## Microphone app (Maono PD100X)

Turn the light on/off, set brightness and pick one of the presets (fixed colors, pulsing, RGB…). The values are written straight to the
microphone's light registers over HID.

## Lamp app (Lâmpada controlador)

Controls a Tuya Wi-Fi bulb **over the local network** (no cloud round trip after setup).
First-time setup to obtain the bulb's local key: **[docs/TUYA-LAMP.md](docs/TUYA-LAMP.md)**.

- **Luz** (Light): on/off, color wheel, white with brightness and warm↔cold temperature, "turn off in N minutes" (the bulb's own
  countdown), saved lights. On start the app reads the bulb's real state.
- **Horários** (Schedules): daily times with an action (color, white, off). They run while the app is open (it can be minimized). At the
  scheduled time a running animation or keyboard sync is stopped and the schedule wins.
- **Animações**: ready-made (breathing, rainbow, two colors smooth/hard, candle with two colors, pulse, random colors) and your own
  **sequences of steps** (color + duration + "smooth into the next"), saved in `~/.config/luzes/animacoes-lampada/`.
- **Teclado** (Keyboard sync): the bulb follows the keyboard lighting: the effect color, the per-key profile, or the current frame of a
  real-time animation (including music and screen mirroring). Follow the dominant color or the average, with optional "vivid color" and "turn
  off with the keyboard". The keyboard app must be running: it publishes its current color in `$XDG_RUNTIME_DIR/luzes-teclado.json`.

Measured on the tested bulb: it accepts about 4–5 changes per second, so the app sends at most one change every 0.24 s (latest value wins);
keyboard sync lags about 0.4 s.

## Command line

```bash
./luzes ligar | desligar | brilho 1-100 | cor <name|#RRGGBB>   # microphone + lamp together
./luzes mic N                                                   # microphone preset N
.venv/bin/python lampada.py "Arco-íris" 10                      # run a lamp animation for 10 s
python3 aula_calibrar.py                                        # re-map light index -> key (see below)
```

The Python modules can be used as libraries, for example:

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
| `~/.config/aula-controlador.json` | keyboard app: current colors, profiles, saved effects/animations, options |
| `~/.config/aula-animacoes/*.json` | animations created in the Criar tab |
| `~/.config/luzes/config.json` | lamp id, IP and **local key** (permission 600) |
| `~/.config/luzes/tuya_nuvem.json` | Tuya cloud Access ID/Secret used only by `configurar_lampada.py` (permission 600) |
| `~/.config/luzes/lampada_app.json` | lamp app: light, schedules, animation, sync options |
| `$XDG_RUNTIME_DIR/luzes-teclado.json` | current keyboard color, for the lamp sync (in memory, lost on logout) |

## Safety: things not to do

- **Do not** use Reset Keyboard / Factory Reset, and do not hold **Fn + Esc for 3 s** (resets the keyboard).
- **Do not** send key-remap commands (`04 11`, `04 27`) unless you know the format; a wrong table breaks keys until reset.
- Microphone: never write registers `0x1008` (DFU) or `0x100A` (factory reset), never send packet type 5, and do not use presets 13+.
- Two programs streaming frames to the keyboard at the same time interfere with each other (there is no lock between processes).

## Known limitations

- While a real-time animation runs, the keyboard's command interface (interface 3) is detached from `usbhid` and driven through usbfs
  with a 120 ms timeout, because through hidraw a request the keyboard drops (about once every 4–8 minutes) froze the animation for the
  kernel's fixed 5 s timeout. It is handed back when the animation stops. Typing and the screen are not affected.
- **2.4 GHz dongle**: effects only. Per-key colors, animations, screen and clock need the cable. Bluetooth: no command channel known.
- Side strips and logo bar: Fn shortcuts only (see above).
- Reactive animations read key presses from the keyboard's own HID interface to know which key to light. Nothing is stored or sent
  anywhere; the reader exists only while a reactive animation runs.
- Tested on one keyboard (F108 Pro, wired, firmware as shipped in 2026), GNOME on Ubuntu. Other AULA models may share the protocol but are untested.
- Lamp schedules only run while the lamp app is open.

## Files

| File | Purpose |
|---|---|
| `aula_controlador.py` / `aula-controlador` | keyboard app |
| `aula_f108.py` | keyboard protocol library (effects, per-key, real-time frames, screen, clock, functions) |
| `aula_animacoes.py` | real-time animation engine (ambient, reactive, music, screen mirroring) |
| `aula_criador.py`, `aula_criar_aba.py` | custom animation engine and the Criar tab |
| `aula_tela.py` | screen capture (Mutter ScreenCast / portal + PipeWire + GStreamer) and video/GIF sources |
| `aula_teclas.py`, `aula_mapa.json`, `aula_calibrar.py` | light index → key names, and the calibration tool that produced the map |
| `aula_semfio_teste.py` | 2.4 GHz dongle test |
| `maono_pd100x.py`, `maono_controlador.py` / `maono-controlador` | microphone library and app |
| `lampada.py`, `lampada_controlador.py` / `lampada-controlador` | lamp engine (local Tuya, rate limiting, animations) and app |
| `configurar_lampada.py` | gets the lamp's local key from the Tuya cloud and finds it on the network |
| `luzes_estado.py` | keyboard → lamp color sharing |
| `luzes.py` / `luzes` | command line for microphone + lamp |
| `udev/` | udev rules for access without root |
| `assets/icons/` | app icons and the script that draws them |
| `docs/PROTOCOL.md` | keyboard and microphone protocols |
| `docs/TUYA-LAMP.md` | lamp setup step by step |
| `docs/NOTAS-DESENVOLVIMENTO.md` | development notes and measurements (Portuguese) |

## Credits and license

- [parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT): reverse engineering of the F108 Pro protocol that this project builds on.
- [letopg/pd200x-linux](https://github.com/letopg/pd200x-linux): Maono PD200X light registers, shared by the PD100X.
- [tinytuya](https://github.com/jasonacox/tinytuya): local Tuya protocol.

Not affiliated with AULA, Epomaker, Maono, Tuya or Tramontina. Use at your own risk.

License: [MIT](LICENSE).
