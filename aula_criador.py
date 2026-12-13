"""Animações criadas pelo usuário para o AULA F108 Pro (sem interface: só o motor e o armazenamento).

Três tipos, cada um guardado como um arquivo JSON em ~/.config/aula-animacoes/:
  "reativa": um fundo (cor única, arco-íris, respiração, degradê, apagado) + uma reação a cada tecla apertada
             (a tecla acende, onda, explosão, linha, coluna, cruz, X, varredura, cometa; com rastro opcional).
  "quadros": uma lista de quadros pintados tecla por tecla, cada um com a sua duração (corte seco ou transição suave).
  "video":   um arquivo de vídeo, GIF ou imagem espelhado no teclado (cada tecla mostra a cor da área correspondente).
  "musica":  o som que está tocando no computador desenha uma forma (barras, medidor, círculo, pulso…) com a regra de cor
             escolhida, e cada batida pode disparar uma reação.
  "texto":   um texto que o teclado "digita" sozinho: acende a tecla de cada caractere, no ritmo e com a regra de cor escolhidos.

construir(definicao) devolve (funcao, tipo, fonte), no mesmo formato das animações embutidas de aula_animacoes:
funcao(ctx) -> {índice da tecla: (r, g, b)}; tipo = None, "teclas" ou "tela"; fonte() cria a origem de imagem (ou None)."""
import json, math, os, re, time
from i18n import _

PASTA = os.path.expanduser("~/.config/aula-animacoes")
LARGURA_TECLADO, ALTURA_TECLADO = 22.5, 6.25          # em unidades de tecla (mesmo layout do aplicativo)
CENTRO = (LARGURA_TECLADO / 2, ALTURA_TECLADO / 2)

FUNDOS = [("cor", "Cor única"), ("arcoiris", "Arco-íris em movimento"), ("respirar", "Respiração (cor 1 ↔ cor 2)"),
          ("degrade", "Degradê (cor 1 → cor 2)"), ("apagado", "Apagado")]
FORMAS = [("tecla", "A tecla acende e apaga"), ("onda", "Onda circular a partir da tecla"), ("explosao", "Explosão (disco que cresce)"),
          ("linha", "Linha que corre pela fileira"), ("coluna", "Coluna que corre para cima e para baixo"),
          ("cruz", "Cruz (fileira + coluna)"), ("x", "X (diagonais a partir da tecla)"), ("varredura", "Varredura do teclado inteiro"),
          ("cometa", "Cometa que viaja até a tecla")]
CORES_REACAO = [("fixa", "Cor fixa"), ("arcoiris", "Arco-íris (muda a cada toque)"), ("aleatoria", "Aleatória"), ("posicao", "Conforme a posição da tecla")]
ORIGENS = [("ultima", "Da última tecla apertada"), ("centro", "Do centro do teclado"), ("esquerda", "Da borda esquerda"),
           ("direita", "Da borda direita"), ("aleatoria", "De um ponto aleatório")]

PADRAO_REATIVA = {"tipo": "reativa", "nome": "", "fundo": {"modo": "cor", "cor": [0, 0, 90], "cor2": [0, 0, 0]},
                  "reacao": {"forma": "onda", "cor": "fixa", "rgb": [255, 255, 255], "veloc": 1.0, "tamanho": 1.0, "duracao": 1.5, "rastro": 0.0, "origem": "ultima"}}
PADRAO_QUADROS = {"tipo": "quadros", "nome": "", "suave": False, "quadros": [{"cores": {}, "ms": 300}]}
PADRAO_VIDEO = {"tipo": "video", "nome": "", "arquivo": ""}
FORMAS_MUSICA = [("barras", "Barras de espectro (de baixo para cima)"), ("barras_cima", "Barras de cima para baixo"),
                 ("barras_centro", "Barras a partir da fileira do meio"), ("linhas", "Linhas horizontais (uma faixa de som por fileira)"),
                 ("colunas", "Colunas que brilham conforme a faixa de som"), ("vu", "Medidor de volume (enche da esquerda)"),
                 ("vu_centro", "Medidor de volume a partir do centro"), ("disco", "Círculo que cresce do centro com o volume"),
                 ("pulso", "Teclado inteiro pulsa com os graves"), ("cintilar", "Teclas cintilam conforme o volume")]
