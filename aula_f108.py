#!/usr/bin/env python3
"""Direções confirmadas: Scrolling 2=sobe 3=desce; Tilt 0=direita 1=esquerda.
AULA F108 Pro (SONiX 0c45:800a) — controle direto pelo Linux, sem o programa do fabricante.

Protocolo decifrado a partir de capturas USB do programa oficial (ver PROTOCOLO abaixo).
Canais (hidraw):
  interface 3 (usage page 0xFF13): relatório "feature" de 64 bytes, sem ID  -> comandos
  interface 2 (usage page 0xFF68): relatório de saída de 4096 bytes, sem ID -> imagem da tela

PROTOCOLO
  Todo comando: feature[04 18]; feature[04 CC 00 00 00 00 00 00 NN ...]; pacotes de dados; feature[04 02] (aplicar).
  Efeito de luz   CC=13 NN=01  dados: [efeito R G B 0 0 0 0 colorful brilho(1-5) veloc(1-5) direção 0 0 aa 55]
  Cor por tecla   CC=20 NN=08  dados: 8 pacotes de 64 B = 128 entradas [índice R G B] (104 teclas, crescente)
  Configuração    CC=17 NN=01  dados: [0 01 alt+tab alt+f4 win 0 sleep 0 resposta(1-5) ... aa 55]
  Relógio         CC=28 NN=01  dados: [0 01 ano mês dia hora min seg ... dia-semana]
  Tela (240x135)  CC=72  (após cada bloco, ler 64 B de confirmação 01 5a 02 ... na interface 2)  header [04 72 04 00 00 00 00 00 n_lo n_hi]; n blocos de 4096 B na interface 2:
                  bloco 0 = 256 B de cabeçalho [nº quadros, atraso×quadros, ff...] + quadros RGB565 little-endian.
Teclas: índice = 1 + 18*linha + coluna (Esc=1, W=39, A=56, 0 do numérico=104).
Valores de cor vão de 0 a 254 (o programa oficial nunca manda 255).
"""
import fcntl, glob, os, struct, sys, time
from i18n import _

VID_PID = "0C45", "800A"

EFEITOS = {"apagado": 0, "estatico": 1, "single-on": 2, "single-off": 3, "glittering": 4, "falling": 5,
           "colourful": 6, "breath": 7, "spectrum": 8, "outward": 9, "scrolling": 10, "rolling": 11,
           "rotating": 12, "explode": 13, "launch": 14, "ripples": 15, "flowing": 16, "pulsating": 17,
           "tilt": 18, "shuttle": 19}
SLEEP = {0: "nunca", 1: "1 min", 2: "5 min", 3: "30 min"}

def _ioc(d, t, nr, size): return (d << 30) | (size << 16) | (ord(t) << 8) | nr
def HIDIOCSFEATURE(n): return _ioc(3, "H", 0x06, n)   # leitura+escrita
def HIDIOCGFEATURE(n): return _ioc(3, "H", 0x07, n)

def _procurar(interface):
    for h in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        dev = os.path.realpath(h + "/device")
        try: up = open(dev + "/uevent").read().upper()
        except OSError: continue
        if VID_PID[0] in up and VID_PID[1] in up and f"/INPUT{interface}" in up:
            return "/dev/" + os.path.basename(h)
    return None

def achar(interface):
    """Caminho do /dev/hidrawN da interface USB dada (0..3) do teclado."""
    r = _procurar(interface)
    if r: return r
    sys.exit("teclado AULA F108 Pro não encontrado (0c45:800a) ou sem permissão")

def achar_dongle():
    """Interface de 32 bytes (página 0xFF60) do dongle 2,4 GHz (05ac:024f), se houver e se você tiver acesso."""
    for h in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            up = open(h + "/device/uevent").read().upper()
            desc = open(h + "/device/report_descriptor", "rb").read()
        except OSError: continue
        dev = "/dev/" + os.path.basename(h)
        if "0000024F" in up and "000005AC" in up and desc[:3] == b"\x06\x60\xff" and os.access(dev, os.R_OK | os.W_OK): return dev
    return None

