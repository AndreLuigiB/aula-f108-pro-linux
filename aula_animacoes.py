"""Animações em tempo real para o AULA F108 Pro: o computador calcula cada quadro e o envia pelo modo rápido (Teclado.quadro).
Cada animação recebe um contexto `c` e devolve {índice da tecla: (r, g, b)}. Tem animações reativas às teclas apertadas."""
import colorsys, math, os, select, struct, subprocess, threading, time
from i18n import _
import luzes_estado
from PIL import Image
import aula_f108 as aula
import aula_teclas as teclas_nomes


def _esc(cor, f):
    return tuple(int(max(0, min(255, x * f))) for x in cor)

def _hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (r * 255, g * 255, b * 255)

def _ruido(k, n=0):
    return ((k * 2654435761 + n * 40503) % 1000) / 1000.0

def _mistura(a, b, f):
    return tuple(a[i] * (1 - f) + b[i] * f for i in range(3))

def _soma(a, b):
    return tuple(min(255, a[i] + b[i]) for i in range(3))



class Ctx:
    """Estado passado às animações a cada quadro."""
    def __init__(self, pos):
        self.pos = pos                   # {índice: (x, y)} em unidades de tecla (layout real)
        self.t = 0.0                     # segundos desde o início
        self.cor = (255, 0, 0)           # cor principal
        self.cor2 = (0, 0, 0)            # cor de fundo / segunda cor
        self.veloc = 1.0                 # multiplicador de velocidade
        self.brilho = 1.0                # 0..1
        self.toques = []                 # [(instante, índice)] das teclas apertadas recentemente
        self.audio = None                # objeto Audio quando a animação é musical
        self.geom = {}                   # {índice: (x, y, largura, altura)} em unidades de tecla
        self.tela_img = None             # último quadro da tela (PIL.Image) quando a animação espelha a tela
        self.estado = {}                 # memória entre quadros (suavização)


def arcoiris(c):
    return {k: _esc(_hsv(x / 22.5 - c.t * 0.25 * c.veloc), c.brilho) for k, (x, y) in c.pos.items()}

def respiracao(c):
    f = (1 - math.cos(c.t * 2 * math.pi * 0.35 * c.veloc)) / 2
    cor = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return {k: cor for k in c.pos}

def onda_duas_cores(c):
    r = {}
    for k, (x, y) in c.pos.items():
        f = (1 + math.sin(x * 0.55 - c.t * 3.0 * c.veloc)) / 2
        r[k] = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return r

def chuva(c):
    r = {}
    cauda = 3.2
    for k, (x, y) in c.pos.items():
        col = int(x)
        cabeca = (c.t * 3.0 * c.veloc + _ruido(col) * 11) % 10 - 1.5
        d = cabeca - y
        f = (1 - d / cauda) if 0 <= d < cauda else 0.0
        r[k] = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return r

def fogo(c):
    r = {}
    for k, (x, y) in c.pos.items():
        base = y / 5.5
        pisca = 0.5 + 0.5 * math.sin(x * 2.3 + c.t * 7 * c.veloc + math.sin(c.t * 2.7 + x) * 2)
        v = max(0.0, min(1.0, base * 1.25 - (1 - pisca) * 0.55))
        r[k] = _esc((255 * v, 150 * v * v, 25 * v ** 3), c.brilho)
    return r

def estrelas(c):
    r = {}
    for k in c.pos:
        fase = _ruido(k) * 6.283; vel = 0.5 + _ruido(k, 1) * 1.5
        f = max(0.0, math.sin(c.t * vel * 2.0 * c.veloc + fase)) ** 8
        r[k] = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return r

def reativa_brilho(c):
    """A tecla apertada acende com a cor e vai apagando."""
    dur = 1.4 / c.veloc
    r = {k: _esc(c.cor2, c.brilho) for k in c.pos}
    for tt, idx in c.toques:
        f = 1 - (c.t - tt) / dur
        if f > 0 and idx in r: r[idx] = _soma(r[idx], _esc(c.cor, f * c.brilho))
    return r

