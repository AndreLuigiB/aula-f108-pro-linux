#!/usr/bin/python3
"""Teste do modo 2,4 GHz (dongle 05ac:024f). Só lista as interfaces, a menos que você passe --enviar.
Com --enviar manda o pacote 'efeito' do modo sem fio (05 10 ...): luz fixa azul, brilho 5. O teclado precisa estar em 2,4 GHz (Fn + `).
Fonte do formato: engenharia reversa do projeto parsiya/f108-pro (não confirmado neste teclado)."""
import glob, os, sys, select, time

def achar():
    r = []
    for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try: u = open(d + "/device/uevent").read()
        except OSError: continue
        if "000005AC:0000024F" not in u.upper().replace("0003:", ""): continue
        desc = open(d + "/device/report_descriptor", "rb").read()
        pagina = desc[1:3][::-1].hex() if desc[:1] == b"\x06" else "?"
        r.append(("/dev/" + os.path.basename(d), pagina, os.access("/dev/" + os.path.basename(d), os.R_OK | os.W_OK)))
    return r

lista = achar()
for dev, pagina, ok in lista: print(f"{dev}  página 0x{pagina}  acesso: {'ok' if ok else 'SEM PERMISSÃO (instale udev/60-aula-f108.rules)'}")
if "--enviar" not in sys.argv: sys.exit(0)
alvo = next((d for d, p, ok in lista if p == "ff59" and ok), None)
if not alvo: sys.exit("interface 0xFF59 sem acesso")
pk = bytearray(64); pk[0:3] = b"\x05\x10\x00"; pk[3] = 1; pk[4:7] = bytes((0, 0, 255)); pk[12] = 0; pk[13] = 5; pk[14] = 3; pk[15] = 0; pk[18:20] = b"\xaa\x55"
fd = os.open(alvo, os.O_RDWR | os.O_NONBLOCK)
os.write(fd, b"\x00" + bytes(pk))
print("pacote enviado; resposta:", end=" ")
r, _, _ = select.select([fd], [], [], 1.0)
print(os.read(fd, 64)[:16].hex(" ") if r else "(nenhuma)")