class TecladoSemFio:
    """Modo 2,4 GHz pelo dongle: só efeitos (pacote 05 10, confirmado). Luz por tecla, tela e animações exigem o cabo."""
    sem_fio = True
    def __init__(self, dev): self.fd = os.open(dev, os.O_RDWR | os.O_NONBLOCK)
    def __enter__(self): return self
    def __exit__(self, *a): os.close(self.fd)
    def efeito(self, efeito, r=254, g=0, b=0, colorful=False, brilho=5, velocidade=3, direcao=0):
        e = EFEITOS[efeito] if isinstance(efeito, str) else int(efeito)
        p = bytearray(32); p[0:2] = b"\x05\x10"; p[3] = e; p[4:7] = bytes(max(0, min(255, int(v))) for v in (r, g, b))
        p[11] = 1 if colorful else 0; p[12] = max(0, min(5, brilho)); p[13] = max(0, min(5, velocidade)); p[14] = direcao & 1; p[17:19] = b"\xaa\x55"
        os.write(self.fd, b"\x00" + bytes(p))
    def __getattr__(self, nome):
        if nome.startswith("_"): raise AttributeError(nome)
        raise RuntimeError(_("isso só funciona com o cabo USB: no modo sem fio (2,4 GHz) só há efeitos"))

def abrir():
    """Teclado com fio se estiver conectado; senão o dongle 2,4 GHz (só efeitos)."""
    religar_usbhid()               # se um programa anterior morreu no modo USB direto, a interface 3 volta para o usbhid
    if _procurar(3): return Teclado()
    d = achar_dongle()
    if d: return TecladoSemFio(d)
    sys.exit("nem o teclado com fio (0c45:800a) nem o dongle 2,4 GHz (05ac:024f, com acesso) foram encontrados")

class UsbDireto:
    """Relatórios "feature" da interface 3 mandados direto pelo usbfs (/dev/bus/usb), com tempo limite curto.
    Motivo: de vez em quando o teclado não responde a um SET_REPORT; pelo hidraw o kernel espera o limite fixo de 5 s
    (a animação congela) e só então a repetição passa. Aqui o pedido perdido é cancelado em LIMITE_MS e repetido na hora.
    Para isso a interface 3 é tirada do usbhid enquanto a animação roda (o /dev/hidrawN dela some) e devolvida em fechar().
    A digitação usa a interface 0 e a tela a 2: as duas continuam com o usbhid."""
    LIMITE_MS = 120
    IFACE = 3
    # ioctls do usbfs (linux/usbdevice_fs.h), estruturas de 64 bits
    CONTROL = _ioc(3, "U", 0, 24)
    RELEASE = _ioc(2, "U", 16, 4)
    IOCTL = _ioc(3, "U", 18, 16)
    DISCONNECT_CLAIM = _ioc(2, "U", 27, 264)
    CONNECT = (ord("U") << 8) | 23

    def __init__(self):
        import ctypes
        self._ct = ctypes
        self.no = self._achar()
        self.fd = os.open(self.no, os.O_RDWR)
        try:   # tira o usbhid só desta interface e já a reserva para nós
            fcntl.ioctl(self.fd, self.DISCONNECT_CLAIM, struct.pack("II256s", self.IFACE, 0, b""))
        except OSError:
            os.close(self.fd); raise
        self._buf = ctypes.create_string_buffer(64)
        self.perdidos = 0

    @staticmethod
    def _achar():
        for d in glob.glob("/sys/bus/usb/devices/*"):
            try:
                if (open(d + "/idVendor").read().strip().upper(), open(d + "/idProduct").read().strip().upper()) == VID_PID:
                    return "/dev/bus/usb/%03d/%03d" % (int(open(d + "/busnum").read()), int(open(d + "/devnum").read()))
            except OSError: continue
        raise OSError(_("teclado AULA F108 Pro (0c45:800a) não encontrado no USB"))

    def _controle(self, tipo, pedido, tam, limite_ms):
        end = self._ct.addressof(self._buf)
        ct = bytearray(struct.pack("BBHHHI4xQ", tipo, pedido, 0x0300, self.IFACE, tam, limite_ms, end))
        return fcntl.ioctl(self.fd, self.CONTROL, ct)

    def set(self, pacote: bytes, tentativas=8):
        """SET_REPORT (feature, ID 0). Se o teclado não responder em LIMITE_MS, cancela e repete."""
        self._ct.memmove(self._buf, bytes(pacote).ljust(64, b"\0"), 64)
        for i in range(tentativas):
            try: self._controle(0x21, 0x09, 64, self.LIMITE_MS); return
            except OSError as e:
                if e.errno == 19: raise                          # ENODEV: cabo tirado
                if e.errno == 110: self.perdidos += 1           # ETIMEDOUT: o pedido que antes custava 5 s
                if i == tentativas - 1: raise
                time.sleep(0.004)

    def get(self) -> bytes:
        try: n = self._controle(0xA1, 0x01, 64, self.LIMITE_MS)
        except OSError: return b""
        return self._buf.raw[:n]

    def fechar(self):
        """Devolve a interface ao usbhid (o /dev/hidrawN dela volta a existir)."""
        try: fcntl.ioctl(self.fd, self.RELEASE, struct.pack("I", self.IFACE))
        except OSError: pass
        try: fcntl.ioctl(self.fd, self.IOCTL, struct.pack("iiQ", self.IFACE, self.CONNECT, 0))
        except OSError: pass
        os.close(self.fd)