CORES_MUSICA = [("fixa", "Cor fixa (cor 1)"), ("degrade", "Degradê (cor 1 → cor 2)"),
                ("frequencia", "Arco-íris pelas frequências (graves → agudos)"), ("nivel", "Pela intensidade (cor 1 fraco → cor 2 forte)"),
                ("tempo", "Arco-íris que gira com o tempo"), ("batida", "Muda de cor a cada batida")]
# regras antigas, trocadas pelo "degrade" com direção: continuam funcionando em animações salvas antes
REGRAS_ANTIGAS = {"altura": ("vertical", "borda2"), "lados": ("horizontal", "borda1")}
BATIDAS = [("nada", "Nada"), ("flash", "Clarão no teclado inteiro"), ("onda", "Onda a partir do centro"),
           ("onda_aleatoria", "Onda a partir de um ponto aleatório"), ("x", "X a partir do centro"), ("varredura", "Varredura a partir do centro")]
PADRAO_MUSICA = {"tipo": "musica", "nome": "", "fundo": {"modo": "apagado", "cor": [0, 0, 40], "cor2": [0, 0, 0]},
                 "forma": "barras", "regra": "degrade", "direcao_cor": "vertical", "origem_cor": "borda2", "rgb": [0, 255, 0], "rgb2": [255, 0, 0], "batida": "nada", "rgb_batida": [255, 255, 255],
                 "sensibilidade": 1.0, "suavizar": 0.5, "espelhar": False}
REGRAS_TEXTO = [("fixa", "Cor fixa (cor 1)"), ("arcoiris", "Arco-íris ao longo do texto"), ("palavra", "Uma cor por palavra"),
                ("vogais", "Vogais na cor 1, o resto na cor 2"), ("letra", "Conforme a letra (A vermelho … Z violeta)"),
                ("posicao", "Conforme a posição da tecla"), ("aleatoria", "Aleatória")]
MANTER = [("apagar", "Apagam logo depois"), ("palavra", "Ficam acesas até o fim da palavra"), ("texto", "Ficam acesas até o fim do texto")]
PADRAO_TEXTO = {"tipo": "texto", "nome": "", "texto": "Ola mundo", "fundo": {"modo": "cor", "cor": [0, 0, 60], "cor2": [0, 0, 0]},
                "regra": "arcoiris", "rgb": [255, 255, 255], "rgb2": [0, 160, 255], "manter": "palavra", "ritmo": 5.0, "irregular": True,
                "shift": True, "pausa": 1.5,
                "reacao": {"forma": "tecla", "veloc": 1.0, "tamanho": 1.0, "duracao": 0.9, "rastro": 0.0, "origem": "ultima"}}


# ---------- armazenamento ----------
def _arquivo(nome):
    limpo = re.sub(r"[^\w\- ]+", "_", nome.strip(), flags=re.UNICODE).strip() or "sem nome"
    return os.path.join(PASTA, limpo + ".json")

def listar():
    """Nomes das animações salvas, em ordem alfabética."""
    nomes = []
    try: arquivos = sorted(os.listdir(PASTA))
    except OSError: return []
    for a in arquivos:
        if not a.endswith(".json"): continue
        try: nomes.append(json.load(open(os.path.join(PASTA, a)))["nome"])
        except (OSError, ValueError, KeyError): pass
    return sorted(nomes, key=str.lower)

def carregar(nome):
    return json.load(open(_arquivo(nome)))

def salvar(definicao):
    if not definicao.get("nome", "").strip(): raise ValueError("a animação precisa de um nome")
    os.makedirs(PASTA, exist_ok=True)
    json.dump(definicao, open(_arquivo(definicao["nome"]), "w"), ensure_ascii=False)
    return _arquivo(definicao["nome"])

def excluir(nome):
    try: os.remove(_arquivo(nome))
    except OSError: pass


# ---------- utilidades de cor ----------
def _hsv(h, s=1.0, v=1.0):
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (r * 255, g * 255, b * 255)

