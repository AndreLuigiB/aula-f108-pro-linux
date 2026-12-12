import colorsys, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
AZUL = (28, 92, 255); VERMELHO = (240, 28, 52)
CONTORNO = False
S = 1024                                  # desenha em 1024 e reduz para 256 (bordas lisas)

def arco_iris(w, h, angulo=0.0, sat=0.85, val=1.0, caixa=None):
    """Gradiente de arco-íris na diagonal (como as luzes RGB), do vermelho ao roxo dentro de `caixa`."""
    g = Image.new("RGB", (w, h)); px = g.load()
    ca, sa = math.cos(angulo), math.sin(angulo)
    x0, y0, x1, y1 = caixa or (0, 0, w, h)
    p = [cx * ca + cy * sa for cx in (x0, x1) for cy in (y0, y1)]; lo, hi = min(p), max(p)
    for y in range(h):
        for x in range(w):
            t = min(1.0, max(0.0, (x * ca + y * sa - lo) / (hi - lo)))
            px[x, y] = tuple(int(AZUL[i] + (VERMELHO[i] - AZUL[i]) * t) for i in range(3))
    return g

def sombra(mascara, raio, deslocamento, opac):
    s = Image.new("RGBA", mascara.size, (0, 0, 0, 0))
    a = mascara.filter(ImageFilter.GaussianBlur(raio)).point(lambda v: int(v * opac))
    s.putalpha(ImageChops.offset(a, 0, deslocamento)); return s

def rret(tam, caixa, raio):
    m = Image.new("L", tam, 0); ImageDraw.Draw(m).rounded_rectangle(caixa, raio, fill=255); return m

# ---------------------------------------------------------------- teclado (mesmo desenho do Yaru: corpo + 3 fileiras)
def teclado():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    corpo = rret((S, S), (64, 232, 960, 864), 64)
    im.alpha_composite(sombra(corpo, 18, 14, 0.45))
    base = Image.new("RGBA", (S, S), (22, 22, 26, 255)); im.paste(base, (0, 0), corpo)
    brilho = rret((S, S), (64, 232, 960, 300), 64); topo = Image.new("RGBA", (S, S), (60, 60, 68, 255))
    im.paste(topo, (0, 0), ImageChops.multiply(brilho, corpo))
    im.paste(base, (0, 0), rret((S, S), (64, 252, 960, 864), 64))
    ri = arco_iris(S, S, angulo=0.0, caixa=(140, 320, 884, 788))
    teclas = []
    for i in range(5): teclas.append((140 + i * 156, 320, 140 + i * 156 + 128, 444))
    for i in range(4): teclas.append((218 + i * 156, 492, 218 + i * 156 + 128, 616))
    teclas += [(140, 664, 268, 788), (296, 664, 728, 788), (756, 664, 884, 788)]
    m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    for c in teclas: d.rounded_rectangle(c, 26, fill=255)
    im.alpha_composite(sombra(m, 8, 8, 0.6))
    tec = ri.convert("RGBA"); tec.putalpha(m); im.alpha_composite(tec)
    lus = Image.new("L", (S, S), 0); dd = ImageDraw.Draw(lus)                       # reflexo claro no alto de cada tecla
    for x0, y0, x1, y1 in teclas: dd.rounded_rectangle((x0 + 10, y0 + 8, x1 - 10, y0 + 30), 12, fill=45)
    w = Image.new("RGBA", (S, S), (255, 255, 255, 0)); w.putalpha(ImageChops.multiply(lus, m)); im.alpha_composite(w)
    return im

