#!/usr/bin/env python3
"""Controle das luzes do microfone Maono PD100X no Linux (protocolo obtido por captura USB do Maono Link).

Pacote (relatório HID 0x4B, 64 bytes): 4B C4 LEN 00 00 <carga> CKlo CKhi
  LEN = 6 + len(carga); checksum = (0x10000 - soma(C4..fim da carga)) & 0xFFFF, little-endian.
Carga = tipo + palavras u16 little-endian. Tipo 3 = escrever (endereço, valor); 4 = ler um; 6 = ler faixa.
Registradores de luz (iguais aos do PD200X, documentados em github.com/letopg/pd200x-linux):
  0x2036 luz ligada/desligada (0/1) | 0x2037 brilho | 0x2038 predefinição de cor/efeito (o firmware 1.0.3 guarda qualquer número)
Exemplo: 03 38 20 01 00 = escrever(0x2038, 1).  Nunca escrever em 0x1008 (DFU) nem 0x100A (reset de fábrica); nunca enviar tipo 5.
"""
import glob, os, sys

VID, PID = "352F", "0108"
PRESETS = {"laranja": 0, "verde": 1, "ciano": 2, "roxo": 3, "arco-iris": 4}  # modo Fixo
# Observado: pulso/verde = 6; cinético/roxo = 10 (índices dos outros ainda não mapeados)

def pacote(carga: bytes) -> bytes:
    corpo = bytes([0xC4, 6 + len(carga), 0, 0]) + carga
    ck = (0x10000 - sum(corpo)) & 0xFFFF
    return (b"\x4b" + corpo + ck.to_bytes(2, "little")).ljust(64, b"\0")

def achar_hidraw() -> str:
    for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            uevent = open(f"{d}/device/uevent").read()
        except OSError:
            continue
        if f"HID_ID=0003:0000{VID}:0000{PID}" in uevent:
            ifn = os.path.realpath(f"{d}/device").split(":")[-1].split(".")[0]
            if ifn.endswith("1.3") or True:
                return "/dev/" + os.path.basename(d)
    sys.exit("Microfone PD100X não encontrado (conectado ao PC? preso à máquina virtual?).")

# --- Acesso USB bruto sem sudo: /dev/vboxusb/BBB/DDD pertence ao grupo vboxusers (instalado com o VirtualBox) ---
import ctypes, fcntl, struct, subprocess

_BULK, _IOCTLX = 0xC0185502, 0xC0105512
_CLAIM, _RELEASE = 0x8004550F, 0x80045510
_DISCONNECT, _CONNECT = 0x5516, 0x5517
INTERFACE_HID, EP_OUT, EP_IN = 3, 0x02, 0x82

def _achar_usbfs() -> str:
    for d in glob.glob("/sys/bus/usb/devices/*"):
        try:
            if open(f"{d}/idVendor").read().strip().upper() == VID.lower().upper() or \
               open(f"{d}/idVendor").read().strip() == VID.lower():
                if open(f"{d}/idProduct").read().strip() == PID.lower():
                    bus = int(open(f"{d}/busnum").read()); dev = int(open(f"{d}/devnum").read())
                    return f"/dev/vboxusb/{bus:03d}/{dev:03d}"
        except OSError:
            pass
    sys.exit("Microfone PD100X não encontrado (conectado ao PC? preso à máquina virtual?).")

_libc = ctypes.CDLL(None, use_errno=True)

def _ioctl(fd, req, buf):
    r = _libc.ioctl(fd, ctypes.c_ulong(req), buf)
    if r < 0:
        e = ctypes.get_errno(); raise OSError(e, os.strerror(e))
    return r

def _ioctl_if(fd, ifno, code):
    buf = ctypes.create_string_buffer(struct.pack("iiQ", ifno, code, 0))
    try: _ioctl(fd, _IOCTLX, buf)
    except OSError: pass

def _bulk(fd, ep, data: bytes, timeout=500):
    buf = ctypes.create_string_buffer(data, max(len(data), 64))
    req = struct.pack("IIIxxxxQ", ep, len(data) if not ep & 0x80 else 64, timeout, ctypes.addressof(buf))
    n = _ioctl(fd, _BULK, ctypes.create_string_buffer(req))
    return buf.raw[:n]

