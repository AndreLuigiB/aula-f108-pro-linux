# AULA F108 Pro protocol

Everything here was obtained from USB captures of the vendor's Windows software and verified on a real keyboard
(AULA F108 Pro, wired), building on [parsiya/f108-pro](https://github.com/parsiya/f108-pro).
Implementation: `aula_f108.py`.

## AULA F108 Pro (SONiX `0c45:800a`)

### HID interfaces

| Interface | Usage page | Use |
|---|---|---|
| 0 | keyboard | normal key reports (read by the reactive animations to know which key was pressed) |
| 2 | `0xFF68` | screen image data: output reports of 4096 bytes |
| 3 | `0xFF13` | commands: **feature reports of 64 bytes, no report ID** |

On Linux the feature reports go through `ioctl(HIDIOCSFEATURE/HIDIOCGFEATURE)` on the `hidraw` node of interface 3.
Reading back a feature report returns the status of the last command: byte 3 = `01` means accepted;
`EPIPE` means busy (retry).

### Command framing

```
SET  04 18                                  begin
SET  04 CC 00 00 00 00 00 00 NN             command CC with NN data packets
SET  <64-byte data packet> × NN             data packets get no status
SET  04 02                                  apply
```

Each step takes about 50 ms to be accepted. Many data packets end with the trailer `aa 55` (the Windows code stores the
16-bit value `0x55AA` little endian). **Without the trailer the keyboard ACKs the command but silently ignores it.**

### Commands

| CC | NN | Data | Meaning |
|---|---|---|---|
| `13` | 1 | `[effect R G B 0 0 0 0 colorful brightness speed direction 0 0 aa 55]` | lighting effect |
| `23` | 9 | 144 entries `[index R G B]` (entry position = index) + `aa 55` at bytes 574–575 | **per-key profile saved in the keyboard** |
| `20` | 8 | 128 entries `[index R G B]` in increasing index order | **real-time frame** (not saved) |
| `17` | 1 | `[00 01 alt+tab alt+f4 win 00 sleep 00 response … aa 55 at 62–63]` | function settings |
| `28` | 1 | `[00 01 5a year%100 month day hour min sec 00 weekday(Sun=0) … aa 55 at 62–63]` | clock |
| `72` | — | header `04 72 04 00 00 00 00 00 n_lo n_hi`, then n blocks on interface 2 | screen image |

- **Effects** (byte 0): 0 off, 1 Static, 2 SingleOn, 3 SingleOff, 4 Glittering, 5 Falling, 6 Colourful, 7 Breath, 8 Spectrum,
  9 Outward, 10 Scrolling, 11 Rolling, 12 Rotating, 13 Explode, 14 Launch, 15 Ripples, 16 Flowing, 17 Pulsating, 18 Tilt, 19 Shuttle,
  `0x80` = custom mode (shows the saved per-key profile). Brightness and speed 1–5. Direction: Scrolling 2 = up, 3 = down; Tilt 0 = right, 1 = left.
- **Colors** go from 0 to 254; the official software never sends 255.
- **Function settings**: byte 4 = Windows-key lock (1 = locked), byte 6 = sleep (0 never, 1 = 1 min, 2 = 5 min, 3 = 30 min),
  byte 8 = key response level (the official "2 level" = 1). Lock and sleep always travel together in this packet.
- **Key index** = `1 + 18 × row + column` in the internal matrix, which is not always the visual position
  (Backspace = 103, Numpad Enter = 106). `aula_mapa.json` maps each light index to the HID usage of its key; it was produced with
  `aula_calibrar.py` (lights one key at a time, you press it).

### Real-time frames

The official software streams frames like this, and these timings matter:

1. `SET 04 20 00 00 00 00 00 00 08`, then `GET`. Proceed only if the reply is `04 20 00 01` (the reply echoes the command;
   `04 20 00 ff` = not ready, resend the header).
2. Eight 64-byte data packets with **~3 ms between packets**.
3. Wait **~8–9 ms**, then `SET 04 02`; if `04 02 00 01` does not arrive within ~30 ms, send `04 02` again (up to 3 times).
4. Poll status every ~10 ms (polling every 2 ms makes the keyboard busy more often).

If packets are sent back to back the keyboard sometimes drops one, reads the `04 02 00 00` closing packet as the 8th data packet
(= key 4, F3, color 2,0,0) and then waits ~2 s for a closing packet: F3 goes dark and frames are refused for 2 s.
With the pacing above: no blackouts in 90 s filmed at ~16 fps. Without new frames the keyboard returns to its saved profile.

About once every 4–8 minutes the keyboard does not answer one `SET_REPORT`. Through hidraw the `ioctl` then returns only after the
kernel's fixed 5 s timeout (the animation freezes). `aula_f108.UsbDireto` sends the reports through usbfs instead
(`USBDEVFS_DISCONNECT_CLAIM` on interface 3, `USBDEVFS_CONTROL` with a 120 ms timeout, retry): measured 1 dropped request in
8 minutes, recovered in 0.13 s.

### Screen (240 × 135)

- Pixels are RGB565 little endian.
- Header command `CC = 72` with the number of 4096-byte blocks, then the blocks as output reports on interface 2.
- Block 0 starts with a 256-byte header: number of frames, delay per frame (≈ 2 ms per unit, measured), then `ff` padding; frames follow.
- **After every block, read the 64-byte confirmation `01 5a 02 …` on interface 2.** Without waiting for it the upload stalls at ~80 %.
- Up to 255 frames; about 2 s per frame to upload.

### 2.4 GHz dongle (`05ac:024f`)

One 32-byte report on the dongle's `0xFF60` interface sets an effect:

```
05 10 00 effect R G B 0 0 0 0 colorful brightness speed direction 0 0 aa 55
```

Same effect IDs as wired. Per-key colors, frames, screen and clock are not available wirelessly. Bluetooth has no known command channel.

### Side strips and logo bar

The official software contains side-light code (modes `0x1f`–`0x28` through `04 13`) but disables it for the F108 Pro
(`sidelight="0"`). The keyboard ACKs those commands and nothing changes; confirmed here with a camera. Only the Fn shortcuts control them.

### Do not send

- Reset / factory reset.
- Key remap tables `04 11` (normal layer) and `04 27` (Fn layer) unless you know the exact format.