def _mistura(a, b, f):
    f = 0.0 if f < 0 else 1.0 if f > 1 else f
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)

def _final(cor, brilho):
    return tuple(int(max(0, min(255, x * brilho))) for x in cor)

def _acaso(a, b=0):
    """Número pseudoaleatório estável em [0, 1) a partir de dois valores."""
    x = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return x - math.floor(x)

def _faixa(d, largura):
    """1 no centro da faixa, caindo suavemente a 0 em `largura`."""
    d = abs(d)
    return 0.0 if d >= largura else 1.0 - (d / largura) ** 2


# ---------- degradês ----------
# Todo degradê tem direção (horizontal/vertical) e ponto de partida: uma borda, a outra ou o centro.
# "borda1" = esquerda (horizontal) ou topo (vertical); "borda2" = direita ou base. A cor 1 fica no ponto de partida.
DIRECOES = [("horizontal", "Horizontal"), ("vertical", "Vertical")]
ORIGENS_DEGRADE = {"horizontal": [("borda1", "Da esquerda"), ("borda2", "Da direita"), ("centro", "Do centro")],
                   "vertical": [("borda1", "De cima"), ("borda2", "De baixo"), ("centro", "Do centro")]}

def fracao_degrade(fx, fy, direcao="horizontal", origem="borda1"):
    """Quanto da cor 2 entra num ponto (fx, fy de 0 a 1 no teclado): 0 no ponto de partida, 1 no lado oposto."""
    p = fy if direcao == "vertical" else fx
    p = 0.0 if p < 0 else 1.0 if p > 1 else p
    if origem == "borda2": return 1.0 - p
    if origem == "centro": return min(1.0, abs(p - 0.5) * 2)
    return p

def normalizar(pos):
    """{índice: (fx, fy)} de 0 a 1, da primeira à última tecla em cada eixo (o degradê vai de ponta a ponta)."""
    xs = [x for x, _ in pos.values()] or [0.0]; ys = [y for _, y in pos.values()] or [0.0]
    x0, y0 = min(xs), min(ys); lx, ly = (max(xs) - x0) or 1.0, (max(ys) - y0) or 1.0
    return {k: ((x - x0) / lx, (y - y0) / ly) for k, (x, y) in pos.items()}

def _norm(c):
    """normalizar(c.pos), calculado uma vez por animação."""
    n = c.estado.get("_norm")
    if n is None or len(n) != len(c.pos): n = c.estado["_norm"] = normalizar(c.pos)
    return n


# ---------- tipo "reativa" ----------
def _fundo(f, c):
    modo = f.get("modo", "cor"); cor = tuple(f.get("cor", (0, 0, 90))); cor2 = tuple(f.get("cor2", (0, 0, 0)))
    if modo == "apagado": return {k: (0, 0, 0) for k in c.pos}
    if modo == "arcoiris": return {k: _hsv(x / LARGURA_TECLADO - c.t * 0.25 * c.veloc) for k, (x, y) in c.pos.items()}
    if modo == "respirar":
        m = _mistura(cor2, cor, (1 - math.cos(c.t * 2 * math.pi * 0.35 * c.veloc)) / 2)
        return {k: m for k in c.pos}
    if modo == "degrade":
        direcao, origem = f.get("direcao", "horizontal"), f.get("origem", "borda1")
        return {k: _mistura(cor, cor2, fracao_degrade(fx, fy, direcao, origem)) for k, (fx, fy) in _norm(c).items()}
    return {k: cor for k in c.pos}

def _cor_do_toque(r, instante, x0):
    modo = r.get("cor", "fixa")
    if modo == "arcoiris": return _hsv(instante * 0.21)
    if modo == "aleatoria": return _hsv(_acaso(instante, 1.0))
    if modo == "posicao": return _hsv(x0 / LARGURA_TECLADO)
    return tuple(r.get("rgb", (255, 255, 255)))

