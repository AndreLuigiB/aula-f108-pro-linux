#!/usr/bin/python3
"""AULA F108 Pro controlador: efeitos de luz, cor por tecla e imagem/GIF/vídeo para a tela do teclado.
Fala direto com o teclado (hidraw), sem o programa do fabricante. Protocolo em aula_f108.py."""
import json, os, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk
import aula_f108 as aula
import luzes_estado
from i18n import _

EFEITOS = [("Apagado", 0), ("Static", 1), ("SingleOn", 2), ("SingleOff", 3), ("Glittering", 4), ("Falling", 5),
           ("Colourful", 6), ("Breath", 7), ("Spectrum", 8), ("Outward", 9), ("Scrolling", 10), ("Rolling", 11),
           ("Rotating", 12), ("Explode", 13), ("Launch", 14), ("Ripples", 15), ("Flowing", 16),
           ("Pulsating", 17), ("Tilt", 18), ("Shuttle", 19)]
CEL = 31
def _linha(y, itens, x0=0.0):
    r, x = [], x0
    for nome, w in itens: r.append((nome, x, y, w, 1.0)); x += w
    return r
def montar_layout():
    L = []
    L += [("Esc", 0, 0, 1, 1)] + [(f"F{i+1}", 2 + i + (i // 4) * 0.5, 0, 1, 1) for i in range(12)]
    L += [("PrtSc", 15.25, 0, 1, 1), ("ScrLk", 16.25, 0, 1, 1), ("Pause", 17.25, 0, 1, 1)]
    L += _linha(1.25, [(c, 1) for c in "`1234567890-="] + [("Backspace", 2)])
    L += [("Ins", 15.25, 1.25, 1, 1), ("Home", 16.25, 1.25, 1, 1), ("PgUp", 17.25, 1.25, 1, 1)]
    L += [("NumLk", 18.5, 1.25, 1, 1), ("Num /", 19.5, 1.25, 1, 1), ("Num *", 20.5, 1.25, 1, 1), ("Num -", 21.5, 1.25, 1, 1)]
    L += _linha(2.25, [("Tab", 1.5)] + [(c, 1) for c in "QWERTYUIOP[]"] + [("\\", 1.5)])
    L += [("Del", 15.25, 2.25, 1, 1), ("End", 16.25, 2.25, 1, 1), ("PgDn", 17.25, 2.25, 1, 1)]
    L += [("Num 7", 18.5, 2.25, 1, 1), ("Num 8", 19.5, 2.25, 1, 1), ("Num 9", 20.5, 2.25, 1, 1), ("Num +", 21.5, 2.25, 1, 2)]
    L += _linha(3.25, [("Caps", 1.75)] + [(c, 1) for c in "ASDFGHJKL;'"] + [("Enter", 2.25)])
    L += [("Num 4", 18.5, 3.25, 1, 1), ("Num 5", 19.5, 3.25, 1, 1), ("Num 6", 20.5, 3.25, 1, 1)]
    L += _linha(4.25, [("Shift esq.", 2.25)] + [(c, 1) for c in "ZXCVBNM,./"] + [("Shift dir.", 2.75)])
    L += [("↑", 16.25, 4.25, 1, 1), ("Num 1", 18.5, 4.25, 1, 1), ("Num 2", 19.5, 4.25, 1, 1), ("Num 3", 20.5, 4.25, 1, 1), ("Num Enter", 21.5, 4.25, 1, 2)]
    L += _linha(5.25, [("Ctrl esq.", 1.25), ("Win esq.", 1.25), ("Alt esq.", 1.25), ("Espaço", 6.25), ("Alt dir.", 1.25), ("Fn", 1.25), ("Menu", 1.25), ("Ctrl dir.", 1.25)])
    L += [("←", 15.25, 5.25, 1, 1), ("↓", 16.25, 5.25, 1, 1), ("→", 17.25, 5.25, 1, 1), ("Num 0", 18.5, 5.25, 2, 1), ("Num .", 20.5, 5.25, 1, 1)]
    return L
def retangulos():
    """{índice da tecla: (x, y, w, h) em pixels}; teclas sem posição conhecida vão para uma fileira extra."""
    import aula_teclas as T
    nome_para_indice = {n: k for k, n in T.nomes().items()}
    r = {}
    for nome, x, y, w, h in montar_layout():
        k = nome_para_indice.get(nome)
        if k in aula.TECLAS_VALIDAS: r[k] = (x * CEL, y * CEL, w * CEL, h * CEL)
    extra = [k for k in aula.TECLAS_VALIDAS if k not in r]
    for i, k in enumerate(extra): r[k] = (i * CEL, 6.5 * CEL, CEL, CEL)
    return r
LARG, ALT = int(22.5 * CEL), int(7.5 * CEL)
CSS = b".estado{font-size:12px;opacity:.75;} .titulo{font-weight:bold;}"

class Quadrado(Gtk.DrawingArea):
    """Quadrado de uma cor. Clicar nele faz o círculo cromático do grupo passar a ajustar esta cor."""
    def __init__(self, grupo, cor, nome="", lado=28):
        super().__init__()
        self.grupo, self.cor, self.nome, self._exato = grupo, tuple(cor), nome, None
        self.set_content_width(lado + 16); self.set_content_height(lado + 6); self.set_valign(Gtk.Align.CENTER)
        self.set_tooltip_text((nome + ": " if nome else "") + _("clique para ajustar esta cor no círculo"))
        self.set_cursor(Gdk.Cursor.new_from_name("pointer")); self.set_draw_func(self._desenhar)
        g = Gtk.GestureClick(); g.connect("pressed", lambda *_: grupo.ativar(self)); self.add_controller(g)
    def _desenhar(self, _a, cr, w, h):
        ativo = self.grupo.ativo is self
        cr.set_source_rgb(*(v / 254 for v in self.cor)); cr.rectangle(5, 5, w - 10, h - 10); cr.fill()
        cr.set_source_rgb(.45, .45, .5); cr.set_line_width(1); cr.rectangle(5.5, 5.5, w - 11, h - 11); cr.stroke()
        if ativo:                                              # moldura azul grossa, separada da cor por uma folga, visível em tema claro e escuro
            cr.set_source_rgb(.21, .52, .89); cr.set_line_width(3); cr.rectangle(1.5, 1.5, w - 3, h - 3); cr.stroke()
    def valor(self): return self.cor                                   # (r, g, b) de 0 a 254
    def definir(self, cor):
        """Troca a cor sem avisar ninguém (uso do programa: carregar um perfil, abrir uma animação…)."""
        self.cor = tuple(max(0, min(254, int(v))) for v in cor); self._exato = None; self.queue_draw()
        if self.grupo.ativo is self: self.grupo.mostrar(self)
    # mesma interface do antigo botão de cor (valores de 0 a 1), para a aba Criar
    def get_rgba(self):
        if self._exato is not None: return self._exato
        r = Gdk.RGBA(); r.red, r.green, r.blue, r.alpha = self.cor[0] / 254, self.cor[1] / 254, self.cor[2] / 254, 1.0; return r
    def set_rgba(self, rgba):
        self.definir(tuple(round(v * 254) for v in (rgba.red, rgba.green, rgba.blue))); self._exato = rgba

class GrupoCores:
    """Um círculo cromático só para várias cores: cada cor é um Quadrado, e clicar num quadrado escolhe qual está sendo ajustada."""
    def __init__(self, app, ao_mudar, compacto=False):
        self.ao_mudar, self.ativo, self.quadrados, self._quieto = ao_mudar, None, [], True
        self.rotulo = Gtk.Label(xalign=0, wrap=True); self.rotulo.add_css_class("titulo")
        self.roda = app.cor_widget("Cor", 254, 254, 254, self._da_roda, compacto=compacto)
        self._quieto = False
    def quadrado(self, cor, nome=""):
        q = Quadrado(self, cor, nome); self.quadrados.append(q)
        if self.ativo is None: self.ativar(q)
        return q
    def mostrar(self, q):
        self._quieto = True
        try: self.roda.definir(q.cor)
        finally: self._quieto = False
    def ativar(self, q):
        self.ativo = q; self.rotulo.set_text(_("Ajustando:") + " " + (q.nome or _("cor"))); self.mostrar(q)
        for x in self.quadrados: x.queue_draw()
    def _da_roda(self):
        if self._quieto or self.ativo is None: return
        self.ativo.cor = self.roda.valor(); self.ativo._exato = None; self.ativo.queue_draw(); self.ao_mudar(self.ativo)
    def escolher(self, q, cor):
        """O mesmo que o usuário clicar no quadrado e escolher a cor no círculo (avisa quem usa o grupo)."""
        self.ativar(q); q.definir(cor); self.ao_mudar(q)

class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="br.luigi.AulaF108Controlador")
        self.lock = threading.Lock()
        self.cfg_arq = os.path.expanduser("~/.config/aula-controlador.json")
        self.cfg = self.carregar_cfg()
        self.cores = {int(k): tuple(v) for k, v in self.cfg.get("cores", {}).items()}   # perfil que o app mandou por último
        self.fundo = tuple(self.cfg.get("fundo", (0, 0, 0)))                            # cor das teclas sem cor própria (aba Teclas)
        self._t_efeito = self._t_teclas = None; self._quieto = False; self._ef_antes = 1; self._at_cor = -1
        self.anim_parar = threading.Event(); self.anim_ativa = False; self.anim_botao = None

    def carregar_cfg(self):
        try: return json.load(open(self.cfg_arq))
        except (OSError, ValueError): return {}
    def salvar_cfg(self):
        try:
            os.makedirs(os.path.dirname(self.cfg_arq), exist_ok=True)
            json.dump(self.cfg, open(self.cfg_arq, "w"))
        except OSError: pass

    # ---------- util ----------
    def dizer(self, txt): GLib.idle_add(self.estado.set_text, txt)

    def rodar(self, fn, ok, prioridade=False):
        """Executa fn(teclado) em outra thread, uma operação por vez.
        Com prioridade=True (envio para a tela do teclado), uma animação em andamento é pausada, o envio é feito e ela é retomada."""
        def tarefa():
            retomar = None
            if prioridade:
                if self.anim_ativa:
                    retomar = self.anim_botao; self.dizer(_("Pausando a animação para fazer o envio…")); self.anim_parar.set()
                if not self.lock.acquire(timeout=10):
                    self.dizer(_("O teclado continua ocupado com outra operação; tente de novo em instantes.")); return
            elif not self.lock.acquire(blocking=False):
                self.dizer(_("Aguarde: outra operação ou a animação está em andamento (pare a animação para usar esta aba).")); return
            try:
                with aula.abrir() as t:
                    fn(t); semfio = getattr(t, "sem_fio", False)
                self.dizer(ok + (" " + _("(via dongle 2,4 GHz)") if semfio else "") + (" " + _("Retomando a animação…") if retomar is not None else ""))
            except BaseException as e:
                self.dizer(_("Erro:") + f" {type(e).__name__}: {e}")
            finally:
                self.lock.release()
                if retomar is not None: GLib.idle_add(lambda: (retomar.set_active(True), False)[1])     # religa a animação que foi pausada
        threading.Thread(target=tarefa, daemon=True).start()

    def linha_salvos(self, chave, dica, obter, aplicar):
        """Linha "nome + Salvar + lista + Carregar + Excluir": guarda ajustes com nome em self.cfg[chave]."""
        cx = Gtk.Box(spacing=6)
        nome = Gtk.Entry(placeholder_text=_(dica), hexpand=True); cx.append(nome)
        lista = Gtk.DropDown.new_from_strings(sorted(self.cfg.get(chave, {})))
        def nomes(): return sorted(self.cfg.get(chave, {}))
        def refazer(sel=None):
            lista.set_model(Gtk.StringList.new(nomes()))
            if sel in nomes(): lista.set_selected(nomes().index(sel))
        def atual():
            i = lista.get_selected(); return nomes()[i] if i < len(nomes()) else None
        def salvar(*_a):
            n = nome.get_text().strip()
            if not n: self.dizer(_("Digite um nome para salvar.")); return
            self.cfg.setdefault(chave, {})[n] = obter(); self.salvar_cfg(); refazer(n); self.dizer(_("'{nome}' salvo.").format(nome=n))
        def carregar(*_a):
            n = atual()
            if n is None: self.dizer(_("Nada salvo ainda.")); return
            nome.set_text(n); aplicar(self.cfg[chave][n]); self.dizer(_("'{nome}' carregado.").format(nome=n))
        def excluir(*_a):
            n = atual()
            if n is None: return
            del self.cfg[chave][n]; self.salvar_cfg(); refazer(); self.dizer(_("'{nome}' excluído.").format(nome=n))
        for rot, f in (("Salvar", salvar),): b = Gtk.Button(label=_(rot)); b.connect("clicked", f); cx.append(b)
        cx.append(lista)
        for rot, f in (("Carregar", carregar), ("Excluir", excluir)): b = Gtk.Button(label=_(rot)); b.connect("clicked", f); cx.append(b)
        cx.nome, cx.lista, cx.salvar, cx.carregar, cx.excluir = nome, lista, salvar, carregar, excluir
        return cx

    def novo_grupo_cores(self, ao_mudar, compacto=False): return GrupoCores(self, ao_mudar, compacto)

    def seletor_degrade(self, ao_mudar, direcao="horizontal", origem="borda1"):
        """Duas listas: direção (Horizontal/Vertical) e ponto de partida (uma borda, a outra ou o centro).
        caixa.valor() -> (direcao, origem); caixa.definir(direcao, origem) muda sem chamar ao_mudar."""
        import aula_criador as cr
        caixa = Gtk.Box(spacing=6)
        dirs = Gtk.DropDown.new_from_strings([_(r) for _c, r in cr.DIRECOES]); dirs.set_tooltip_text(_("Direção do degradê"))
        oris = Gtk.DropDown.new_from_strings([]); oris.set_tooltip_text(_("Onde fica a primeira cor"))
        est = {"quieto": False, "origem": origem}
        def cod_dir(): return cr.DIRECOES[dirs.get_selected()][0]
        def preencher():
            est["quieto"] = True
            try:
                pares = cr.ORIGENS_DEGRADE[cod_dir()]; cods = [c for c, _r in pares]
                oris.set_model(Gtk.StringList.new([_(r) for _c, r in pares]))
                oris.set_selected(cods.index(est["origem"]) if est["origem"] in cods else 0)
            finally: est["quieto"] = False
        def valor(): return cod_dir(), cr.ORIGENS_DEGRADE[cod_dir()][min(oris.get_selected(), 2)][0]
        def definir(d, o):
            est["quieto"] = True
            try:
                cods = [c for c, _r in cr.DIRECOES]; dirs.set_selected(cods.index(d) if d in cods else 0); est["origem"] = o
            finally: est["quieto"] = False
            preencher()
        def mudou_dir(*_a):
            if est["quieto"]: return
            preencher(); ao_mudar()                      # a mesma borda/centro vale na direção nova
        def mudou_ori(*_a):
            if est["quieto"]: return
            est["origem"] = valor()[1]; ao_mudar()
        dirs.connect("notify::selected", mudou_dir); oris.connect("notify::selected", mudou_ori)
        caixa.append(dirs); caixa.append(oris)
        caixa.valor, caixa.definir = valor, definir
        definir(direcao, origem)
        return caixa

    PRONTAS = [("Vermelho", (254, 0, 0)), ("Laranja", (254, 90, 0)), ("Amarelo", (254, 220, 0)), ("Verde", (0, 254, 0)),
               ("Ciano", (0, 254, 254)), ("Azul", (0, 0, 254)), ("Roxo", (130, 0, 254)), ("Rosa", (254, 0, 130)),
               ("Branco", (254, 254, 254)), ("Branco quente", (254, 180, 100)), ("Apagado", (0, 0, 0))]

    def cor_widget(self, rotulo, r, g, b, ao_mudar, compacto=False):
        """Círculo cromático (matiz = ângulo, saturação = raio), brilho e cores prontas.
        compacto=True: tudo empilhado numa coluna estreita (círculo, amostra, código #RRGGBB, brilho, cores prontas), para ficar ao lado de um editor."""
        import colorsys, math, cairo
        R = 80
        est = {"h": 0.0, "s": 0.0, "v": 1.0}
        h, s_, v = colorsys.rgb_to_hsv(r / 254, g / 254, b / 254); est.update(h=h, s=s_, v=v if v else 1.0)
        buf = bytearray(4 * 2 * R * 2 * R)
        for y in range(2 * R):
            for x in range(2 * R):
                dx, dy = x - R, y - R; d = math.hypot(dx, dy)
                if d <= R:
                    rr, gg, bb = colorsys.hsv_to_rgb((math.atan2(dy, dx) / (2 * math.pi)) % 1.0, d / R, 1.0)
                    i = 4 * (y * 2 * R + x); buf[i:i + 4] = bytes((int(bb * 255), int(gg * 255), int(rr * 255), 255))
        roda = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, 2 * R, 2 * R)
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        topo = Gtk.Box(spacing=6 if compacto else 12, orientation=Gtk.Orientation.VERTICAL if compacto else Gtk.Orientation.HORIZONTAL); caixa.append(topo)
        area = Gtk.DrawingArea(); area.set_content_width(2 * R); area.set_content_height(2 * R); area.set_halign(Gtk.Align.CENTER); topo.append(area)
        direita = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=not compacto, valign=Gtk.Align.CENTER); topo.append(direita)
        amostra = Gtk.DrawingArea(); amostra.set_content_height(40); direita.append(amostra)
        campos = Gtk.Box(spacing=4); direita.append(campos)
        spins = []
        for nome in "RGB":
            sp = Gtk.SpinButton.new_with_range(0, 254, 1); sp.set_width_chars(3); spins.append(sp)
            if not compacto: campos.append(Gtk.Label(label=nome)); campos.append(sp)       # na versão compacta só o código #RRGGBB
        hexa = Gtk.Entry(max_width_chars=7, width_chars=7, placeholder_text="#RRGGBB", hexpand=compacto); campos.append(hexa)
        travado = {"v": False}
        direita.append(Gtk.Label(label=_("Brilho da cor"), xalign=0))
        esc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); esc.set_value(est["v"] * 100); esc.set_draw_value(False); direita.append(esc)

        def rgb():
            r_, g_, b_ = colorsys.hsv_to_rgb(est["h"], est["s"], est["v"]); return (round(r_ * 254), round(g_ * 254), round(b_ * 254))
        def atualizar(avisar=True):
            travado["v"] = True
            c = rgb()
            for sp, x in zip(spins, c): sp.set_value(x)
            if not hexa.has_focus(): hexa.set_text("#%02X%02X%02X" % c)
            travado["v"] = False
            area.queue_draw(); amostra.queue_draw()
            if avisar: ao_mudar()
        def desenha_roda(_a, cr, w, h):
            cr.set_source_surface(roda, 0, 0); cr.arc(R, R, R, 0, 2 * math.pi); cr.fill()
            cr.set_source_rgba(0, 0, 0, 1 - est["v"]); cr.arc(R, R, R, 0, 2 * math.pi); cr.fill()
            ang = est["h"] * 2 * math.pi; px, py = R + est["s"] * R * math.cos(ang), R + est["s"] * R * math.sin(ang)
            cr.set_line_width(2); cr.set_source_rgb(1, 1, 1); cr.arc(px, py, 6, 0, 2 * math.pi); cr.stroke()
            cr.set_source_rgb(0, 0, 0); cr.arc(px, py, 7.5, 0, 2 * math.pi); cr.stroke()
        def desenha_amostra(_a, cr, w, h):
            r_, g_, b_ = rgb(); cr.set_source_rgb(r_ / 254, g_ / 254, b_ / 254); cr.rectangle(0, 0, w, h); cr.fill()
        area.set_draw_func(desenha_roda); amostra.set_draw_func(desenha_amostra)
        def mover(x, y):
            dx, dy = x - R, y - R
            est["s"] = min(1.0, math.hypot(dx, dy) / R); est["h"] = (math.atan2(dy, dx) / (2 * math.pi)) % 1.0
            atualizar()
        clique = Gtk.GestureClick(); clique.connect("pressed", lambda g, n, x, y: mover(x, y)); area.add_controller(clique)
        arrasto = Gtk.GestureDrag()
        def ao_arrastar(g, dx, dy):
            ok, x0, y0 = g.get_start_point(); mover(x0 + dx, y0 + dy)
        arrasto.connect("drag-update", ao_arrastar); area.add_controller(arrasto)
        esc.connect("value-changed", lambda e: (est.update(v=e.get_value() / 100), atualizar()))

        def definir(rgb_):
            h_, s2, v2 = colorsys.rgb_to_hsv(*(max(0, min(254, c)) / 254 for c in rgb_))
            est.update(h=h_ if v2 else est["h"], s=s2 if v2 else 0.0, v=v2); esc.set_value(v2 * 100); atualizar(False)
        def ao_digitar_rgb(_sp):
            if travado["v"]: return
            definir(tuple(int(sp.get_value()) for sp in spins)); ao_mudar()
        for sp in spins: sp.connect("value-changed", ao_digitar_rgb)
        def ao_digitar_hex(e):
            t = e.get_text().strip().lstrip("#")
            if len(t) == 6:
                try: c = tuple(min(254, int(t[i:i + 2], 16)) for i in (0, 2, 4))
                except ValueError: return
                definir(c); ao_mudar()
        hexa.connect("changed", lambda e: None if travado["v"] else ao_digitar_hex(e))
        faixa = Gtk.Grid(row_spacing=4, column_spacing=4, halign=Gtk.Align.CENTER if compacto else Gtk.Align.START); caixa.append(faixa)
        por_linha = 6 if compacto else len(self.PRONTAS)
        for i, (nome, cor) in enumerate(self.PRONTAS):
            bt = Gtk.DrawingArea(); bt.set_content_width(26); bt.set_content_height(26); bt.set_tooltip_text(_(nome))
            def pinta(_a, cr, w, h, cor=cor):
                cr.set_source_rgb(*(c / 254 for c in cor)); cr.rectangle(0, 0, w, h); cr.fill()
                cr.set_source_rgb(.5, .5, .55); cr.set_line_width(1); cr.rectangle(.5, .5, w - 1, h - 1); cr.stroke()
            bt.set_draw_func(pinta)
            gc = Gtk.GestureClick(); gc.connect("pressed", lambda g, n, x, y, cor=cor: (definir(cor), ao_mudar())); bt.add_controller(gc)
            faixa.attach(bt, i % por_linha, i // por_linha, 1, 1)
        caixa.valor = rgb; caixa.definir = definir
        atualizar(False)
        return caixa

    # ---------- janela ----------
    def do_activate(self):
        if self.get_windows():                      # já aberto: clicar no ícone de novo só traz a janela para a frente
            self.get_windows()[0].present(); return
        css = Gtk.CssProvider(); css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        w = Gtk.ApplicationWindow(application=self, title=_("AULA F108 Pro controlador"))
        w.set_default_size(620, -1)
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10, margin_start=12, margin_end=12)
        w.set_child(raiz)
        nb = Gtk.Notebook(); raiz.append(nb)
        nb.append_page(self.aba_efeitos(), Gtk.Label(label=_("Efeitos")))
        nb.append_page(self.aba_teclas(), Gtk.Label(label=_("Teclas")))
        nb.append_page(self.aba_animacoes(), Gtk.Label(label=_("Animações")))
        import aula_criar_aba
        self.criar = aula_criar_aba.AbaCriar(self); nb.append_page(self.criar.raiz, Gtk.Label(label=_("Criar")))
        nb.append_page(self.aba_tela(), Gtk.Label(label=_("Tela")))
        nb.append_page(self.aba_atalhos(), Gtk.Label(label=_("Atalhos")))
        nb.set_action_widget(self.seletor_idioma(), Gtk.PackType.END)
        self.estado = Gtk.Label(label=_("Pronto."), xalign=0, wrap=True); self.estado.add_css_class("estado")
        raiz.append(self.estado)
        def ao_fechar(_w):
            self.anim_parar.set(); time.sleep(0.4); return False       # dá tempo de a animação devolver o perfil ao teclado
        w.connect("close-request", ao_fechar)
        w.present()
        if self.cfg.get("relogio_ao_abrir", True):
            GLib.timeout_add(1500, lambda: (self.rodar(lambda t: t.relogio(), _("Relógio do teclado sincronizado.")), False)[1])

    def seletor_idioma(self):
        """Lista 🌐 no canto da barra de abas: Automático / Português / English. Trocar reabre o aplicativo no idioma novo."""
        import i18n
        cods = [c for c, _r in i18n.IDIOMAS]
        d = Gtk.DropDown.new_from_strings(["🌐 " + (_(r) if c == "auto" else r) for c, r in i18n.IDIOMAS])
        d.set_selected(cods.index(i18n.escolhido())); d.set_tooltip_text("Idioma / Language"); d.set_valign(Gtk.Align.CENTER)
        def mudou(*_a):
            cod = cods[d.get_selected()]
            if cod == i18n.escolhido(): return
            i18n.escolher(cod); self.reabrir()
        d.connect("notify::selected", mudou)
        return d

    def reabrir(self):
        """Fecha e abre de novo (para trocar o idioma): para a animação e devolve o teclado ao perfil antes."""
        self.anim_parar.set()
        def trocar():
            if not self.lock.acquire(timeout=5): return
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])
        GLib.timeout_add(400, lambda: (threading.Thread(target=trocar, daemon=True).start(), False)[1])

    # ---------- aba Efeitos ----------
    def aba_efeitos(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10, margin_start=10, margin_end=10)
        self.ef = Gtk.DropDown.new_from_strings([_(n) for n, _n in EFEITOS]); self.ef.set_selected(1)
        self.ef.connect("notify::selected", lambda *_: self.agendar_efeito())
        linha = Gtk.Box(spacing=8); linha.append(Gtk.Label(label=_("Efeito"))); self.ef.set_hexpand(True); linha.append(self.ef); c.append(linha)
        self.ef_cor = self.cor_widget("Cor", 254, 0, 0, self.agendar_efeito); c.append(self.ef_cor)
        self.colorful = Gtk.CheckButton(label=_("Colourful (cores variadas, ignora a cor acima)"))
        self.colorful.connect("toggled", lambda *_: self.agendar_efeito()); c.append(self.colorful)
        def escala(rot, a, b, v):
            l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_(rot), width_chars=10, xalign=0))
            e = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, a, b, 1); e.set_value(v); e.set_hexpand(True); e.set_draw_value(True)
            e.set_round_digits(0); e.connect("value-changed", lambda *_: self.agendar_efeito()); l.append(e); c.append(l); return e
        self.brilho = escala("Brilho", 1, 5, 5); self.veloc = escala("Velocidade", 1, 5, 3)
        l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_("Direção"), width_chars=10, xalign=0))
        self.direcao = Gtk.DropDown.new_from_strings(["0", "1", "2", "3"]); self.direcao.set_hexpand(True)
        self.direcao.connect("notify::selected", lambda *_: self.agendar_efeito()); l.append(self.direcao); c.append(l)
        c.append(Gtk.Label(label=_("Direções confirmadas: Scrolling 2 = sobe, 3 = desce; Tilt 0 = direita, 1 = esquerda. Nos outros efeitos, teste os valores 0 a 3."), xalign=0, wrap=True))
        c.append(Gtk.Label(label=_("Cada mudança é enviada ao teclado na hora. Para guardar esta combinação, dê um nome e salve:"), xalign=0, wrap=True))
        self.ef_salvos = self.linha_salvos("efeitos_salvos", "nome para este efeito", self.ef_estado, self.ef_aplicar); c.append(self.ef_salvos)
        return c

    def ef_estado(self):
        return {"efeito": EFEITOS[self.ef.get_selected()][0], "cor": list(self.ef_cor.valor()), "colorful": self.colorful.get_active(),
                "brilho": int(self.brilho.get_value()), "veloc": int(self.veloc.get_value()), "direcao": self.direcao.get_selected()}
    def ef_aplicar(self, d):
        nomes = [n for n, _ in EFEITOS]
        if d.get("efeito") in nomes: self.ef.set_selected(nomes.index(d["efeito"]))
        self.ef_cor.definir(tuple(d.get("cor", (254, 0, 0)))); self.colorful.set_active(bool(d.get("colorful")))
        self.brilho.set_value(d.get("brilho", 5)); self.veloc.set_value(d.get("veloc", 3)); self.direcao.set_selected(d.get("direcao", 0))
        self.agendar_efeito()

    def agendar_efeito(self):
        if self._t_efeito: GLib.source_remove(self._t_efeito)
        self._t_efeito = GLib.timeout_add(300, self.enviar_efeito)
    def enviar_efeito(self):
        self._t_efeito = None
        nome, num = EFEITOS[self.ef.get_selected()]
        r, g, b = self.ef_cor.valor(); br = int(self.brilho.get_value()); ve = int(self.veloc.get_value())
        di = self.direcao.get_selected(); col = self.colorful.get_active()
        self.rodar(lambda t: t.efeito(num, r, g, b, colorful=col, brilho=br, velocidade=ve, direcao=di), _("Efeito {nome} enviado.").format(nome=_(nome)))
        cor = tuple(round(v * 255 / 254 * br / 5) for v in (r, g, b))                                  # para a lâmpada acompanhar
        luzes_estado.publicar("efeito", cor, ligado=num != EFEITOS[0][1], arcoiris=col, nome=nome)
        return False

    # ---------- aba Teclas ----------
    def aba_teclas(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10, margin_start=10, margin_end=10)
        c.append(Gtk.Label(label=_("Clique numa tecla ou arraste um retângulo: as teclas selecionadas recebem a cor escolhida e tudo é gravado no teclado na hora "
                                   "(modo personalizado, fica guardado nele). Com Shift (ou Ctrl) você soma ou tira teclas da seleção. "
                                   "As teclas sem cor própria ficam com a cor de fundo."), xalign=0, wrap=True))
        self.sel, self.arr, self.base, self.shift = set(), None, set(), False
        self.area = Gtk.DrawingArea(); self.rects = retangulos(); self.nomes = __import__('aula_teclas').nomes(); self.area.set_content_width(LARG); self.area.set_content_height(ALT)
        self.area.set_draw_func(self.desenhar)
        g = Gtk.GestureDrag(button=1)
        g.connect("drag-begin", self.arr_ini); g.connect("drag-update", self.arr_mov); g.connect("drag-end", self.arr_fim)
        self.area.add_controller(g); c.append(self.area)
        self.grupo_teclas = GrupoCores(self, self._cor_teclas_mudou)
        self.cor_tecla = self.grupo_teclas.quadrado((254, 254, 254), _("Cor das teclas"))
        self.fundo_q = self.grupo_teclas.quadrado(self.fundo, _("Cor de fundo"))
        lf = Gtk.Box(spacing=8)
        lf.append(self.cor_tecla); lf.append(Gtk.Label(label=_("Cor das teclas"))); lf.append(self.fundo_q); lf.append(Gtk.Label(label=_("Cor de fundo")))
        dica = Gtk.Label(label=_("← clique no quadrado da cor que quer ajustar"), hexpand=True, xalign=0); dica.add_css_class("estado"); lf.append(dica)
        self.pintar_sel = Gtk.CheckButton(label=_("Pintar ao selecionar")); self.pintar_sel.set_active(self.cfg.get("pintar_ao_selecionar", True))
        self.pintar_sel.set_tooltip_text(_("Desmarcado: selecionar não muda a cor; ela só é aplicada quando você mexe na cor das teclas."))
        self.pintar_sel.connect("toggled", lambda b: (self.cfg.__setitem__("pintar_ao_selecionar", b.get_active()), self.salvar_cfg()))
        lf.append(self.pintar_sel)
        c.append(lf); c.append(self.grupo_teclas.rotulo); c.append(self.grupo_teclas.roda)
        bs = Gtk.Box(spacing=6)
        for rot, f in (("Selecionar tudo", lambda: self.selecionar(set(aula.TECLAS_VALIDAS))), ("Limpar seleção", lambda: self.selecionar(set())),
                       ("Selecionar WASD", lambda: self.selecionar({39, 56, 57, 58})), ("Selecionadas → cor de fundo", self.apagar_sel)):
            b = Gtk.Button(label=_(rot), hexpand=True); b.connect("clicked", lambda _b, f=f: f()); bs.append(b)
        c.append(bs)
        ps = Gtk.Box(spacing=6); ps.append(Gtk.Label(label=_("Padrões (todas as teclas):")))
        for rot, nome in (("Arco-íris", "arcoiris"), ("Degradê (cor → fundo)", "degrade")):
            b = Gtk.Button(label=_(rot), hexpand=True); b.connect("clicked", lambda _b, n=nome: self.padrao(n)); ps.append(b)
        g = self.cfg.get("degrade_teclas", {})
        self.dir_padrao = self.seletor_degrade(self._direcao_padrao_mudou, g.get("direcao", "horizontal"), g.get("origem", "borda1"))
        ps.append(self.dir_padrao); c.append(ps)
        self._padrao_ativo = None                     # padrão aplicado por último (mudar a direção o refaz, até você pintar outra coisa)
        pf = Gtk.Box(spacing=6)
        self.perfil_nome = Gtk.Entry(placeholder_text=_("nome do perfil"), hexpand=True); pf.append(self.perfil_nome)
        sv = Gtk.Button(label=_("Salvar perfil")); sv.connect("clicked", lambda _b: self.perfil_salvar()); pf.append(sv)
        self.perfil_lista = Gtk.DropDown.new_from_strings(sorted(self.cfg.get("perfis", {}))); pf.append(self.perfil_lista)
        ld = Gtk.Button(label=_("Carregar")); ld.connect("clicked", lambda _b: self.perfil_carregar()); pf.append(ld)
        ex = Gtk.Button(label=_("Excluir")); ex.connect("clicked", lambda _b: self.perfil_excluir()); pf.append(ex)
        c.append(pf)
        return c

    def padrao(self, nome):
        """Arco-íris ou degradê (cor das teclas → cor de fundo) em todas as teclas, na direção e ponto de partida escolhidos."""
        import colorsys, aula_criador as cr
        cor = self.cor_tecla.valor(); fundo = self.fundo; direcao, origem = self.dir_padrao.valor()
        norm = cr.normalizar({k: (x + w / 2, y + h / 2) for k, (x, y, w, h) in self.rects.items() if y < 6.5 * CEL})   # sem a fileira extra
        for k, (fx, fy) in norm.items():
            f = cr.fracao_degrade(fx, fy, direcao, origem)
            if nome == "arcoiris": r, g, b = colorsys.hsv_to_rgb(f * 0.85, 1, 1); self.cores[k] = (round(r * 254), round(g * 254), round(b * 254))
            else: self.cores[k] = tuple(round(cor[i] * (1 - f) + fundo[i] * f) for i in range(3))
        self._padrao_ativo = nome
        self.area.queue_draw(); self.agendar_teclas()
    def _direcao_padrao_mudou(self):
        d, o = self.dir_padrao.valor(); self.cfg["degrade_teclas"] = {"direcao": d, "origem": o}; self.salvar_cfg()
        if self._padrao_ativo: self.padrao(self._padrao_ativo)

    def _perfis(self): return self.cfg.setdefault("perfis", {})
    def _atualizar_lista(self, selecionar=None):
        nomes = sorted(self._perfis()); self.perfil_lista.set_model(Gtk.StringList.new(nomes))
        if selecionar in nomes: self.perfil_lista.set_selected(nomes.index(selecionar))
    def perfil_salvar(self):
        nome = self.perfil_nome.get_text().strip()
        if not nome: self.dizer(_("Digite um nome para o perfil.")); return
        self._perfis()[nome] = {"fundo": list(self.fundo), **{str(k): list(v) for k, v in self.cores.items()}}; self.salvar_cfg()
        self._atualizar_lista(nome); self.dizer(_("Perfil '{nome}' salvo ({n} teclas).").format(nome=nome, n=len(self.cores)))
    def perfil_carregar(self):
        nomes = sorted(self._perfis()); i = self.perfil_lista.get_selected()
        if not nomes or i >= len(nomes): self.dizer(_("Nenhum perfil salvo.")); return
        d = dict(self._perfis()[nomes[i]]); fundo = tuple(d.pop("fundo", (0, 0, 0)))          # perfis antigos não têm fundo: apagado
        self.cores = {int(k): tuple(v) for k, v in d.items()}
        self.fundo = fundo; self.fundo_q.definir(fundo); self._padrao_ativo = None
        self.area.queue_draw(); self.agendar_teclas(); self.dizer(_("Perfil '{nome}' carregado.").format(nome=nomes[i]))
    def perfil_excluir(self):
        nomes = sorted(self._perfis()); i = self.perfil_lista.get_selected()
        if not nomes or i >= len(nomes): return
        del self._perfis()[nomes[i]]; self.salvar_cfg(); self._atualizar_lista(); self.dizer(_("Perfil '{nome}' excluído.").format(nome=nomes[i]))

    def teclas_no_retangulo(self, x0, y0, x1, y1):
        xa, xb, ya, yb = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        return {k for k, (x, y, w, h) in self.rects.items() if x < xb and x + w > xa and y < yb and y + h > ya}
    def arr_ini(self, g, x, y):
        self.arr = [x, y, x, y]
        self.shift = bool(g.get_current_event_state() & (Gdk.ModifierType.SHIFT_MASK | Gdk.ModifierType.CONTROL_MASK))
        self.base = set(self.sel) if self.shift else set()
        self.sel = self.base | self.teclas_no_retangulo(x, y, x, y) if self.shift else self.teclas_no_retangulo(x, y, x, y)
        self.area.queue_draw()
    def arr_mov(self, g, dx, dy):
        self.arr[2], self.arr[3] = self.arr[0] + dx, self.arr[1] + dy
        dentro = self.teclas_no_retangulo(*self.arr)
        self.sel = (self.base | dentro) if self.shift else dentro
        self.area.queue_draw()
    def arr_fim(self, g, dx, dy):
        if self.shift and abs(dx) < 4 and abs(dy) < 4:          # Shift+clique simples alterna a tecla
            tocada = self.teclas_no_retangulo(*self.arr)
            self.sel = (self.base - tocada) if tocada <= self.base else (self.base | tocada)
        self.arr = None; self.area.queue_draw(); self._apos_selecionar()
    def selecionar(self, conj): self.sel = set(conj); self.area.queue_draw(); self._apos_selecionar()
    def _apos_selecionar(self):
        """Com "Pintar ao selecionar" ligado, a seleção já recebe a cor escolhida e vai para o teclado."""
        if self.sel and self.pintar_sel.get_active():
            cor = self.cor_tecla.valor()
            for k in self.sel: self.cores[k] = cor
            self._padrao_ativo = None
            self.area.queue_draw(); self.agendar_teclas(); self.dizer(_("{n} tecla(s) pintada(s); enviando ao teclado…").format(n=len(self.sel)))
        else: self.dizer(_("{n} tecla(s) selecionada(s).").format(n=len(self.sel)))
    def _cor_teclas_mudou(self, q):
        if q is self.cor_tecla and self._padrao_ativo == "degrade" and not self.sel: self.padrao("degrade"); return   # ajusta o degradê aplicado
        if q is self.cor_tecla: self.aplicar_cor(); return
        self.fundo = q.valor()
        if self._padrao_ativo == "degrade": self.padrao("degrade"); return
        self.area.queue_draw(); self.agendar_teclas()

    def desenhar(self, area, cr, w, h):
        cr.set_source_rgb(.08, .08, .1); cr.paint()
        for k, (x, y, kw, kh) in self.rects.items():
            r, g, b = self.cores.get(k, self.fundo)
            cr.set_source_rgb(r / 254, g / 254, b / 254); cr.rectangle(x + 2, y + 2, kw - 4, kh - 4); cr.fill()
            if k in self.sel: cr.set_source_rgb(1, 1, 1); cr.set_line_width(3)
            else: cr.set_source_rgb(.35, .35, .4); cr.set_line_width(1)
            cr.rectangle(x + 2.5, y + 2.5, kw - 5, kh - 5); cr.stroke()
            lum = .3 * r + .6 * g + .1 * b
            cr.set_source_rgb(*((0, 0, 0) if lum > 130 else (.85, .85, .85))); cr.set_font_size(8)
            cr.move_to(x + 4, y + 13); cr.show_text(_(self.nomes.get(k, str(k)))[:10])
        if self.arr:
            x0, y0, x1, y1 = self.arr
            cr.set_source_rgba(.3, .6, 1, .25); cr.rectangle(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)); cr.fill()
            cr.set_source_rgba(.3, .6, 1, .9); cr.set_line_width(1); cr.rectangle(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)); cr.stroke()

    def aplicar_cor(self):
        if not self.sel: self.dizer(_("Selecione teclas primeiro.")); return
        self._padrao_ativo = None
        for k in self.sel: self.cores[k] = self.cor_tecla.valor()
        self.area.queue_draw(); self.agendar_teclas()
    def apagar_sel(self):
        for k in self.sel: self.cores.pop(k, None)
        self._padrao_ativo = None
        self.area.queue_draw(); self.agendar_teclas()
    def agendar_teclas(self):
        if self._t_teclas: GLib.source_remove(self._t_teclas)
        self._t_teclas = GLib.timeout_add(400, self.enviar_teclas)
    def publicar_teclas(self):
        """Diz aos outros programas (lâmpada) a cor do perfil por tecla: é o que o teclado mostra fora de efeitos e animações."""
        cores = {k: self.fundo for k in aula.TECLAS_VALIDAS}; cores.update(self.cores)
        m, pk = luzes_estado.resumo({k: tuple(round(x * 255 / 254) for x in v) for k, v in cores.items()})
        luzes_estado.publicar("teclas", m, pk, ligado=any(m), nome="perfil por tecla")
    def enviar_teclas(self):
        self._t_teclas = None
        cores = {k: self.fundo for k in aula.TECLAS_VALIDAS} if any(self.fundo) else {}      # fundo primeiro, cores próprias por cima
        cores.update(self.cores)
        def gravar(t): t.perfil(cores); t.modo_personalizado()
        self.cfg["cores"] = {str(k): list(v) for k, v in self.cores.items()}; self.cfg["fundo"] = list(self.fundo); self.salvar_cfg()
        self.rodar(gravar, (_("Perfil gravado no teclado ({n} teclas com cor própria, fundo colorido).") if any(self.fundo)
                            else _("Perfil gravado no teclado ({n} teclas com cor própria).")).format(n=len(self.cores)))
        self.publicar_teclas()
        return False

    # ---------- aba Animações ----------
    def aba_animacoes(self):
        import aula_animacoes as an
        self.an = an
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10, margin_start=10, margin_end=10)
        c.append(Gtk.Label(label=_("Animações calculadas pelo computador e enviadas em tempo real (~20 quadros/s). Enquanto uma roda, as outras abas ficam bloqueadas. "
                                   "Ao mudar qualquer ajuste a animação começa sozinha e as mudanças entram na hora. "
                                   "Ao parar, o teclado volta ao perfil guardado nele. As reativas usam as teclas que você aperta; as de música usam o som que está tocando no computador."), xalign=0, wrap=True))
        a = self.cfg.get("anim", {})
        nomes = self.an_nomes = an.nomes_disponiveis()
        self.an_nome = Gtk.DropDown.new_from_strings([_(n) for n in nomes])      # mostra traduzido; guarda o nome original
        if a.get("nome") in nomes: self.an_nome.set_selected(nomes.index(a["nome"]))
        self.an_nome.connect("notify::selected", lambda *_: self.an_atualizar())
        l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_("Animação"))); self.an_nome.set_hexpand(True); l.append(self.an_nome); c.append(l)
        def escala(rot, lo, hi, passo, v):
            l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_(rot), width_chars=10, xalign=0))
            e = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, passo); e.set_value(v); e.set_hexpand(True); e.set_draw_value(True)
            e.connect("value-changed", lambda *_: self.an_atualizar()); l.append(e); c.append(l); return e
        self.an_veloc = escala("Velocidade", 0.2, 3.0, 0.1, a.get("veloc", 1.0))
        self.an_brilho = escala("Brilho %", 10, 100, 1, a.get("brilho", 1.0) * 100)
        cor = a.get("cor", [0, 120, 255]); cor2 = a.get("cor2", [0, 0, 0])
        self.grupo_an = GrupoCores(self, lambda q: self.an_atualizar())
        self.an_cor = self.grupo_an.quadrado(cor, _("Cor principal")); self.an_cor2 = self.grupo_an.quadrado(cor2, _("Cor de fundo / segunda cor"))
        lq = Gtk.Box(spacing=8)
        lq.append(self.an_cor); lq.append(Gtk.Label(label=_("Cor principal"))); lq.append(self.an_cor2)
        lq.append(Gtk.Label(label=_("Cor de fundo / segunda cor (reativas, estrelas, ondas…)")))
        dica = Gtk.Label(label=_("← clique no quadrado para ajustar"), hexpand=True, xalign=0); dica.add_css_class("estado"); lq.append(dica)
        c.append(lq); c.append(self.grupo_an.rotulo); c.append(self.grupo_an.roda)
        self.an_auto = Gtk.CheckButton(label=_("Iniciar sozinha quando eu mudar algo")); self.an_auto.set_active(self.cfg.get("anim_auto", True))
        self.an_auto.connect("toggled", lambda b: (self.cfg.__setitem__("anim_auto", b.get_active()), self.salvar_cfg())); c.append(self.an_auto)
        self.an_botao = Gtk.ToggleButton(label=_("Iniciar animação")); self.an_botao.connect("toggled", self.an_alternar); c.append(self.an_botao)
        c.append(Gtk.Label(label=_("Para guardar esta animação com as cores e a velocidade ajustadas, dê um nome e salve:"), xalign=0, wrap=True))
        self.an_salvos = self.linha_salvos("anim_salvas", "nome para esta animação ajustada", self.an_estado, self.an_aplicar); c.append(self.an_salvos)
        self.an_p = {}; self.an_atualizar(salvar=False)
        return c

    def an_estado(self):
        self.an_atualizar(salvar=False); return {**self.an_p, "cor": list(self.an_p["cor"]), "cor2": list(self.an_p["cor2"])}
    def an_aplicar(self, d):
        self._quieto = True
        try:
            if d.get("nome") in self.an_nomes: self.an_nome.set_selected(self.an_nomes.index(d["nome"]))
            self.an_veloc.set_value(d.get("veloc", 1.0)); self.an_brilho.set_value(d.get("brilho", 1.0) * 100)
            self.an_cor.definir(tuple(d.get("cor", (0, 120, 255)))); self.an_cor2.definir(tuple(d.get("cor2", (0, 0, 0))))
        finally: self._quieto = False
        if d.get("nome") not in self.an_nomes: self.dizer(_("A animação '{nome}' não existe mais; carreguei só as cores e a velocidade.").format(nome=_(str(d.get("nome")))))
        self.an_atualizar()

    def an_recarregar_lista(self):
        """Refaz a lista da aba Animações (chamado quando uma animação própria é salva ou excluída)."""
        atual = self.an_nomes[self.an_nome.get_selected()] if self.an_nomes else None
        self._quieto = True                                              # refazer a lista não é "mudança do usuário": não inicia animação
        try:
            self.an_nomes = self.an.nomes_disponiveis(); self.an_nome.set_model(Gtk.StringList.new([_(n) for n in self.an_nomes]))
            self.an_nome.set_selected(self.an_nomes.index(atual) if atual in self.an_nomes else 0)
        finally: self._quieto = False
        self.an_atualizar(salvar=False)

    def an_atualizar(self, salvar=True):
        i = min(self.an_nome.get_selected(), len(self.an_nomes) - 1)
        self.an_p = {"nome": self.an_nomes[i], "cor": self.an_cor.valor(), "cor2": self.an_cor2.valor(),
                     "veloc": self.an_veloc.get_value(), "brilho": self.an_brilho.get_value() / 100.0}
        if salvar and not self._quieto:
            self.cfg["anim"] = {**self.an_p, "cor": list(self.an_p["cor"]), "cor2": list(self.an_p["cor2"])}; self.salvar_cfg()
            # envio automático: qualquer mudança feita por você já põe a animação para rodar (se nada mais estiver usando o teclado)
            if self.an_auto.get_active() and not self.an_botao.get_active() and not self.lock.locked(): self.an_botao.set_active(True)

    def an_alternar(self, botao):
        if botao.get_active(): self.an_atualizar()
        self.animar(botao, lambda: self.an_p, _("Iniciar animação"), _("Parar animação"))

    def geometria(self):
        pos = {k: ((x + w / 2) / CEL, (y + h / 2) / CEL) for k, (x, y, w, h) in self.rects.items()}
        geom = {k: (x / CEL, y / CEL, w / CEL, h / CEL) for k, (x, y, w, h) in self.rects.items()}
        return pos, geom

    def animar(self, botao, parametros, rot_parado, rot_rodando):
        """Liga/desliga uma animação em tempo real conforme o botão (usado pelas abas Animações e Criar)."""
        if not botao.get_active():
            self.anim_parar.set(); botao.set_label(rot_parado); return
        botao.set_label(rot_rodando)
        pos, geom = self.geometria()
        def tarefa():
            if not self.lock.acquire(blocking=False):
                self.dizer(_("Aguarde: outra operação ou animação em andamento (pare-a primeiro).")); GLib.idle_add(botao.set_active, False); return
            self.anim_parar.clear(); self.anim_ativa = True; self.anim_botao = botao
            try:
                with aula.abrir() as t:
                    self.an.rodar(t, pos, parametros, self.anim_parar.is_set, ao_status=self.dizer, geom=geom)
                self.dizer(_("Animação parada; o teclado voltou ao perfil guardado."))
                self.publicar_teclas()
            except BaseException as e:
                self.dizer(_("Erro na animação:") + f" {type(e).__name__}: {e}")
            finally:
                self.anim_ativa = False; self.lock.release(); GLib.idle_add(botao.set_active, False)
        threading.Thread(target=tarefa, daemon=True).start()

    # ---------- aba Atalhos ----------
    ATALHOS = """<b>Luz das teclas</b>
Fn + Enter: liga/desliga toda a iluminação    ·    Fn + Tab: cor (alguns efeitos)    ·    Fn + \\: efeito
Fn + ↑ / ↓: brilho    ·    Fn + ← / →: velocidade    ·    Fn + Z: efeito GIF    ·    Fn + F5 / F6: brilho

<b>Luzes laterais (nos dois lados da caixa)</b>
Fn + Shift direito: efeito    ·    Fn + Ctrl direito: velocidade    ·    Fn + Alt direito: brilho
Fn + /: cor base    ·    Fn + .: cor por segmento

<b>Barra do logo AULA (acima das setas)</b>
Fn + Shift esquerdo: efeito    ·    Fn + Ctrl esquerdo: velocidade    ·    Fn + Alt esquerdo: brilho
Fn + X: cor (manual V2; em outras fontes é Fn + Z — teste os dois)

<b>Tela do teclado</b>
Fn + Del: cor    ·    Fn + Home / End: brilho    ·    Fn + PgUp / PgDn: velocidade
Fn + Backspace: liga/desliga a tela    ·    botão esquerdo do botão giratório: muda o modo

<b>Outros</b>
Fn + Win: trava a tecla Windows    ·    Fn + ` : 2,4 GHz    ·    Fn + 1/2/3: Bluetooth 1/2/3    ·    Fn + 4: USB-C
Fn + Q/W/E/R: modo Android/Windows/Mac/iOS    ·    Fn + B: bateria (sem fio)

⚠ Fn + Esc por 3 s <b>reseta o teclado</b>: evite.

As luzes laterais e a barra do logo <b>não aceitam comando do computador</b> (o fabricante só as controla por esses atalhos).
Fonte: manual da Epomaker x Aula F108 Pro V2 e a engenharia reversa do projeto parsiya/f108-pro."""

    def aba_atalhos(self):
        rolagem = Gtk.ScrolledWindow(vexpand=True, min_content_height=380)
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_start=10, margin_end=10, margin_bottom=10)
        t = Gtk.Label(xalign=0, wrap=True); t.set_markup(_("<b>Executar pelo aplicativo</b> (o mesmo que os atalhos da luz das teclas; vale para os efeitos da aba Efeitos)")); c.append(t)
        g = Gtk.Grid(row_spacing=6, column_spacing=6, column_homogeneous=True); c.append(g)
        self.at_botoes = {}
        botoes = (("Liga/desliga a luz", "Fn + Enter", self.at_ligar), ("Efeito seguinte", "Fn + \\", lambda: self.at_efeito(1)),
                  ("Efeito anterior", "", lambda: self.at_efeito(-1)), ("Cor seguinte", "Fn + Tab", self.at_cor),
                  ("Brilho +", "Fn + ↑", lambda: self.at_passo(self.brilho, 1, "Brilho")), ("Brilho −", "Fn + ↓", lambda: self.at_passo(self.brilho, -1, "Brilho")),
                  ("Velocidade +", "Fn + ← / →", lambda: self.at_passo(self.veloc, 1, "Velocidade")), ("Velocidade −", "Fn + ← / →", lambda: self.at_passo(self.veloc, -1, "Velocidade")),
                  ("Trava da tecla Windows", "Fn + Win", self.at_trava_win))
        for i, (rot, tecla, f) in enumerate(botoes):
            b = Gtk.Button(label=_(rot) + (f"\n{tecla}" if tecla else "\n ")); b.get_child().set_justify(Gtk.Justification.CENTER)
            b.connect("clicked", lambda _b, f=f: f()); g.attach(b, i % 4, i // 4, 1, 1); self.at_botoes[rot] = b
        self._rotulo_trava()
        l = Gtk.Box(spacing=8); t = Gtk.Label(xalign=0); t.set_markup(_("<b>Apagar o teclado depois de</b> (sem uso)")); l.append(t)
        self.repouso = Gtk.DropDown.new_from_strings([_(rot) for _v, rot in self.REPOUSOS])
        atual = self.cfg.get("repouso", 2); self.repouso.set_selected([v for v, _ in self.REPOUSOS].index(atual) if atual in [v for v, _ in self.REPOUSOS] else 2)
        self.repouso.connect("notify::selected", lambda *_: self.at_repouso()); l.append(self.repouso)
        d = Gtk.Label(label=_("gravado no teclado na hora"), xalign=0); d.add_css_class("estado"); l.append(d); c.append(l)
        aviso = Gtk.Label(xalign=0, wrap=True, label=_("A trava da tecla Windows e o tempo para apagar vão juntos no comando de funções do teclado (que também grava o nível de resposta padrão). "
                          "Os outros atalhos (luzes laterais, barra do logo, tela do teclado, conexão, modo de sistema, efeito GIF) não têm botão: a tecla Fn é tratada dentro do "
                          "teclado e não existe comando USB conhecido para eles. Os de restaurar ficaram de fora de propósito."))
        aviso.add_css_class("estado"); c.append(aviso)
        rot = Gtk.Label(wrap=True, xalign=0, yalign=0, selectable=True)
        rot.set_markup(_(self.ATALHOS)); c.append(rot); rolagem.set_child(c); return rolagem

    def at_ligar(self):
        if self.ef.get_selected() != 0: self._ef_antes = self.ef.get_selected(); self.ef.set_selected(0)       # 0 = Apagado
        else: self.ef.set_selected(self._ef_antes or 1)
    def at_efeito(self, passo):
        n = len(EFEITOS) - 1; i = self.ef.get_selected()                                                        # pula o "Apagado"
        self.ef.set_selected((max(i, 1) - 1 + passo) % n + 1 if i else (1 if passo > 0 else n))
    def at_cor(self):
        cores = [cor for _, cor in self.PRONTAS[:-1]]                                                           # sem o "Apagado"
        self._at_cor = (cores.index(self.ef_cor.valor()) if self.ef_cor.valor() in cores else self._at_cor) + 1
        self.colorful.set_active(False); self.ef_cor.definir(cores[self._at_cor % len(cores)]); self.agendar_efeito()
    REPOUSOS = [(0, "Nunca"), (1, "1 minuto"), (2, "5 minutos"), (3, "30 minutos")]
    def _funcoes(self, ok, **mudou):
        """Comando de funções do teclado: repouso, trava da tecla Windows e resposta vão sempre juntos."""
        est = {"sleep": self.cfg.get("repouso", 2), "bloq_win": self.cfg.get("trava_win", False)}; est.update(mudou)
        def feito():
            self.cfg["repouso"], self.cfg["trava_win"] = est["sleep"], est["bloq_win"]; self.salvar_cfg(); self._rotulo_trava()
        self.rodar(lambda t: (t.config(resposta=1, sleep=est["sleep"], bloq_win=est["bloq_win"]), GLib.idle_add(feito)), ok)
    def at_repouso(self):
        v, rot = self.REPOUSOS[self.repouso.get_selected()]
        self._funcoes(_("Repouso gravado: o teclado não apaga sozinho.") if v == 0 else _("Repouso gravado: apaga depois de {tempo} sem uso.").format(tempo=_(rot)), sleep=v)
    def _rotulo_trava(self):
        self.at_botoes["Trava da tecla Windows"].set_label((_("Trava da tecla Windows: LIGADA") if self.cfg.get("trava_win") else _("Trava da tecla Windows: desligada")) + "\nFn + Win")
    def at_trava_win(self):
        """O teclado não informa o estado: vale o último valor enviado por aqui (Fn + Win no teclado muda sem o programa saber)."""
        novo = not self.cfg.get("trava_win", False)
        self._funcoes(_("Tecla Windows travada.") if novo else _("Tecla Windows liberada."), bloq_win=novo)
    def at_passo(self, escala, passo, nome):
        v = int(escala.get_value()) + passo
        if not 1 <= v <= 5: self.dizer((_("{nome} já está no máximo.") if passo > 0 else _("{nome} já está no mínimo.")).format(nome=_(nome))); return
        escala.set_value(v)

    # ---------- aba Tela ----------
    def aba_tela(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10, margin_start=10, margin_end=10)
        c.append(Gtk.Label(label=_("Imagem, GIF ou vídeo (240×135; use Tela cheia para preencher tudo; até 255 quadros). O envio leva ~2 s por quadro. "
                                   "Se houver uma animação rodando, ela é pausada durante o envio e retomada em seguida."), xalign=0, wrap=True))
        l = Gtk.Box(spacing=8); self.arquivo = Gtk.Entry(placeholder_text=_("caminho do arquivo"), hexpand=True); l.append(self.arquivo)
        esc = Gtk.Button(label=_("Escolher…")); esc.connect("clicked", lambda _b: self.escolher()); l.append(esc); c.append(l)
        l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_("Quadros por segundo")))
        self.fps = Gtk.SpinButton.new_with_range(1, 30, 1); self.fps.set_value(10); l.append(self.fps)
        l.append(Gtk.Label(label="  " + _("Máx. de quadros")))
        self.maxq = Gtk.SpinButton.new_with_range(1, 255, 1); self.maxq.set_value(60); l.append(self.maxq); c.append(l)
        l = Gtk.Box(spacing=8)
        self.cheia = Gtk.ToggleButton(label=_("Tela cheia")); self.cheia.set_active(True)
        self.cheia.set_tooltip_text(_("Ligado: preenche os 240×135 (corta o que sobrar nas bordas). Desligado: cabe inteiro, com faixas pretas."))
        self.esticar = Gtk.CheckButton(label=_("Esticar (sem cortar, deforma a imagem)"))
        self.cheia.connect("toggled", lambda b: self.esticar.set_sensitive(b.get_active()))
        l.append(self.cheia); l.append(self.esticar); c.append(l)
        self.barra = Gtk.ProgressBar(show_text=True); c.append(self.barra)
        env = Gtk.Button(label=_("Enviar para a tela do teclado")); env.connect("clicked", lambda _b: self.enviar_tela()); c.append(env)
        rel = Gtk.Button(label=_("Sincronizar relógio do teclado")); rel.connect("clicked", lambda _b: self.rodar(lambda t: t.relogio(), _("Relógio sincronizado."), prioridade=True)); c.append(rel)
        return c

    def escolher(self):
        d = Gtk.FileDialog(title=_("Imagem, GIF ou vídeo"))
        def pronto(dlg, res):
            try: f = dlg.open_finish(res)
            except GLib.Error: return
            self.arquivo.set_text(f.get_path())
        d.open(self.get_active_window(), None, pronto)

    def enviar_tela(self):
        arq = self.arquivo.get_text().strip()
        if not os.path.isfile(arq): self.dizer(_("Escolha um arquivo existente.")); return
        fps, maxq = int(self.fps.get_value()), int(self.maxq.get_value())
        cheia, esticar = self.cheia.get_active(), self.esticar.get_active()
        atraso = max(1, min(255, round(1000 / fps / 2)))          # unidade do atraso: ~2 ms (hipótese)
        def fazer(t):
            self.dizer(_("Convertendo…"))
            if cheia and esticar: ajuste = "scale=240:135"
            elif cheia: ajuste = "scale=240:135:force_original_aspect_ratio=increase,crop=240:135"
            else: ajuste = "scale=240:135:force_original_aspect_ratio=decrease,pad=240:135:(ow-iw)/2:(oh-ih)/2:black"
            vf = f"fps={fps},{ajuste}"
            r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", arq, "-vf", vf, "-frames:v", str(maxq),
                                "-pix_fmt", "rgb565le", "-f", "rawvideo", "-"], capture_output=True)
            if r.returncode or not r.stdout: raise RuntimeError(_("ffmpeg não conseguiu converter o arquivo"))
            q = [r.stdout[i:i + 64800] for i in range(0, len(r.stdout), 64800) if len(r.stdout[i:i + 64800]) == 64800]
            self.dizer(_("Enviando {n} quadros…").format(n=len(q)))
            t.tela(q, atraso=atraso, progresso=lambda i, n: GLib.idle_add(self.progresso, i, n))
            GLib.idle_add(self.progresso, 1, 1)
        self.rodar(fazer, _("Imagem enviada e concluída."), prioridade=True)
    def progresso(self, i, n):
        self.barra.set_fraction(i / n); self.barra.set_text(f"{int(100 * i / n)}%")

if __name__ == "__main__":
    App().run(None)