def religar_usbhid():
    """Se um programa fechou sem devolver a interface 3 ao usbhid (ex.: foi morto), devolve agora. Não faz nada se já estiver."""
    if _procurar(3): return
    try:
        fd = os.open(UsbDireto._achar(), os.O_RDWR)
        try: fcntl.ioctl(fd, UsbDireto.IOCTL, struct.pack("iiQ", UsbDireto.IFACE, UsbDireto.CONNECT, 0))
        finally: os.close(fd)
    except OSError: return
    for _n in range(40):                                        # espera o udev criar o /dev/hidrawN com a permissão
        r = _procurar(3)
        if r and os.access(r, os.R_OK | os.W_OK): return
        time.sleep(0.05)

class Teclado:
    def __init__(self):
        religar_usbhid()
        self.ctl = os.open(achar(3), os.O_RDWR)
        self._dados = None
        self.usb = None                     # UsbDireto durante as animações (ver usar_usb_direto)
    def fechar(self):
        self.voltar_hidraw()
        if self.ctl is not None: os.close(self.ctl)
        if self._dados is not None: os.close(self._dados)
    def __enter__(self): return self
    def __exit__(self, *a): self.fechar()

    def usar_usb_direto(self):
        """Passa a mandar os comandos pelo usbfs com tempo limite curto (sem as travadas de 5 s). Devolve False se não der
        (ex.: sem acesso ao /dev/bus/usb): aí continua pelo hidraw."""
        if self.usb: return True
        try: u = UsbDireto()
        except OSError: return False
        os.close(self.ctl); self.ctl = None; self.usb = u
        return True

    def voltar_hidraw(self):
        if not self.usb: return
        self.usb.fechar(); self.usb = None
        for _n in range(60):                                    # o udev recria o /dev/hidrawN (outro número) e dá a permissão
            r = _procurar(3)
            if r and os.access(r, os.R_OK | os.W_OK):
                try: self.ctl = os.open(r, os.O_RDWR); return
                except OSError: pass
            time.sleep(0.05)
        raise OSError(_("a interface de comandos do teclado não voltou depois do modo USB direto"))

    # --- baixo nível ---
    def _set(self, pacote: bytes, esperar=True):
        """Envia 64 B e espera o teclado aceitar (byte 3 da resposta = 01, leva ~50 ms)."""
        if self.usb:
            self.usb.set(pacote)
            if esperar: self._pronto()
            return
        buf = bytearray(65); buf[1:1 + len(pacote)] = pacote       # buf[0] = ID do relatório (0)
        for tentativa in range(40):                                  # EPIPE = teclado ocupado: espera e repete
            try: fcntl.ioctl(self.ctl, HIDIOCSFEATURE(65), bytes(buf)); break
            except (BrokenPipeError, OSError) as e:
                if tentativa == 39: raise
                time.sleep(0.005)
        if esperar: self._pronto()
    def _pronto(self, limite=1.0, passo=0.02, eco=None):
        """Espera o teclado aceitar o último comando (byte 3 da resposta = 01).
        Com eco=b'\x04\x20' só vale a resposta que repete esse comando: sem isso, o 04 02 do quadro anterior
        (04 02 00 01) era lido como 'cabeçalho aceito' e os dados eram mandados cedo demais."""
        fim = time.time() + limite
        while time.time() < fim:
            time.sleep(passo)
            r = self._get()
            if len(r) > 3 and r[3] == 1 and (eco is None or r[:len(eco)] == eco): return r
        return b""
    def _get(self) -> bytes:
        if self.usb: return self.usb.get()
        buf = bytearray(65)
        try: fcntl.ioctl(self.ctl, HIDIOCGFEATURE(65), buf)
        except (TimeoutError, OSError): return b""      # teclado ocupado (ex.: recebendo imagem)
        return bytes(buf[1:])
    def _cmd(self, cc, nn, dados: bytes = b"", ler=True):
        self._set(bytes([4, 0x18]))
        self._set(bytes([4, cc, 0, 0, 0, 0, 0, 0, nn, 0, 0, 0]))
        for i in range(0, len(dados), 64):
            self._set(dados[i:i + 64].ljust(64, b"\0"), esperar=False)   # dados não devolvem status 01
            time.sleep(0.05)
        self._fim()

    def _fim(self, ler=True):
        """Todo comando termina com 04 02 (aplicar). Sem isso o teclado fica esperando."""
        self._set(bytes([4, 0x02]))

    # --- luz por efeito ---
    def efeito(self, efeito, r=254, g=0, b=0, colorful=False, brilho=5, velocidade=3, direcao=0):
        e = EFEITOS[efeito] if isinstance(efeito, str) else int(efeito)
        c = lambda v: max(0, min(254, int(v)))
        brilho = max(1, min(5, brilho)); velocidade = max(1, min(5, velocidade))
        d = bytearray(64)
        d[0] = e; d[1], d[2], d[3] = c(r), c(g), c(b); d[8] = 1 if colorful else 0
        d[9], d[10], d[11] = brilho, velocidade, direcao; d[14], d[15] = 0xAA, 0x55
        self._cmd(0x13, 1, bytes(d))

    # --- cor por tecla ---
    @staticmethod
    def indice(linha, coluna): return 1 + 18 * linha + coluna
    def teclas(self, cores: dict):
        """cores: {índice_da_tecla: (r, g, b)}; teclas ausentes ficam apagadas. Use TECLAS_VALIDAS."""
        ent = b""
        for k in TECLAS_VALIDAS:
            r, g, b = cores.get(k, (0, 0, 0))
            ent += bytes([k, min(254, r), min(254, g), min(254, b)])
        self._cmd(0x20, 8, ent.ljust(512, b"\0"))
    def todas(self, r, g, b): self.teclas({k: (r, g, b) for k in TECLAS_VALIDAS})

    # --- configuração ---
    def config(self, resposta=1, sleep=2, bloq_win=False, bloq_altf4=False, bloq_alttab=False):
        d = bytearray(64)
        d[1] = 1; d[2] = int(bloq_alttab); d[3] = int(bloq_altf4); d[4] = int(bloq_win)
        d[6] = sleep; d[8] = max(0, min(5, resposta))    # byte 8: '2 Level' do programa = 1
        d[62], d[63] = 0xAA, 0x55                        # rodapé: sem ele o teclado aceita o pacote mas não aplica
        self._cmd(0x17, 1, bytes(d))

    def quadro(self, cores: dict):
        """Modo rápido para animação: manda só a tabela ao vivo (04 20 + 8 blocos + 04 02).
        Só envia os dados depois que o teclado aceita o cabeçalho (repete o cabeçalho se não aceitar); se não aceitar, pula o quadro."""
        tab = bytearray(512)
        for n, k in enumerate(TECLAS_VALIDAS):
            r, g, b = cores.get(k, (0, 0, 0)); tab[4 * n:4 * n + 4] = bytes((k, r, g, b))
        aceito = False
        for _n in range(6):
            self._set(bytes([4, 0x20, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0]), esperar=False)
            if self._pronto(limite=0.05, passo=0.010, eco=b"\x04\x20"): aceito = True; break
            time.sleep(0.004)
        if not aceito: return False
        # Ritmo medido no programa oficial: ~3 ms entre blocos e ~8 ms antes do 04 02. Mandando tudo colado, o teclado
        # às vezes perde um bloco; aí lê o "04 02 00 00" como o 8º bloco (= tecla 4, o F3, na cor 2,0,0: apagada)
        # e fica ~2 s esperando o fechamento do quadro.
        for i in range(8):
            self._set(bytes(tab[i * 64:(i + 1) * 64]), esperar=False); time.sleep(0.003)
        time.sleep(0.006)
        # Fecha o quadro e repete o 04 02 se o "feito" (04 02 00 01) não vier em ~30 ms. Não dá para confiar no
        # "04 02 00 ff": ele aparece tanto com o fechamento em andamento quanto com o 04 02 lido como dado
        # (testado: esperar no ff traz de volta os apagões de 2 s do F3).
        for _n in range(3):
            self._set(bytes([4, 0x02]), esperar=False)
            if self._pronto(limite=0.03, passo=0.006, eco=b"\x04\x02"): break
        return True

    def perfil(self, cores: dict):
        """Grava o perfil personalizado (fica na memória do teclado). cores = {índice: (r,g,b)}, valores 0-255.
        CC=0x23, 9 blocos: 144 entradas [índice R G B] (posição = índice da tecla), rodapé aa 55 no final."""
        tab = bytearray(576)
        for k in TECLAS_VALIDAS:
            r, g, b = cores.get(k, (0, 0, 0)); tab[4 * k:4 * k + 4] = bytes((k, r, g, b))
        tab[574:576] = b"\xaa\x55"
        self._cmd(0x23, 9, bytes(tab))

    def modo_personalizado(self, brilho=5):
        """Efeito 0x80: mostra o perfil personalizado guardado no teclado."""
        d = bytearray(64); d[0] = 0x80; d[9] = max(1, min(5, brilho)); d[14:16] = b"\xaa\x55"
        self._cmd(0x13, 1, bytes(d))

    def relogio(self, t=None):
        t = time.localtime(t)
        d = bytearray(64)
        d[1] = 1; d[2] = 0x5A; d[3:9] = bytes([t.tm_year - 2000, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec])   # confirmado na captura: 00 01 5a ano mês dia h m s
        d[10] = (t.tm_wday + 1) % 7      # sábado = 6 (visto na captura de 28/11/2026); domingo = 0 (suposição)
        d[62], d[63] = 0xAA, 0x55
        self._cmd(0x28, 1, bytes(d))

    # --- tela ---
    def tela(self, quadros, atraso=50, progresso=None):
        """quadros: lista de bytes RGB565 little-endian de 240x135 (64800 B cada)."""
        n = len(quadros)
        if not 1 <= n <= 255: raise ValueError("1 a 255 quadros")
        for q in quadros:
            if len(q) != 240 * 135 * 2: raise ValueError("cada quadro deve ter 64800 bytes (240x135 RGB565)")
        cab = (bytes([n]) + bytes([atraso]) * n).ljust(256, b"\xff")
        corpo = cab + b"".join(quadros)
        blocos = -(-len(corpo) // 4096)
        corpo = corpo.ljust(blocos * 4096, b"\xff")
        self._set(bytes([4, 0x18]))
        self._set(bytes([4, 0x72, 4, 0, 0, 0, 0, 0, blocos & 255, blocos >> 8]))
        if self._dados is None: self._dados = os.open(achar(2), os.O_RDWR)
        for i in range(blocos):
            os.write(self._dados, b"\0" + corpo[i * 4096:(i + 1) * 4096])   # 0 = sem ID de relatório
            self._ack(i)            # o teclado grava o bloco e confirma com 64 B: 01 5a 02 ...
            if progresso: progresso(i + 1, blocos)
        self._fim()

    def _ack(self, i, espera=3.0):
        import select
        pronto, _w, _x = select.select([self._dados], [], [], espera)
        if not pronto: raise TimeoutError(_("o teclado não confirmou o bloco {i}").format(i=i))
        r = os.read(self._dados, 64)
        if r[:3] != b"\x01\x5a\x02": raise IOError(_("confirmação inesperada no bloco {i}:").format(i=i) + " " + r[:8].hex(' '))

def _teclas_validas():
    # linhas de 18 posições; faixas observadas na captura do programa oficial
    faixas = [(1, 13), (19, 34), (37, 52), (55, 70), (73, 88), (91, 106), (112, 113), (115, 123)]
    return [k for a, b in faixas for k in range(a, b + 1)]
TECLAS_VALIDAS = _teclas_validas()

def rgb565(r, g, b):
    v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    return struct.pack("<H", v)

if __name__ == "__main__":
    a = sys.argv
    with Teclado() as t:
        if len(a) >= 2 and a[1] == "efeito":
            nome = a[2]; r, g, b = (int(x) for x in a[3:6]) if len(a) >= 6 else (254, 0, 0)
            t.efeito(nome, r, g, b, colorful=(len(a) > 6 and a[6] == "colorful"))
        elif len(a) >= 2 and a[1] == "todas":
            t.todas(*[int(x) for x in a[2:5]])
        else:
            print(__doc__)