def _origem(r, c, instante, idx):
    """Ponto de onde parte a forma viajante; fica guardado para o toque não 'pular' se outra tecla for apertada depois."""
    guardadas = c.estado.setdefault("origens", {})
    chave = (instante, idx)
    if chave not in guardadas:
        modo = r.get("origem", "ultima"); alvo = c.pos[idx]
        if modo == "centro": o = CENTRO
        elif modo == "esquerda": o = (-1.5, alvo[1])
        elif modo == "direita": o = (LARGURA_TECLADO + 1.5, alvo[1])
        elif modo == "aleatoria": o = (_acaso(instante, 2.0) * LARGURA_TECLADO, _acaso(instante, 3.0) * ALTURA_TECLADO)
        else:
            anteriores = [(t, i) for t, i in c.toques if t < instante and i in c.pos]
            o = c.pos[max(anteriores)[1]] if anteriores else c.estado.get("ultima_pos", CENTRO)
        guardadas[chave] = o
        for velha in [k for k in guardadas if c.t - k[0] > 6]: del guardadas[velha]
    c.estado["ultima_pos"] = c.pos[idx]
    return guardadas[chave]

ESTICA_Y = 1.35      # as fileiras ficam mais "longe" entre si do que as colunas, para as formas não ficarem achatadas

def rastro_de(r):
    """Rastro (0 = só a frente acesa … 1 = rastro longo). Definições antigas, sem o campo, mantêm a aparência que tinham."""
    v = r.get("rastro")
    if v is None: v = {"x": 1.0, "cometa": 0.3}.get(r.get("forma"), 0.0)
    return max(0.0, min(1.0, float(v)))

def _intensidades(r, c, instante, idx):
    """{índice: intensidade 0..1} da reação de um toque neste instante."""
    forma = r.get("forma", "onda"); tam = max(0.2, float(r.get("tamanho", 1.0)))
    veloc = max(0.05, float(r.get("veloc", 1.0))) * c.veloc
    dur = max(0.15, float(r.get("duracao", 1.5)))
    rastro = rastro_de(r)
    idade = c.t - instante
    if idade < 0: return {}
    x0, y0 = c.pos[idx]; saida = {}

    if forma == "cometa":
        ox, oy = _origem(r, c, instante, idx)
        dist = math.hypot(x0 - ox, (y0 - oy) * ESTICA_Y)
        viagem = min(1.6, max(0.2, dist / (16.0 * veloc)))
        if idade > viagem + dur: return {}
        p = min(1.0, idade / viagem); p = p * p * (3 - 2 * p)                    # acelera e freia
        px, py = ox + (x0 - ox) * p, oy + (y0 - oy) * p
        vida = 1.0 if idade <= viagem else max(0.0, 1 - (idade - viagem) / dur)
        cauda = (1.3 + 9.0 * rastro) * tam                                        # rastro = comprimento da cauda
        vx, vy = x0 - ox, y0 - oy; comp = math.hypot(vx, vy) or 1.0; ux, uy = vx / comp, vy / comp
        for k, (x, y) in c.pos.items():
            dx, dy = x - px, y - py
            ao_longo = -(dx * ux + dy * uy)                                       # quanto a tecla está atrás da cabeça
            lateral = abs(dx * uy - dy * ux) * ESTICA_Y
            if idade <= viagem:
                if -0.6 <= ao_longo <= cauda: f = _faixa(lateral, 0.8) * (1 - max(0.0, ao_longo) / cauda)
                else: f = 0.0
            else: f = _faixa(math.hypot(dx, dy * ESTICA_Y), 1.6 * tam) * vida
            if f > 0.02: saida[k] = f
        return saida

    if idade > dur: return {}
    vida = 1 - idade / dur
    if forma == "tecla": return {idx: vida}
    passo = 9.0 * veloc                       # velocidade da frente, em teclas por segundo
    raio = idade * passo
    grossura = 0.9 * tam
    t_rastro = rastro * 2.0 * dur             # por quanto tempo uma tecla fica acesa depois que a frente passa

    def frente(dist, largura, fator=1.0):
        """Intensidade de uma frente que está a `raio * fator` da tecla apertada, com o rastro atrás dela."""
        r_ = raio * fator
        f = _faixa(dist - r_, largura)
        if t_rastro > 0 and dist < r_: f = max(f, 1 - (r_ - dist) / (passo * fator) / t_rastro)
        return f

    for k, (x, y) in c.pos.items():
        dx, dy = x - x0, (y - y0) * ESTICA_Y
        if forma == "onda": f = frente(math.hypot(dx, dy), 1.1 * tam)
        elif forma == "explosao": f = 1.0 if math.hypot(dx, dy) <= raio else _faixa(math.hypot(dx, dy) - raio, 0.8)
        elif forma == "linha": f = _faixa(dy, grossura) * frente(abs(dx), 1.6)
        elif forma == "coluna": f = _faixa(dx, grossura) * frente(abs(dy), 1.2, 0.5)
        elif forma == "cruz": f = max(_faixa(dy, grossura) * frente(abs(dx), 1.6), _faixa(dx, grossura) * frente(abs(dy), 1.2, 0.5))
        elif forma == "x": f = _faixa(abs(dx) - abs(dy), grossura) * frente(max(abs(dx), abs(dy)), 1.3)
        elif forma == "varredura": f = frente(abs(x - x0), 1.2 * tam)
        else: f = 0.0
        f *= vida
        if f > 0.02: saida[k] = f
    return saida

