"""Nomes das teclas do AULA F108 Pro a partir da calibração (aula_mapa.json: índice -> [usage HID, bit de modificador])."""
import json, os
_L = "abcdefghijklmnopqrstuvwxyz"
USAGE = {**{4 + i: _L[i].upper() for i in range(26)},
         **{30 + i: "1234567890"[i] for i in range(10)},
         40: "Enter", 41: "Esc", 42: "Backspace", 43: "Tab", 44: "Espaço", 45: "-", 46: "=", 47: "[", 48: "]", 49: "\\", 50: "#", 51: ";", 52: "'", 53: "`",
         54: ",", 55: ".", 56: "/", 57: "Caps",
         **{58 + i: f"F{i + 1}" for i in range(12)},
         70: "PrtSc", 71: "ScrLk", 72: "Pause", 73: "Ins", 74: "Home", 75: "PgUp", 76: "Del", 77: "End", 78: "PgDn",
         79: "→", 80: "←", 81: "↓", 82: "↑", 83: "NumLk", 84: "Num /", 85: "Num *", 86: "Num -", 87: "Num +", 88: "Num Enter",
         **{89 + i: f"Num {i + 1}" for i in range(9)}, 98: "Num 0", 99: "Num .", 100: "<>", 101: "Menu"}
MOD = {0: "Ctrl esq.", 1: "Shift esq.", 2: "Alt esq.", 3: "Win esq.", 4: "Ctrl dir.", 5: "Shift dir.", 6: "Alt dir.", 7: "Win dir."}
ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aula_mapa.json")
EXTRA = {96: "Fn"}        # teclas que não mandam sinal

def mapa():
    return json.load(open(ARQ)) if os.path.exists(ARQ) else {}

def nomes():
    """{índice: nome}"""
    r = dict(EXTRA)
    for k, (u, b) in mapa().items():
        r[int(k)] = MOD.get(b, f"mod{b}") if b >= 0 else USAGE.get(u, f"?{u}")
    return r
