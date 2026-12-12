#!/usr/bin/env python3
"""luzes: um comando só para as luzes do PC.  Microfone Maono PD100X (USB) + lâmpada Tramontina T-Smart (Tuya, rede local).
Teclado AULA F108 Pro: ver aula_controlador.py (aplicativo) e aula_f108.py (biblioteca).

  luzes ligar | desligar | brilho 1-100 | cor <nome|#RRGGBB> | demo-microfone
  luzes mic N [N ...]   aplica a predefinição N (0-255) do microfone; luzes mic-interativo: digite números, Enter; 'q' sai
Configuração da lâmpada: ~/.config/luzes/config.json  {"lampada": {"id": "...", "ip": "...", "chave": "...", "versao": 3.5}}
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maono_pd100x as mic

CONFIG = os.path.expanduser("~/.config/luzes/config.json")
CORES = {"vermelho": (255, 0, 0), "laranja": (255, 110, 0), "amarelo": (255, 200, 0), "verde": (0, 200, 40),
         "ciano": (0, 210, 210), "azul": (0, 60, 255), "roxo": (140, 30, 220), "rosa": (255, 60, 160), "branco": (255, 255, 255)}
# cores fixas que o microfone realmente tem (índice -> RGB aproximado)
MIC_CORES = {0: (255, 110, 0), 1: (0, 200, 40), 2: (0, 210, 210), 3: (140, 30, 220)}

def rgb(txt):
    if txt.lower() in CORES: return CORES[txt.lower()]
    t = txt.lstrip("#")
    if len(t) == 6: return tuple(int(t[i:i+2], 16) for i in (0, 2, 4))
    sys.exit(f"cor desconhecida: {txt}")

def mais_proxima(c):
    return min(MIC_CORES, key=lambda i: sum((a - b) ** 2 for a, b in zip(MIC_CORES[i], c)))

def lampada():
    try: cfg = json.load(open(CONFIG))["lampada"]
    except (OSError, KeyError, ValueError): return None
    import tinytuya
    d = tinytuya.BulbDevice(cfg["id"], cfg["ip"], cfg["chave"]); d.set_version(float(cfg.get("versao", 3.5)))
    d.set_socketPersistent(False); return d

def main(a):
    if len(a) < 2 or a[1] in ("-h", "--help"): print(__doc__); return
    cmd, arg = a[1], (a[2] if len(a) > 2 else None)
    lamp = lampada()
    if lamp is None: print("(lâmpada não configurada; usando só o microfone)")
    if cmd == "ligar":
        mic.enviar(bytes([3, 0x36, 0x20, 1, 0]));  lamp and lamp.turn_on()
    elif cmd == "desligar":
        mic.enviar(bytes([3, 0x36, 0x20, 0, 0]));  lamp and lamp.turn_off()
    elif cmd == "brilho":
        n = max(1, min(100, int(arg)))
        mic.enviar(bytes([3, 0x37, 0x20, min(99, n), 0]))
        if lamp: lamp.set_brightness_percentage(n)
    elif cmd == "cor":
        c = rgb(arg)
        mic.enviar(bytes([3, 0x38, 0x20, mais_proxima(c), 0]))
        if lamp: lamp.set_colour(*c)
    elif cmd == "demo-microfone":   # percorre as predefinições para você ver quais cores existem
        import time
        for i in range(0, 24):
            mic.enviar(bytes([3, 0x38, 0x20, i, 0])); print("predefinição", i, flush=True); time.sleep(3)
    elif cmd == "mic":              # valores à mão: luzes mic 12   ou   luzes mic 5 6 7
        import time
        for v in a[2:]:
            n = int(v)
            if not 0 <= n <= 255: sys.exit("use 0 a 255")
            mic.enviar(bytes([3, 0x38, 0x20, n, 0])); print("predefinição", n, flush=True)
            if len(a) > 3: time.sleep(3)
    elif cmd == "mic-interativo":
        while True:
            t = input("predefinição (0-255, q sai): ").strip()
            if t in ("q", ""): break
            if t.isdigit() and int(t) <= 255: mic.enviar(bytes([3, 0x38, 0x20, int(t), 0]))
    else: sys.exit("comando desconhecido")

if __name__ == "__main__":
    main(sys.argv)