def _reativa(d):
    fundo = d.get("fundo", {}); reacao = d.get("reacao", {})
    def funcao(c):
        base = _fundo(fundo, c)
        for instante, idx in c.toques:
            if idx not in c.pos: continue
            cor = _cor_do_toque(reacao, instante, c.pos[idx][0])
            for k, f in _intensidades(reacao, c, instante, idx).items():
                base[k] = _mistura(base[k], cor, f)
        return {k: _final(v, c.brilho) for k, v in base.items()}
    return funcao


# ---------- tipo "quadros" ----------
def _quadros(d):
    quadros = [({int(k): tuple(v) for k, v in q.get("cores", {}).items()}, max(20, int(q.get("ms", 300))) / 1000.0)
               for q in d.get("quadros", [])] or [({}, 0.3)]
    total = sum(dur for _, dur in quadros); suave = bool(d.get("suave"))
    def funcao(c):
        t = (c.t * c.veloc) % total
        for i, (cores, dur) in enumerate(quadros):
            if t < dur: break
            t -= dur
        if not suave: return {k: _final(cores.get(k, (0, 0, 0)), c.brilho) for k in c.pos}
        seguinte = quadros[(i + 1) % len(quadros)][0]; f = t / dur
        return {k: _final(_mistura(cores.get(k, (0, 0, 0)), seguinte.get(k, (0, 0, 0)), f), c.brilho) for k in c.pos}
    return funcao


# ---------- tipo "video" (vídeo, GIF ou imagem) ----------
class FonteImagem:
    """Imagem parada ou GIF animado como origem do espelhamento (mesma interface de aula_tela.CapturaTela)."""
    def __init__(self, arquivo): self.arquivo = arquivo; self.quadros = []; self.inicio = 0.0
    def iniciar(self, ao_status=None):
        from PIL import Image, ImageSequence
        import aula_tela
        img = Image.open(self.arquivo)
        for q in ImageSequence.Iterator(img):
            self.quadros.append((q.convert("RGB").resize((aula_tela.LARG, aula_tela.ALT)), max(20, q.info.get("duration", 100)) / 1000.0))
            if len(self.quadros) >= 600: break
        self.total = sum(dur for _, dur in self.quadros); self.inicio = time.monotonic()
        if ao_status: ao_status(_("Imagem carregada."))
    def quadro(self):
        if not self.quadros: return None
        t = (time.monotonic() - self.inicio) % self.total
        for img, dur in self.quadros:
            if t < dur: return img
            t -= dur
        return self.quadros[-1][0]
    def parar(self): self.quadros = []

EXT_IMAGEM = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")

def _video(d):
    import aula_animacoes
    arquivo = os.path.expanduser(d.get("arquivo", ""))
    def fonte():
        if arquivo.lower().endswith(EXT_IMAGEM): return FonteImagem(arquivo)
        import aula_tela
        return aula_tela.CapturaVideo(arquivo)
    return aula_animacoes.espelho_tela, fonte