def reativa_ondas(c):
    """Uma onda de cor sai da tecla apertada e se espalha pelo teclado."""
    r = {k: _esc(c.cor2, c.brilho) for k in c.pos}
    for tt, idx in c.toques:
        if idx not in c.pos: continue
        age = c.t - tt; raio = age * 7 * c.veloc; vida = max(0.0, 1 - age / 1.8)
        x0, y0 = c.pos[idx]
        for k, (x, y) in c.pos.items():
            d = math.hypot(x - x0, y - y0)
            f = math.exp(-((d - raio) ** 2) / 0.6) * vida
            if f > 0.02: r[k] = _soma(r[k], _esc(c.cor, f * c.brilho))
    return r

def reativa_arcoiris(c):
    """Teclas apertadas acendem em arco-íris e apagam; o fundo fica na segunda cor."""
    dur = 1.6 / c.veloc
    r = {k: _esc(c.cor2, c.brilho) for k in c.pos}
    for tt, idx in c.toques:
        f = 1 - (c.t - tt) / dur
        if f > 0 and idx in r: r[idx] = _soma(r[idx], _esc(_hsv(tt * 0.37 + c.pos[idx][0] / 22.5), f * c.brilho))
    return r


BANDAS = 18

class Audio:
    """Captura o som que está tocando no computador (pw-record) e calcula o nível de 18 faixas de frequência (Goertzel)."""
    N = 512; TAXA = 16000
    def __init__(self, comando=None):
        """`comando` troca a origem do som (precisa entregar PCM s16 mono a 16 kHz na saída); o padrão é o som do computador."""
        self.niveis = [0.0] * BANDAS; self.graves = 0.0; self.volume = 0.0; self.batida = 0.0; self._media = 0.0; self._ult_batida = 0.0
        self._pico = [1e-9] * BANDAS; self._pvol = 1e-9; self._parar = False
        fmin, fmax = 50.0, 6500.0
        self._coef = []
        for i in range(BANDAS):
            f = fmin * (fmax / fmin) ** ((i + 0.5) / BANDAS)
            self._coef.append(2 * math.cos(2 * math.pi * round(f * self.N / self.TAXA) / self.N))
        self._janela = [0.5 - 0.5 * math.cos(2 * math.pi * n / (self.N - 1)) for n in range(self.N)]
        self.proc = subprocess.Popen(comando or ["pw-record", "-P", "{ stream.capture.sink=true }", "--rate", str(self.TAXA),
                                                 "--channels", "1", "--format", "s16", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.th = threading.Thread(target=self._laco, daemon=True); self.th.start()

    def _laco(self):
        n = self.N
        while not self._parar:
            dados = self.proc.stdout.read(2 * n)
            if not dados or len(dados) < 2 * n: break
            x = [a * w for a, w in zip(struct.unpack("<%dh" % n, dados), self._janela)]
            vol = math.sqrt(sum(v * v for v in x) / n)
            self._pvol = max(vol, self._pvol * 0.995); self.volume = min(1.0, vol / self._pvol) if vol > 30 else 0.0
            for i, co in enumerate(self._coef):
                s1 = s2 = 0.0
                for v in x:
                    s0 = v + co * s1 - s2; s2, s1 = s1, s0
                mag = math.sqrt(max(0.0, s1 * s1 + s2 * s2 - co * s1 * s2))
                self._pico[i] = max(mag, self._pico[i] * 0.995)
                alvo = min(1.0, mag / self._pico[i]) ** 1.5 if mag > 2000 else 0.0
                self.niveis[i] = alvo if alvo > self.niveis[i] else self.niveis[i] * 0.8 + alvo * 0.2
            self.graves = max(self.niveis[:4])
            self._media = self._media * 0.93 + self.graves * 0.07
            agora = time.monotonic()
            if self.graves > self._media * 1.35 + 0.12 and agora - self._ult_batida > 0.18:
                self.batida = 1.0; self._ult_batida = agora
            else: self.batida *= 0.82

    def fechar(self):
        self._parar = True
        try: self.proc.terminate()
        except OSError: pass

def musica_barras(c):
    """Barras de espectro que sobem de baixo para cima; verde embaixo, vermelho no topo."""
    r = {}
    for k, (x, y) in c.pos.items():
        banda = min(BANDAS - 1, int(x / 22.6 * BANDAS)); nivel = c.audio.niveis[banda] if c.audio else 0
        altura = nivel * 6.2
        if 5.9 - y <= altura: r[k] = _esc(_hsv(0.33 * (1 - min(1.0, (5.9 - y) / 6.2))), c.brilho)
        else: r[k] = _esc(c.cor2, c.brilho)
    return r

def musica_pulso(c):
    f = c.audio.graves if c.audio else 0.0
    cor = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return {k: cor for k in c.pos}

def musica_arcoiris(c):
    f = 0.15 + 0.85 * (c.audio.volume if c.audio else 0.0)
    return {k: _esc(_hsv(x / 22.5 - c.t * 0.25 * c.veloc), c.brilho * f) for k, (x, y) in c.pos.items()}


def musica_colunas(c):
    """Colunas coloridas (uma cor por faixa de frequência) que sobem com o volume."""
    r = {}
    for k, (x, y) in c.pos.items():
        banda = min(BANDAS - 1, int(x / 22.6 * BANDAS)); nivel = c.audio.niveis[banda] if c.audio else 0
        r[k] = _esc(_hsv(banda / BANDAS), c.brilho) if 5.9 - y <= nivel * 6.2 else _esc(c.cor2, c.brilho)
    return r

def musica_batida(c):
    """Flash na cor principal a cada batida (bumbo); o fundo volta suavemente."""
    f = c.audio.batida if c.audio else 0.0
    cor = _esc(_mistura(c.cor2, c.cor, f), c.brilho)
    return {k: cor for k in c.pos}

def musica_ondas_batida(c):
    """Cada batida dispara uma onda de cor que sai do centro do teclado."""
    r = {k: _esc(c.cor2, c.brilho) for k in c.pos}
    est = c.estado
    if c.audio and c.audio.batida > 0.95: est.setdefault("ondas", []).append(c.t)
    ondas = [t0 for t0 in est.get("ondas", []) if c.t - t0 < 1.6]; est["ondas"] = ondas
    for t0 in ondas:
        raio = (c.t - t0) * 9 * c.veloc; vida = 1 - (c.t - t0) / 1.6
        for k, (x, y) in c.pos.items():
            d = math.hypot((x - 11.25) * 0.8, (y - 3.1) * 1.4)
            f = math.exp(-((d - raio) ** 2) / 1.2) * vida
            if f > 0.02: r[k] = _soma(r[k], _esc(_hsv(t0 * 0.3 + d * 0.05), f * c.brilho))
    return r

def espelho_tela(c):
    """Cada tecla mostra a cor média da área da tela que fica na mesma posição (efeito 'ambilight')."""
    img = c.tela_img
    if img is None: return {k: (0, 0, 0) for k in c.pos}
    W, H = img.size; r = {}; ant = c.estado.setdefault("cores", {})
    for k, (x, y, w, h) in c.geom.items():
        x0 = max(0, int(x / 22.5 * W)); y0 = max(0, int(y / 6.25 * H))
        x1 = min(W, max(x0 + 1, int((x + w) / 22.5 * W))); y1 = min(H, max(y0 + 1, int((y + h) / 6.25 * H)))
        pr, pg, pb = img.crop((x0, y0, x1, y1)).resize((1, 1), Image.BOX).getpixel((0, 0))
        hh, ss, vv = colorsys.rgb_to_hsv(pr / 255, pg / 255, pb / 255)
        # A imagem da tela tem correção de gama (sRGB) e o LED é linear: mandando o valor direto, um fundo cinza-escuro
        # (ex.: 30/255) acendia a tecla a ~16% e parecia branco forte. vv ** 2.2 converte para luz linear, como a tela faz:
        # o preto fica apagado e os cinzas escuros viram um branco bem fraco. As cores vivas (vv perto de 1) não mudam.
        nr, ng, nb = colorsys.hsv_to_rgb(hh, min(1.0, ss * 1.35), vv ** 2.2)           # realça um pouco a saturação para o LED
        novo = (nr * 255, ng * 255, nb * 255)
        antigo = ant.get(k, novo)
        mix = tuple(antigo[i] * 0.4 + novo[i] * 0.6 for i in range(3)); ant[k] = mix     # suaviza para não piscar
        r[k] = _esc(mix, c.brilho)
    return r


ANIMACOES = {
    "Arco-íris (onda)": (arcoiris, None),
    "Respiração": (respiracao, None),
    "Onda de duas cores": (onda_duas_cores, None),
    "Chuva": (chuva, None),
    "Fogo": (fogo, None),
    "Estrelas cintilando": (estrelas, None),
    "Reativa: brilho ao digitar": (reativa_brilho, 'teclas'),
    "Reativa: ondas ao digitar": (reativa_ondas, 'teclas'),
    "Reativa: arco-íris ao digitar": (reativa_arcoiris, 'teclas'),
    "Música: barras de espectro": (musica_barras, 'musica'),
    "Música: pulso de graves": (musica_pulso, 'musica'),
    "Música: arco-íris pelo volume": (musica_arcoiris, 'musica'),
    "Música: colunas coloridas": (musica_colunas, 'musica'),
    "Música: flash na batida": (musica_batida, 'musica'),
    "Música: ondas na batida": (musica_ondas_batida, 'musica'),
    "Espelhar a tela (ambilight)": (espelho_tela, 'tela'),
}


class LeitorTeclas:
    """Lê as teclas apertadas (hidraw da interface 0) e devolve os índices de luz delas."""
    def __init__(self):
        self.fd = os.open(aula.achar(0), os.O_RDONLY | os.O_NONBLOCK)
        self.usage_para_indice = {}
        for k, (u, b) in teclas_nomes.mapa().items():
            self.usage_para_indice[(u, b)] = int(k)
        self.antes_teclas, self.antes_mod = set(), 0

    def novos(self):
        saida = []
        while select.select([self.fd], [], [], 0)[0]:
            try: d = os.read(self.fd, 64)
            except BlockingIOError: break
            if len(d) < 8: continue
            teclas = {x for x in d[2:8] if x}
            for u in teclas - self.antes_teclas:
                i = self.usage_para_indice.get((u, -1))
                if i: saida.append(i)
            novos_mod = d[0] & ~self.antes_mod
            for b in range(8):
                if novos_mod >> b & 1:
                    i = self.usage_para_indice.get((0, b))
                    if i: saida.append(i)
            self.antes_teclas, self.antes_mod = teclas, d[0]
        return saida

    def fechar(self):
        os.close(self.fd)


PREFIXO_PROPRIA = "★ "          # como as animações criadas pelo usuário aparecem na lista

def nomes_disponiveis():
    """Animações embutidas + as criadas pelo usuário (aula_criador)."""
    import aula_criador
    return list(ANIMACOES) + [PREFIXO_PROPRIA + n for n in aula_criador.listar()]

def _resolver(p):
    """(funcao, tipo, fonte) para os parâmetros p. Aceita uma embutida, uma salva ("★ nome") ou p["definicao"] (teste ao vivo do editor)."""
    if p.get("definicao") is not None:
        import aula_criador
        return aula_criador.construir(p["definicao"])
    nome = p["nome"]
    if nome in ANIMACOES: return (*ANIMACOES[nome], None)
    import aula_criador
    return aula_criador.construir(aula_criador.carregar(nome[len(PREFIXO_PROPRIA):] if nome.startswith(PREFIXO_PROPRIA) else nome))


def rodar(t, pos, parametros, parar, ao_status=None, fps=20, geom=None):
    """Laço da animação. `parametros()` devolve um dict com nome, cor, cor2, veloc, brilho; `parar()` diz se deve parar.
    Com a chave "definicao" (e "versao", que muda a cada edição) roda uma animação do editor sem precisar salvar."""
    ctx = Ctx(pos); ctx.geom = geom or {k: (x - 0.5, y - 0.5, 1.0, 1.0) for k, (x, y) in pos.items()}
    leitor = None; captura = None; atual = None
    inicio = time.monotonic(); proximo = inicio; n = 0; marca = inicio
    try:
        t.efeito("estatico", 0, 0, 0, brilho=5, velocidade=3); time.sleep(0.6)   # fundo preto, como o programa oficial faz antes dos quadros
        if hasattr(t, "usar_usb_direto"): t.usar_usb_direto()      # quadros pelo usbfs: pedido perdido custa ~0,1 s, não 5 s (ver aula_f108.UsbDireto)
        while not parar():
            p = parametros()
            chave = (p["nome"], p.get("versao"))
            if atual is None or atual[0] != chave:
                funcao, tipo, fonte = _resolver(p)
                if captura: captura.parar(); captura = None; ctx.tela_img = None
                ctx.estado = {}; atual = (chave, funcao, tipo, fonte)
            _, funcao, tipo, fonte = atual
            if tipo == "musica" and ctx.audio is None:
                try: ctx.audio = (p.get("fonte_audio") or Audio)()          # "fonte_audio": usado nos testes (som vindo de um arquivo)
                except OSError: ctx.audio = None
            if tipo == "tela" and captura is None:
                if fonte: captura = fonte()
                else:
                    import aula_tela
                    captura = aula_tela.CapturaTela()
                captura.iniciar(ao_status); inicio = time.monotonic(); proximo = inicio; marca = inicio; n = 0
            if tipo == "teclas" and leitor is None:
                try: leitor = LeitorTeclas()
                except OSError: leitor = None
            ctx.t = time.monotonic() - inicio
            ctx.cor, ctx.cor2, ctx.veloc, ctx.brilho = p["cor"], p["cor2"], p["veloc"], p["brilho"]
            if captura:
                q = captura.quadro()
                if q is not None: ctx.tela_img = q
            if leitor:
                for idx in leitor.novos(): ctx.toques.append((ctx.t, idx))
            for idx in p.get("toques_simulados", lambda: [])(): ctx.toques.append((ctx.t, idx))     # usado nos testes automáticos
            ctx.toques = [x for x in ctx.toques if ctx.t - x[0] < 4.5][-40:]
            cores = funcao(ctx)
            if t.quadro(cores) is not False: n += 1
            m, pk = luzes_estado.resumo(cores, len(pos)); luzes_estado.publicar("animacao", m, pk, nome=p["nome"], intervalo=0.2)   # para a lâmpada acompanhar
            agora = time.monotonic()
            if ao_status and agora - marca >= 1.0:
                ao_status(_("Animação '{nome}' rodando a {fps} quadros/s.").format(nome=_(p["nome"]), fps=f"{n / (agora - marca):.0f}")); n = 0; marca = agora
            proximo += 1.0 / fps
            atraso = proximo - time.monotonic()
            if atraso > 0: time.sleep(atraso)
            else: proximo = time.monotonic()
    finally:
        if leitor: leitor.fechar()
        if ctx.audio: ctx.audio.fechar()
        if captura: captura.parar()
        try: t.modo_personalizado(5)         # volta ao perfil guardado no teclado
        except OSError: pass