# ---------------------------------------------------------------- microfone (mesmo desenho do ícone do Yaru; cápsula em RGB, pedestal branco)
def microfone():
    k = 60.0; ox = 512 - 639.5 * k; oy = 512 - 48.0 * k            # unidades do SVG original (16 x 16) -> pixels
    P = lambda x, y: (ox + x * k, oy + y * k)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cap = Image.new("L", (S, S), 0); ImageDraw.Draw(cap).rounded_rectangle((*P(637, 40.0), *P(642, 50.5)), 2.5 * k, fill=255)
    ped = Image.new("L", (S, S), 0); d = ImageDraw.Draw(ped)
    d.rectangle((*P(639, 52.6), *P(640, 55.4)), fill=255)                                   # haste
    d.rounded_rectangle((*P(636.6, 55.0), *P(642.4, 56.0)), 0.5 * k, fill=255)               # base
    d.ellipse((*P(635, 44.0), *P(644, 53.0)), fill=255); d.ellipse((*P(636, 45.0), *P(643, 52.0)), fill=0)   # anel do suporte
    d.rectangle((*P(634, 40), *P(645, 48.5)), fill=0)                                        # deixa só a metade de baixo
    d.rectangle((*P(635, 46.6), *P(636, 48.6)), fill=255); d.rectangle((*P(643, 46.6), *P(644, 48.6)), fill=255)
    tudo = ImageChops.lighter(cap, ped)
    im.alpha_composite(sombra(tudo, 14, 10, 0.5))
    ri = arco_iris(S, S, angulo=math.pi / 2, caixa=cap.getbbox())
    c = ri.convert("RGBA"); c.putalpha(cap); im.alpha_composite(c)
    refl = Image.new("L", (S, S), 0); ImageDraw.Draw(refl).rounded_rectangle((*P(637.8, 41.2), *P(638.5, 47.5)), 0.35 * k, fill=55)
    w = Image.new("RGBA", (S, S), (255, 255, 255, 0)); w.putalpha(refl); im.alpha_composite(w)
    if CONTORNO:                                                  # contorno claro fino em volta do suporte preto (para aparecer no dock escuro)
        borda = ped.filter(ImageFilter.MaxFilter(13)); im.paste(Image.new("RGBA", (S, S), (128, 128, 132, 255)), (0, 0), borda)
        im.alpha_composite(c); im.alpha_composite(w)
    b = Image.new("RGBA", (S, S), (14, 14, 16, 255)); im.paste(b, (0, 0), ped)
    return im

# ---------------------------------------------------------------- lâmpada (mesmo estilo plano do teclado)
def lampada():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    vidro = Image.new("L", (S, S), 0); d = ImageDraw.Draw(vidro)
    d.ellipse((222, 70, 802, 650), fill=255)                                    # bulbo
    d.polygon([(330, 560), (694, 560), (640, 720), (384, 720)], fill=255)      # pescoço
    rosca = Image.new("L", (S, S), 0); d2 = ImageDraw.Draw(rosca)
    for i, y in enumerate((716, 776, 836)): d2.rounded_rectangle((372 + i * 6, y, 652 - i * 6, y + 52), 26, fill=255)
    d2.pieslice((430, 852, 594, 976), 0, 180, fill=255)                        # contato
    tudo = ImageChops.lighter(vidro, rosca)
    im.alpha_composite(sombra(tudo, 18, 14, 0.45))
    ri = arco_iris(S, S, angulo=math.pi / 2, caixa=vidro.getbbox())
    v = ri.convert("RGBA"); v.putalpha(vidro); im.alpha_composite(v)
    refl = Image.new("L", (S, S), 0); ImageDraw.Draw(refl).arc((300, 150, 724, 574), 205, 250, fill=80, width=30)
    w = Image.new("RGBA", (S, S), (255, 255, 255, 0)); w.putalpha(refl); im.alpha_composite(w)
    branco = Image.new("RGBA", (S, S), (246, 246, 246, 255)); im.paste(branco, (0, 0), rosca)
    linhas = Image.new("L", (S, S), 0); d3 = ImageDraw.Draw(linhas)
    for i, y in enumerate((716, 776, 836)): d3.rounded_rectangle((372 + i * 6, y + 36, 652 - i * 6, y + 52), 10, fill=255)
    cinza = Image.new("RGBA", (S, S), (200, 200, 204, 255)); im.paste(cinza, (0, 0), ImageChops.multiply(linhas, rosca))
    return im

import sys
if len(sys.argv) > 1:
    CONTORNO = False; microfone().resize((256, 256), Image.LANCZOS).save("luzes-microfone.png")
    CONTORNO = True; microfone().resize((256, 256), Image.LANCZOS).save("luzes-microfone-contorno.png"); sys.exit()
icones = {"luzes-teclado": teclado(), "luzes-microfone": microfone(), "luzes-lampada": lampada()}
for n, im in icones.items(): im.resize((256, 256), Image.LANCZOS).save(n + ".png")
# prova: os três em fundo escuro e claro, no tamanho do dock (~64) e grande
prova = Image.new("RGBA", (3 * 300 + 40, 2 * 300 + 160), (30, 30, 34, 255))
claro = Image.new("RGBA", (prova.width, 300 + 80), (238, 238, 240, 255)); prova.paste(claro, (0, 300 + 40))
for i, n in enumerate(icones):
    g = Image.open(n + ".png"); prova.alpha_composite(g, (20 + i * 300 + 22, 22))
    p = g.resize((64, 64), Image.LANCZOS); prova.alpha_composite(p, (20 + i * 300 + 118, 300 + 80 + 40))
    prova.alpha_composite(p, (20 + i * 300 + 118, 300 + 80 + 40 + 120 - 40 + 10)) if False else None
d = ImageDraw.Draw(prova)
prova.save("prova_icones.png"); print(prova.size)