# ---------- tipo "musica" ----------
def _degrau(v):
    """Borda suave: 0 abaixo de -0.5, 1 acima de +0.5."""
    return 0.0 if v <= -0.5 else 1.0 if v >= 0.5 else v + 0.5

def _musica(d):
    forma = d.get("forma", "barras"); regra = d.get("regra", "degrade"); fundo = d.get("fundo", {"modo": "apagado"})
    if regra in REGRAS_ANTIGAS: dir_cor, ori_cor = REGRAS_ANTIGAS[regra]; regra = "degrade"
    else: dir_cor, ori_cor = d.get("direcao_cor", "vertical"), d.get("origem_cor", "borda2")
    rgb = tuple(d.get("rgb", (0, 255, 0))); rgb2 = tuple(d.get("rgb2", (255, 0, 0))); rgb_bat = tuple(d.get("rgb_batida", (255, 255, 255)))
    batida = d.get("batida", "nada"); sens = max(0.1, float(d.get("sensibilidade", 1.0)))
    queda = 0.35 + 0.6 * max(0.0, min(1.0, float(d.get("suavizar", 0.5))))          # quanto do nível anterior sobra a cada quadro
    espelhar = bool(d.get("espelhar")); meio_x = LARGURA_TECLADO / 2; base_y = 5.75; meio_y = 3.25
    reacao_bat = {"forma": {"onda_aleatoria": "onda"}.get(batida, batida), "veloc": 1.3, "tamanho": 1.2, "duracao": 0.9}

    def funcao(c):
        a = c.audio; est = c.estado
        bruto = list(a.niveis) if a else [0.0] * 18
        nb = len(bruto)
        alvo = [min(1.0, v * sens) for v in bruto] + [min(1.0, (a.volume if a else 0.0) * sens), min(1.0, (a.graves if a else 0.0) * sens)]
        ant = est.get("niveis") or [0.0] * len(alvo)
        suave = [n if n > o else o * queda + n * (1 - queda) for n, o in zip(alvo, ant)]; est["niveis"] = suave
        niveis, volume, graves = suave[:nb], suave[nb], suave[nb + 1]
        if a and a.batida > 0.95 and c.t - est.get("ult_batida", -9.0) > 0.15:
            est["ult_batida"] = c.t; est["n_batidas"] = est.get("n_batidas", 0) + 1
            if batida in ("onda", "x", "varredura", "onda_aleatoria"):
                if batida == "onda_aleatoria": alvo_xy = (_acaso(c.t, 5.0) * LARGURA_TECLADO, _acaso(c.t, 6.0) * ALTURA_TECLADO)
                else: alvo_xy = CENTRO
                tecla = min(c.pos, key=lambda k: math.hypot(c.pos[k][0] - alvo_xy[0], c.pos[k][1] - alvo_xy[1]))
                est.setdefault("batidas", []).append((c.t, tecla))
        nbat = est.get("n_batidas", 0)
        por_fileira = [sum(niveis[i:i + 3]) / 3 for i in range(0, nb, 3)]                # 6 faixas largas, uma por fileira
        cint = est.setdefault("cintilar", {})
        base = _fundo(fundo, c); norm = _norm(c)
        for k, (x, y) in c.pos.items():
            fx = min(0.999, max(0.0, x / LARGURA_TECLADO))
            banda = min(nb - 1, int(abs(fx - 0.5) * 2 * nb)) if espelhar else min(nb - 1, int(fx * nb))
            nivel = niveis[banda]
            if forma == "barras": f = _degrau(nivel * 6.9 - (base_y - y) - 0.5)
            elif forma == "barras_cima": f = _degrau(nivel * 6.9 - y - 0.1)
            elif forma == "barras_centro": f = _degrau(nivel * 3.9 - abs(y - meio_y) - 0.5)
            elif forma == "linhas":
                nivel = por_fileira[min(len(por_fileira) - 1, max(0, int(round((base_y - y) / 1.08))))]
                f = _degrau(nivel * (meio_x + 1) - abs(x - meio_x) - 0.5) if espelhar else _degrau(nivel * (LARGURA_TECLADO + 1) - x - 0.1)
            elif forma == "colunas": f = nivel
            elif forma == "vu": nivel = volume; f = _degrau(volume * (LARGURA_TECLADO + 1) - x - 0.1)
            elif forma == "vu_centro": nivel = volume; f = _degrau(volume * (meio_x + 1) - abs(x - meio_x) - 0.5)
            elif forma == "disco": nivel = volume; f = _degrau(volume * 13.0 - math.hypot(x - meio_x, (y - meio_y) * ESTICA_Y) - 0.5)
            elif forma == "pulso": nivel = graves; f = graves
            elif forma == "cintilar":
                nivel = volume
                novo = 1.0 if _acaso(k, math.floor(c.t * 14)) < volume * 0.10 else 0.0   # no volume máximo, ~1/3 das teclas acesas
                f = cint[k] = max(novo, cint.get(k, 0.0) * 0.72)
            else: f = 0.0
            if f <= 0.01: continue
            if regra == "fixa": cor = rgb
            elif regra == "degrade": cor = _mistura(rgb, rgb2, fracao_degrade(*norm[k], dir_cor, ori_cor))
            elif regra == "frequencia": cor = _hsv(banda / nb * 0.85)
            elif regra == "nivel": cor = _mistura(rgb, rgb2, nivel)
            elif regra == "tempo": cor = _hsv(fx - c.t * 0.2 * c.veloc)
            else: cor = _hsv(nbat * 0.13 + fx * 0.15)
            base[k] = _mistura(base[k], cor, f)
        if batida == "flash":
            f = max(0.0, 1 - (c.t - est.get("ult_batida", -9.0)) / 0.25)
            if f > 0:
                for k in base: base[k] = _mistura(base[k], rgb_bat, f * 0.85)
        elif batida != "nada":
            vivas = [b for b in est.get("batidas", []) if c.t - b[0] < 1.0]; est["batidas"] = vivas
            for inst, tecla in vivas:
                for k, f in _intensidades(reacao_bat, c, inst, tecla).items(): base[k] = _mistura(base[k], rgb_bat, f)
        return {k: _final(v, c.brilho) for k, v in base.items()}
    return funcao