def enviar(carga: bytes, ler_resposta=False):
    pkt = pacote(carga)
    try:
        with open(achar_hidraw(), "wb", buffering=0) as f:   # caminho 1: hidraw (com a regra udev)
            f.write(pkt); return None
    except (PermissionError, SystemExit):
        pass
    path = _achar_usbfs()                                      # caminho 2: usbfs via grupo vboxusb
    fd = os.open(path, os.O_RDWR)
    try:
        _ioctl_if(fd, INTERFACE_HID, _DISCONNECT)
        _ioctl(fd, _CLAIM, ctypes.byref(ctypes.c_uint(INTERFACE_HID)))
        _bulk(fd, EP_OUT, pkt)
        resp = None
        if ler_resposta:
            try: resp = _bulk(fd, EP_IN, b"", 500)
            except OSError: pass
        _ioctl(fd, _RELEASE, ctypes.byref(ctypes.c_uint(INTERFACE_HID)))
        return resp
    finally:
        _ioctl_if(fd, INTERFACE_HID, _CONNECT)
        os.close(fd)

def main(a):
    if len(a) < 2 or a[1] in ("-h", "--help"):
        print("uso: maono_pd100x.py ligar | desligar | brilho 1-99 | cor "
              + "|".join(PRESETS) + " | preset N")
        return
    cmd = a[1]
    if cmd == "ligar":    enviar(bytes([3, 0x36, 0x20, 1, 0]))
    elif cmd == "desligar": enviar(bytes([3, 0x36, 0x20, 0, 0]))
    elif cmd == "brilho": enviar(bytes([3, 0x37, 0x20, max(1, min(99, int(a[2]))), 0]))
    elif cmd == "cor":    enviar(bytes([3, 0x38, 0x20, PRESETS[a[2]], 0]))
    elif cmd == "preset": enviar(bytes([3, 0x38, 0x20, int(a[2]) & 0xFF, 0]))
    else: sys.exit("comando desconhecido")

if __name__ == "__main__":
    main(sys.argv)


# ---------------- Sessão com leitura de registradores (protocolo igual ao do PD200X) ----------------
# Mensagem: 4B C4 len 00 00 tipo <palavras u16 LE> ck  | tipo 3 = escrever (endereço, valor)*, 4 = ler um, 6 = ler faixa.
# NUNCA enviar: tipo 5, nem escrever em 0x1008 (modo DFU) ou 0x100A (reset de fábrica).
PROIBIDOS = {0x1008, 0x100A}

def pacote_tipo(tipo: int, palavras) -> bytes:
    carga = bytes([tipo]) + b"".join(int(w).to_bytes(2, "little") for w in palavras)
    return pacote(carga)

class Sessao:
    def __enter__(self):
        self.fd = os.open(_achar_usbfs(), os.O_RDWR)
        _ioctl_if(self.fd, INTERFACE_HID, _DISCONNECT)
        _ioctl(self.fd, _CLAIM, ctypes.byref(ctypes.c_uint(INTERFACE_HID)))
        return self
    def __exit__(self, *a):
        try: _ioctl(self.fd, _RELEASE, ctypes.byref(ctypes.c_uint(INTERFACE_HID)))
        finally:
            _ioctl_if(self.fd, INTERFACE_HID, _CONNECT); os.close(self.fd)
    def _tx(self, pkt): _bulk(self.fd, EP_OUT, pkt)
    def _rx(self, timeout=300):
        try: return _bulk(self.fd, EP_IN, b"", timeout)
        except OSError: return None
    def escrever(self, addr, valor):
        if addr in PROIBIDOS: raise ValueError("endereço proibido")
        self._tx(pacote_tipo(3, [addr, valor]))
    def ler(self, addr, tentativas=40):
        self._tx(pacote_tipo(4, [addr]))
        for _ in range(tentativas):
            r = self._rx()
            if r and len(r) > 10 and r[1] == 0xC4 and r[5] == 4 and int.from_bytes(r[6:8], "little") == addr:
                return int.from_bytes(r[8:10], "little")
        return None