# ---------- tipo "texto" ----------
COM_SHIFT = dict(zip('~!@#$%^&*()_+{}|:"<>?', "`1234567890-=[]\\;',./"))
ESPECIAIS = {" ": "Espaço", "\n": "Enter", "\t": "Tab"}

def teclas_do_texto(texto, nomes=None):
    """[(caractere, índice da tecla ou None, precisa de Shift)] para cada caractere. Acentos caem na letra sem acento."""
    import unicodedata
    if nomes is None:
        import aula_teclas
        nomes = aula_teclas.nomes()
    por_nome = {n: k for k, n in nomes.items()}
    saida = []
    for ch in texto:
        base = unicodedata.normalize("NFD", ch)[0]                       # á -> a, ç -> c
        shift = False
        if base in ESPECIAIS: nome = ESPECIAIS[base]
        elif base in COM_SHIFT: nome = COM_SHIFT[base]; shift = True
        elif base.isalpha(): nome = base.upper(); shift = base.isupper()
        else: nome = base
        saida.append((ch, por_nome.get(nome), shift))
    return saida

def _texto(d):
    import copy
    letras = teclas_do_texto(d.get("texto", "")) or [(" ", None, False)]
    regra = d.get("regra", "arcoiris"); rgb = tuple(d.get("rgb", (255, 255, 255))); rgb2 = tuple(d.get("rgb2", (0, 160, 255)))
    manter = d.get("manter", "palavra"); ritmo = max(0.3, float(d.get("ritmo", 5.0))); pausa = max(0.0, float(d.get("pausa", 1.5)))
    fundo = d.get("fundo", {}); reacao = dict(d.get("reacao", {})); usar_shift = bool(d.get("shift", True))
    n = len(letras)
    # instante de cada tecla (ritmo regular ou "humano": intervalos entre 60 % e 150 % do normal, sempre os mesmos)
    tempos = []; t = 0.0
    for i in range(n):
        tempos.append(t)
        t += (0.6 + 0.9 * _acaso(i, 7.0) if d.get("irregular") else 1.0) / ritmo
    fim_texto = t; ciclo = fim_texto + pausa + 0.4
    # palavra de cada caractere e instante em que a palavra termina
    palavra = []; num = 0; dentro = False
    for ch, k, _sh in letras:
        if ch.isspace():
            if dentro: num += 1
            dentro = False; palavra.append(-1)
        else: dentro = True; palavra.append(num)
    fim_palavra = [fim_texto] * n; prox = fim_texto
    for i in range(n - 1, -1, -1):
        if palavra[i] == -1: prox = tempos[i]
        fim_palavra[i] = prox
    total_palavras = max(1, max(palavra) + 1)
    try:
        import aula_teclas
        shift_idx = {nome: k for k, nome in aula_teclas.nomes().items()}.get("Shift esq.")
    except Exception: shift_idx = None

    def cor_de(i, x0, volta):
        ch = letras[i][0]
        if regra == "fixa": return rgb
        if regra == "arcoiris": return _hsv(i / max(1, n))
        if regra == "palavra": return _hsv(max(0, palavra[i]) / total_palavras + 0.07 * volta)
        if regra == "vogais":
            import unicodedata
            return rgb if unicodedata.normalize("NFD", ch)[0].lower() in "aeiou" else rgb2
        if regra == "letra":
            import unicodedata
            b = unicodedata.normalize("NFD", ch)[0].lower()
            return _hsv((ord(b) - 97) / 26 * 0.85) if "a" <= b <= "z" else rgb
        if regra == "posicao": return _hsv(x0 / LARGURA_TECLADO)
        return _hsv(_acaso(i, volta + 1.0))

    def funcao(c):
        base = _fundo(fundo, c)
        tt = c.t * c.veloc; volta = int(tt // ciclo); t_ciclo = tt - volta * ciclo
        # toques recentes (desta volta e do fim da anterior) para a reação de cada tecla
        toques = []
        for v in (volta - 1, volta):
            if v < 0: continue
            for i, (ch, k, sh) in enumerate(letras):
                inst = (v * ciclo + tempos[i]) / c.veloc
                if k is None or k not in c.pos or inst > c.t or c.t - inst > 4.5: continue
                toques.append((inst, k, i, v))
                if sh and usar_shift and shift_idx in c.pos: toques.append((inst, shift_idx, i, v))
        toques.sort()
        ctx = copy.copy(c); ctx.toques = [(inst, k) for inst, k, _, _ in toques]
        # letras que ficam acesas (até o fim da palavra ou do texto), com um apagar suave
        if manter != "apagar":
            for i, (ch, k, sh) in enumerate(letras):
                if k is None or k not in c.pos or tempos[i] > t_ciclo: continue
                ate = fim_palavra[i] if manter == "palavra" else fim_texto + pausa * 0.6
                f = 0.6 if t_ciclo <= ate else max(0.0, 0.6 * (1 - (t_ciclo - ate) / 0.35))
                if f > 0.02: base[k] = _mistura(base[k], cor_de(i, c.pos[k][0], volta), f)
        for inst, k, i, v in toques:
            cor = cor_de(i, c.pos[k][0], v)
            for kk, f in _intensidades(reacao, ctx, inst, k).items():
                base[kk] = _mistura(base[kk], cor, f)
        return {k: _final(v, c.brilho) for k, v in base.items()}
    return funcao


def construir(d):
    """(funcao, tipo, fonte) a partir da definição."""
    tipo = d.get("tipo")
    if tipo == "reativa": return _reativa(d), "teclas", None
    if tipo == "quadros": return _quadros(d), None, None
    if tipo == "texto": return _texto(d), None, None
    if tipo == "musica": return _musica(d), "musica", None
    if tipo == "video":
        funcao, fonte = _video(d)
        return funcao, "tela", fonte
    raise ValueError(f"tipo de animação desconhecido: {tipo!r}")
