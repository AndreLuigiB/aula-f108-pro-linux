"""Aba "Criar" do controlador do AULA F108 Pro: editor de animações próprias (reativa por regras, quadros pintados, vídeo/GIF/imagem).
O motor e o armazenamento ficam em aula_criador.py; aqui é só a interface."""
import copy, os
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk
import aula_f108 as aula
import aula_criador as cr
from i18n import _

TIPOS = [("reativa", "Reativa: fundo + reação ao apertar teclas"), ("texto", "Texto: o teclado \"digita\" sozinho o que você escrever"),
         ("musica", "Música: o som do computador desenha formas e cores"),
         ("quadros", "Quadros: desenho tecla por tecla"), ("video", "Vídeo, GIF ou imagem espelhado no teclado")]


def _rgba(cor):
    c = Gdk.RGBA(); c.red, c.green, c.blue, c.alpha = cor[0] / 255, cor[1] / 255, cor[2] / 255, 1.0
    return c

def _lista_rgb(rgba):
    return [round(rgba.red * 255), round(rgba.green * 255), round(rgba.blue * 255)]


class AbaCriar:
    def __init__(self, app):
        self.app = app
        self.travado = False                    # True enquanto os controles são preenchidos por código
        self.degrades = {}; self.fundo = self.tx_fundo = self.mu_fundo = self.mu_regra = None
        self.versao = 0                         # muda a cada edição: a animação em teste é refeita na hora
        self.quadros = [{"cores": {}, "ms": 300}]; self.qi = 0
        self._previa = None; self._previa_i = 0
        self.travado = True
        self.raiz = self._montar()
        self.travado = False
        self._mostrar_quadro(); self._mudou_texto(); self._ver_degrades()

    # ---------- pequenos construtores ----------
    def _opcoes(self, pares, ao_mudar=None):
        d = Gtk.DropDown.new_from_strings([_(rot) for _c, rot in pares]); d.codigos = [cod for cod, _r in pares]
        d.connect("notify::selected", lambda *_: (ao_mudar or self._mudou)())
        return d
    @staticmethod
    def _codigo(d): return d.codigos[d.get_selected()]
    @staticmethod
    def _escolher(d, codigo):
        if codigo in d.codigos: d.set_selected(d.codigos.index(codigo))

    def _cor(self, cor, nome=""):
        """Quadrado de cor: clicar nele faz o círculo cromático da aba (à direita) ajustar esta cor."""
        q = self.grupo.quadrado((254, 254, 254), _(nome)); q.set_rgba(_rgba(cor))
        self._quadrados.setdefault(self._pagina, []).append(q)
        return q

    def _cor_mudou(self, q):
        if q is not self.pincel: self._mudou()                 # a cor do pincel não faz parte da animação

    def _ativar_cores_da_pagina(self):
        """Ao trocar de tipo, o círculo passa a ajustar a primeira cor da página (e some na página de vídeo, que não tem cores)."""
        qs = self._quadrados.get(self._codigo(self.tipo), [])
        self.coluna_cor.set_visible(bool(qs))
        if qs and self.grupo.ativo not in qs: self.grupo.ativar(qs[0])

    def _escala(self, lo, hi, passo, valor):
        e = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, passo); e.set_value(valor); e.set_hexpand(True); e.set_draw_value(True)
        e.connect("value-changed", lambda *_: self._mudou())
        return e

    @staticmethod
    def _linha(grade, n, rotulo, *widgets):
        """Linha da grade: rótulo à esquerda e os widgets à direita. Devolve (rótulo, caixa) para poder esconder a linha."""
        rot = Gtk.Label(label=_(rotulo) if rotulo else "", xalign=0); grade.attach(rot, 0, n, 1, 1)
        caixa = Gtk.Box(spacing=8, hexpand=True)
        for w in widgets: caixa.append(w)
        grade.attach(caixa, 1, n, 1, 1)
        return rot, caixa

    @staticmethod
    def _cor_rot(texto): return Gtk.Label(label=_(texto))

    def _linha_degrade(self, g, n, chave):
        """Linha "Direção do degradê" (só aparece quando o degradê está escolhido)."""
        sel = self.app.seletor_degrade(self._mudou)
        self.degrades[chave] = (sel, self._linha(g, n, "Direção do degradê", sel))
        return sel

    def _ver_degrades(self):
        """Mostra a linha de direção só onde o degradê está escolhido."""
        for chave, lista in (("reativa", self.fundo), ("texto", self.tx_fundo), ("musica_fundo", self.mu_fundo), ("musica_regra", self.mu_regra)):
            if chave not in self.degrades or lista is None: continue
            visivel = self._codigo(lista) == "degrade"
            for w in self.degrades[chave][1]: w.set_visible(visivel)

    def _mudou_degrade(self):
        self._ver_degrades(); self._mudou()

    # ---------- montagem ----------
    def _montar(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=10)
        c.append(Gtk.Label(label=_("Crie as suas animações. Use \"Testar no teclado\" para ver na hora (as mudanças entram sem parar o teste). "
                                   "Depois de salvar, elas aparecem na aba Animações marcadas com ★."), xalign=0, wrap=True))
        l = Gtk.Box(spacing=8)
        self.tipo = self._opcoes(TIPOS, self._trocou_tipo); self.tipo.set_hexpand(True); l.append(self.tipo); c.append(l)
        l = Gtk.Box(spacing=8)
        self.nome = Gtk.Entry(placeholder_text=_("nome da animação"), hexpand=True); l.append(self.nome)
        b = Gtk.Button(label=_("Salvar")); b.connect("clicked", lambda _b: self.salvar()); l.append(b); c.append(l)
        l = Gtk.Box(spacing=8); l.append(Gtk.Label(label=_("Salvas:")))
        self.salvas = Gtk.DropDown.new_from_strings(cr.listar()); self.salvas.set_hexpand(True); l.append(self.salvas)
        for rot, f in (("Abrir", self.abrir), ("Excluir", self.excluir), ("Nova", self.nova)):
            b = Gtk.Button(label=_(rot)); b.connect("clicked", lambda _b, f=f: f()); l.append(b)
        c.append(l)
        self.grupo = self.app.novo_grupo_cores(self._cor_mudou, compacto=True); self._quadrados = {}; self.pincel = None
        self.pilha = Gtk.Stack(hexpand=True)
        for nome, pagina in (("reativa", self._pagina_reativa), ("texto", self._pagina_texto), ("musica", self._pagina_musica),
                             ("quadros", self._pagina_quadros), ("video", self._pagina_video)):
            self._pagina = nome; self.pilha.add_named(pagina(), nome)
        self.coluna_cor = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.START)
        dica = Gtk.Label(label=_("Clique num quadrado de cor\npara ajustá-lo aqui."), xalign=0); dica.add_css_class("estado")
        for w in (self.grupo.rotulo, self.grupo.roda, dica): self.coluna_cor.append(w)
        meio = Gtk.Box(spacing=14); meio.append(self.pilha); meio.append(self.coluna_cor); c.append(meio)
        self._ativar_cores_da_pagina()
        self.testar = Gtk.ToggleButton(label=_("Testar no teclado"))
        self.testar.connect("toggled", lambda b: self.app.animar(b, self.parametros, _("Testar no teclado"), _("Parar o teste")))
        rolagem = Gtk.ScrolledWindow(vexpand=True, min_content_height=470, hscrollbar_policy=Gtk.PolicyType.NEVER); rolagem.set_child(c)
        fora = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_bottom=8, margin_start=10, margin_end=10)
        fora.prepend(rolagem); self.testar.set_margin_top(2); fora.append(self.testar)      # o botão de teste fica sempre visível, fora da rolagem
        return fora

    def _pagina_reativa(self):
        g = Gtk.Grid(row_spacing=8, column_spacing=12)
        p = cr.PADRAO_REATIVA
        self.fundo = self._opcoes(cr.FUNDOS, self._mudou_degrade); self.fundo.set_hexpand(True)
        self.fundo_cor = self._cor(p["fundo"]["cor"], "Fundo, cor 1"); self.fundo_cor2 = self._cor(p["fundo"]["cor2"], "Fundo, cor 2")
        self._linha(g, 0, "Fundo", self.fundo, self._cor_rot("cor 1"), self.fundo_cor, self._cor_rot("cor 2"), self.fundo_cor2)
        self.fundo_dir = self._linha_degrade(g, 1, "reativa")
        self.forma = self._opcoes(cr.FORMAS); self.forma.set_hexpand(True); self._escolher(self.forma, p["reacao"]["forma"])
        self._linha(g, 2, "Ao apertar uma tecla", self.forma)
        self.cor_modo = self._opcoes(cr.CORES_REACAO); self.cor_modo.set_hexpand(True); self.cor_reacao = self._cor(p["reacao"]["rgb"], "Cor da reação")
        self._linha(g, 3, "Cor da reação", self.cor_modo, self.cor_reacao)
        self.origem = self._opcoes(cr.ORIGENS); self.origem.set_hexpand(True)
        self._linha(g, 4, "Ponto de partida", self.origem)
        self.veloc = self._escala(0.3, 3.0, 0.1, 1.0); self._linha(g, 5, "Velocidade", self.veloc)
        self.tamanho = self._escala(0.4, 3.0, 0.1, 1.0); self._linha(g, 6, "Tamanho", self.tamanho)
        self.duracao = self._escala(0.2, 3.0, 0.1, 1.5); self._linha(g, 7, "Duração (s)", self.duracao)
        self.rastro = self._escala(0.0, 1.0, 0.05, p["reacao"]["rastro"]); self._linha(g, 8, "Rastro", self.rastro)
        dica = Gtk.Label(label=_("Rastro em 0: só a frente da forma fica acesa; aumentando, as teclas por onde ela passou continuam acesas "
                                 "e vão apagando (no cometa é o comprimento da cauda). O \"ponto de partida\" só vale para o cometa. "
                                 "Durante o teste, aperte teclas no teclado para ver a reação."), xalign=0, wrap=True)
        dica.add_css_class("estado"); g.attach(dica, 0, 9, 2, 1)
        return g

    def _pagina_texto(self):
        p = cr.PADRAO_TEXTO
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.texto = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=6, bottom_margin=6, left_margin=8, right_margin=8)
        self.texto.get_buffer().set_text(p["texto"]); self.texto.get_buffer().connect("changed", lambda *_: self._mudou_texto())
        rol = Gtk.ScrolledWindow(min_content_height=70, max_content_height=110, propagate_natural_height=True); rol.set_child(self.texto)
        moldura = Gtk.Frame(); moldura.set_child(rol); c.append(moldura)
        self.tx_aviso = Gtk.Label(label="", xalign=0, wrap=True); self.tx_aviso.add_css_class("estado"); c.append(self.tx_aviso)
        g = Gtk.Grid(row_spacing=8, column_spacing=12); c.append(g)
        self.tx_fundo = self._opcoes(cr.FUNDOS, self._mudou_degrade); self.tx_fundo.set_hexpand(True)
        self.tx_fundo_cor = self._cor(p["fundo"]["cor"], "Fundo, cor 1"); self.tx_fundo_cor2 = self._cor(p["fundo"]["cor2"], "Fundo, cor 2")
        self._linha(g, 0, "Fundo", self.tx_fundo, self._cor_rot("cor 1"), self.tx_fundo_cor, self._cor_rot("cor 2"), self.tx_fundo_cor2)
        self.tx_fundo_dir = self._linha_degrade(g, 1, "texto")
        self.tx_regra = self._opcoes(cr.REGRAS_TEXTO); self.tx_regra.set_hexpand(True); self._escolher(self.tx_regra, p["regra"])
        self.tx_cor = self._cor(p["rgb"], "Letras, cor 1"); self.tx_cor2 = self._cor(p["rgb2"], "Letras, cor 2")
        self._linha(g, 2, "Regra das cores", self.tx_regra, self._cor_rot("cor 1"), self.tx_cor, self._cor_rot("cor 2"), self.tx_cor2)
        self.tx_forma = self._opcoes(cr.FORMAS); self.tx_forma.set_hexpand(True); self._escolher(self.tx_forma, p["reacao"]["forma"])
        self._linha(g, 3, "A cada letra", self.tx_forma)
        self.tx_manter = self._opcoes(cr.MANTER); self.tx_manter.set_hexpand(True); self._escolher(self.tx_manter, p["manter"])
        self._linha(g, 4, "Letras já digitadas", self.tx_manter)
        self.tx_ritmo = self._escala(1.0, 15.0, 0.5, p["ritmo"]); self._linha(g, 5, "Letras por segundo", self.tx_ritmo)
        self.tx_irregular = Gtk.CheckButton(label=_("Ritmo irregular, como alguém digitando")); self.tx_irregular.set_active(p["irregular"])
        self.tx_shift = Gtk.CheckButton(label=_("Acender o Shift nas maiúsculas e símbolos")); self.tx_shift.set_active(p["shift"])
        for b in (self.tx_irregular, self.tx_shift): b.connect("toggled", lambda *_a: self._mudou())
        self._linha(g, 6, "", self.tx_irregular, self.tx_shift)
        self.tx_pausa = self._escala(0.0, 6.0, 0.1, p["pausa"]); self._linha(g, 7, "Pausa antes de repetir (s)", self.tx_pausa)
        self.tx_duracao = self._escala(0.2, 3.0, 0.1, p["reacao"]["duracao"]); self._linha(g, 8, "Duração do efeito (s)", self.tx_duracao)
        self.tx_tamanho = self._escala(0.4, 3.0, 0.1, p["reacao"]["tamanho"]); self._linha(g, 9, "Tamanho do efeito", self.tx_tamanho)
        self.tx_rastro = self._escala(0.0, 1.0, 0.05, p["reacao"]["rastro"]); self._linha(g, 10, "Rastro do efeito", self.tx_rastro)
        return c

    def _texto_atual(self):
        b = self.texto.get_buffer(); return b.get_text(b.get_start_iter(), b.get_end_iter(), False)

    def _mudou_texto(self):
        sem = sorted({ch for ch, k, _ in cr.teclas_do_texto(self._texto_atual(), self.app.nomes) if k is None})
        self.tx_aviso.set_text((_("Sem tecla no teclado (viram uma pausa):") + " " + " ".join(sem)) if sem else
                               _("Acentos usam a tecla da letra sem acento; quebra de linha é o Enter."))
        self._mudou()

    def _pagina_musica(self):
        p = cr.PADRAO_MUSICA
        g = Gtk.Grid(row_spacing=8, column_spacing=12)
        self.mu_forma = self._opcoes(cr.FORMAS_MUSICA); self.mu_forma.set_hexpand(True); self._escolher(self.mu_forma, p["forma"])
        self._linha(g, 0, "O som desenha", self.mu_forma)
        self.mu_regra = self._opcoes(cr.CORES_MUSICA, self._mudou_degrade); self.mu_regra.set_hexpand(True); self._escolher(self.mu_regra, p["regra"])
        self.mu_cor = self._cor(p["rgb"], "Som, cor 1"); self.mu_cor2 = self._cor(p["rgb2"], "Som, cor 2")
        self._linha(g, 1, "Regra das cores", self.mu_regra, self._cor_rot("cor 1"), self.mu_cor, self._cor_rot("cor 2"), self.mu_cor2)
        self.mu_regra_dir = self._linha_degrade(g, 2, "musica_regra"); self.mu_regra_dir.definir(p["direcao_cor"], p["origem_cor"])
        self.mu_fundo = self._opcoes(cr.FUNDOS, self._mudou_degrade); self.mu_fundo.set_hexpand(True); self._escolher(self.mu_fundo, p["fundo"]["modo"])
        self.mu_fundo_cor = self._cor(p["fundo"]["cor"], "Fundo, cor 1"); self.mu_fundo_cor2 = self._cor(p["fundo"]["cor2"], "Fundo, cor 2")
        self._linha(g, 3, "Fundo", self.mu_fundo, self._cor_rot("cor 1"), self.mu_fundo_cor, self._cor_rot("cor 2"), self.mu_fundo_cor2)
        self.mu_fundo_dir = self._linha_degrade(g, 4, "musica_fundo")
        self.mu_batida = self._opcoes(cr.BATIDAS); self.mu_batida.set_hexpand(True); self._escolher(self.mu_batida, p["batida"])
        self.mu_cor_batida = self._cor(p["rgb_batida"], "Cor da batida")
        self._linha(g, 5, "A cada batida", self.mu_batida, self.mu_cor_batida)
        self.mu_sens = self._escala(0.3, 3.0, 0.1, p["sensibilidade"]); self._linha(g, 6, "Sensibilidade", self.mu_sens)
        self.mu_suave = self._escala(0.0, 1.0, 0.05, p["suavizar"]); self._linha(g, 7, "Suavização", self.mu_suave)
        self.mu_espelhar = Gtk.CheckButton(label=_("Graves no centro e agudos nas pontas (espelhado)")); self.mu_espelhar.connect("toggled", lambda *_a: self._mudou())
        self._linha(g, 8, "", self.mu_espelhar)
        dica = Gtk.Label(label=_("Usa o som que estiver tocando no computador (música, vídeo, jogo). Sem som, só o fundo aparece. "
                                 "Sem \"espelhado\", os graves ficam à esquerda e os agudos à direita."), xalign=0, wrap=True)
        dica.add_css_class("estado"); g.attach(dica, 0, 9, 2, 1)
        return g

    def _pagina_quadros(self):
        from aula_controlador import LARG, ALT
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        dica = Gtk.Label(label=_("Clique ou arraste sobre as teclas para pintar com a cor do pincel; com o botão direito, apaga."), xalign=0, wrap=True)
        dica.add_css_class("estado"); c.append(dica)
        self.area = Gtk.DrawingArea(); self.area.set_content_width(LARG); self.area.set_content_height(ALT); self.area.set_draw_func(self._desenhar)
        for botao, apagar in ((1, False), (3, True)):
            ges = Gtk.GestureDrag(button=botao)
            ges.connect("drag-begin", lambda g_, x, y, a=apagar: self._pintar_em(x, y, a, inicio=True))
            ges.connect("drag-update", lambda g_, dx, dy, a=apagar: self._pintar_em(self._ini[0] + dx, self._ini[1] + dy, a))
            self.area.add_controller(ges)
        c.append(self.area)
        l = Gtk.Box(spacing=6); l.append(Gtk.Label(label=_("Pincel")))
        self.pincel = self._cor((255, 0, 0), "Pincel"); l.append(self.pincel)
        l.append(Gtk.Label(label=_("← clique para escolher a cor do pincel no círculo ao lado")))
        c.append(l)
        l = Gtk.Box(spacing=6)
        for rot, f in (("Pintar tudo", self._pintar_tudo), ("Apagar tudo", self._apagar_tudo), ("Copiar da aba Teclas", self._copiar_teclas)):
            b = Gtk.Button(label=_(rot), hexpand=True); b.connect("clicked", lambda _b, f=f: f()); l.append(b)
        c.append(l)
        l = Gtk.Box(spacing=6)
        b = Gtk.Button(label="◀"); b.connect("clicked", lambda _b: self._ir(self.qi - 1)); l.append(b)
        self.rot_quadro = Gtk.Label(label="", width_chars=14); l.append(self.rot_quadro)
        b = Gtk.Button(label="▶"); b.connect("clicked", lambda _b: self._ir(self.qi + 1)); l.append(b)
        for rot, f in (("+ Cópia", lambda: self._novo_quadro(True)), ("+ Vazio", lambda: self._novo_quadro(False)), ("Excluir quadro", self._excluir_quadro)):
            b = Gtk.Button(label=_(rot)); b.connect("clicked", lambda _b, f=f: f()); l.append(b)
        l.append(Gtk.Label(label="  " + _("Duração (ms)")))
        self.ms = Gtk.SpinButton.new_with_range(20, 10000, 10); self.ms.set_value(300); self.ms.connect("value-changed", lambda *_: self._mudou_ms()); l.append(self.ms)
        c.append(l)
        l = Gtk.Box(spacing=12)
        self.suave = Gtk.CheckButton(label=_("Transição suave entre os quadros")); self.suave.connect("toggled", lambda *_: self._mudou()); l.append(self.suave)
        self.previa = Gtk.ToggleButton(label=_("Pré-visualizar aqui")); self.previa.connect("toggled", self._alternar_previa); l.append(self.previa)
        c.append(l)
        return c

    def _pagina_video(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        l = Gtk.Box(spacing=8)
        self.arquivo = Gtk.Entry(placeholder_text=_("caminho do vídeo, GIF ou imagem"), hexpand=True); self.arquivo.connect("changed", lambda *_: self._mudou()); l.append(self.arquivo)
        b = Gtk.Button(label=_("Escolher…")); b.connect("clicked", lambda _b: self._escolher_arquivo()); l.append(b); c.append(l)
        dica = Gtk.Label(label=_("O arquivo toca em repetição e cada tecla mostra a cor da área correspondente da imagem (a imagem é esticada sobre o teclado). "
                                 "O som não é tocado. Vídeos com cores fortes e formas grandes ficam melhores: o teclado tem só 6 fileiras."), xalign=0, wrap=True)
        dica.add_css_class("estado"); c.append(dica)
        return c

    # ---------- estado -> definição ----------
    def definicao(self):
        tipo = self._codigo(self.tipo); nome = self.nome.get_text().strip()
        if tipo == "reativa":
            return {"tipo": "reativa", "nome": nome,
                    "fundo": self._def_fundo(self.fundo, self.fundo_cor, self.fundo_cor2, self.fundo_dir),
                    "reacao": {"forma": self._codigo(self.forma), "cor": self._codigo(self.cor_modo), "rgb": _lista_rgb(self.cor_reacao.get_rgba()),
                               "veloc": round(self.veloc.get_value(), 2), "tamanho": round(self.tamanho.get_value(), 2),
                               "duracao": round(self.duracao.get_value(), 2), "rastro": round(self.rastro.get_value(), 2),
                               "origem": self._codigo(self.origem)}}
        if tipo == "texto":
            return {"tipo": "texto", "nome": nome, "texto": self._texto_atual(),
                    "fundo": self._def_fundo(self.tx_fundo, self.tx_fundo_cor, self.tx_fundo_cor2, self.tx_fundo_dir),
                    "regra": self._codigo(self.tx_regra), "rgb": _lista_rgb(self.tx_cor.get_rgba()), "rgb2": _lista_rgb(self.tx_cor2.get_rgba()),
                    "manter": self._codigo(self.tx_manter), "ritmo": round(self.tx_ritmo.get_value(), 1), "irregular": self.tx_irregular.get_active(),
                    "shift": self.tx_shift.get_active(), "pausa": round(self.tx_pausa.get_value(), 1),
                    "reacao": {"forma": self._codigo(self.tx_forma), "veloc": 1.0, "tamanho": round(self.tx_tamanho.get_value(), 2),
                               "duracao": round(self.tx_duracao.get_value(), 2), "rastro": round(self.tx_rastro.get_value(), 2), "origem": "ultima"}}
        if tipo == "musica":
            return {"tipo": "musica", "nome": nome,
                    "fundo": self._def_fundo(self.mu_fundo, self.mu_fundo_cor, self.mu_fundo_cor2, self.mu_fundo_dir),
                    "forma": self._codigo(self.mu_forma), "regra": self._codigo(self.mu_regra),
                    "direcao_cor": self.mu_regra_dir.valor()[0], "origem_cor": self.mu_regra_dir.valor()[1],
                    "rgb": _lista_rgb(self.mu_cor.get_rgba()), "rgb2": _lista_rgb(self.mu_cor2.get_rgba()),
                    "batida": self._codigo(self.mu_batida), "rgb_batida": _lista_rgb(self.mu_cor_batida.get_rgba()),
                    "sensibilidade": round(self.mu_sens.get_value(), 2), "suavizar": round(self.mu_suave.get_value(), 2), "espelhar": self.mu_espelhar.get_active()}
        if tipo == "quadros":
            return {"tipo": "quadros", "nome": nome, "suave": self.suave.get_active(),
                    "quadros": [{"cores": {str(k): list(v) for k, v in q["cores"].items()}, "ms": int(q["ms"])} for q in self.quadros]}
        return {"tipo": "video", "nome": nome, "arquivo": self.arquivo.get_text().strip()}

    def _def_fundo(self, lista, cor, cor2, seletor):
        d, o = seletor.valor()
        return {"modo": self._codigo(lista), "cor": _lista_rgb(cor.get_rgba()), "cor2": _lista_rgb(cor2.get_rgba()), "direcao": d, "origem": o}

    def parametros(self):
        """Parâmetros para aula_animacoes.rodar durante o teste (a definição atual, sem precisar salvar)."""
        return {"nome": "(teste)", "definicao": self._def_atual, "versao": self.versao, "cor": (255, 255, 255), "cor2": (0, 0, 0), "veloc": 1.0, "brilho": 1.0}

    def _mudou(self):
        if self.travado: return
        self._def_atual = self.definicao(); self.versao += 1

    def _trocou_tipo(self):
        self.pilha.set_visible_child_name(self._codigo(self.tipo)); self._ativar_cores_da_pagina(); self._mudou()

    def carregar_definicao(self, d):
        self.travado = True
        try:
            self._escolher(self.tipo, d.get("tipo", "reativa")); self.pilha.set_visible_child_name(self._codigo(self.tipo)); self._ativar_cores_da_pagina()
            self.nome.set_text(d.get("nome", ""))
            if d.get("tipo") == "reativa":
                f = {**cr.PADRAO_REATIVA["fundo"], **d.get("fundo", {})}; r = {**cr.PADRAO_REATIVA["reacao"], **d.get("reacao", {})}
                self._escolher(self.fundo, f["modo"]); self.fundo_cor.set_rgba(_rgba(f["cor"])); self.fundo_cor2.set_rgba(_rgba(f["cor2"]))
                self.fundo_dir.definir(f.get("direcao", "horizontal"), f.get("origem", "borda1"))
                self._escolher(self.forma, r["forma"]); self._escolher(self.cor_modo, r["cor"]); self.cor_reacao.set_rgba(_rgba(r["rgb"]))
                self._escolher(self.origem, r["origem"])
                self.veloc.set_value(r["veloc"]); self.tamanho.set_value(r["tamanho"]); self.duracao.set_value(r["duracao"])
                self.rastro.set_value(cr.rastro_de({**d.get("reacao", {}), "forma": r["forma"]}))
            elif d.get("tipo") == "texto":
                p = cr.PADRAO_TEXTO; f = {**p["fundo"], **d.get("fundo", {})}; r = {**p["reacao"], **d.get("reacao", {})}
                self.texto.get_buffer().set_text(d.get("texto", ""))
                self._escolher(self.tx_fundo, f["modo"]); self.tx_fundo_cor.set_rgba(_rgba(f["cor"])); self.tx_fundo_cor2.set_rgba(_rgba(f["cor2"]))
                self.tx_fundo_dir.definir(f.get("direcao", "horizontal"), f.get("origem", "borda1"))
                self._escolher(self.tx_regra, d.get("regra", p["regra"])); self.tx_cor.set_rgba(_rgba(d.get("rgb", p["rgb"]))); self.tx_cor2.set_rgba(_rgba(d.get("rgb2", p["rgb2"])))
                self._escolher(self.tx_forma, r["forma"]); self._escolher(self.tx_manter, d.get("manter", p["manter"]))
                self.tx_ritmo.set_value(d.get("ritmo", p["ritmo"])); self.tx_irregular.set_active(bool(d.get("irregular", p["irregular"])))
                self.tx_shift.set_active(bool(d.get("shift", p["shift"]))); self.tx_pausa.set_value(d.get("pausa", p["pausa"]))
                self.tx_duracao.set_value(r["duracao"]); self.tx_tamanho.set_value(r["tamanho"])
                self.tx_rastro.set_value(cr.rastro_de({**d.get("reacao", {}), "forma": r["forma"]}))
            elif d.get("tipo") == "musica":
                p = {**cr.PADRAO_MUSICA, **d}; f = {**cr.PADRAO_MUSICA["fundo"], **d.get("fundo", {})}
                if p["regra"] in cr.REGRAS_ANTIGAS:                  # "altura"/"lados" de versões antigas viram degradê com direção
                    p["direcao_cor"], p["origem_cor"] = cr.REGRAS_ANTIGAS[p["regra"]]; p["regra"] = "degrade"
                self._escolher(self.mu_forma, p["forma"]); self._escolher(self.mu_regra, p["regra"]); self._escolher(self.mu_batida, p["batida"])
                self.mu_regra_dir.definir(p["direcao_cor"], p["origem_cor"])
                self.mu_fundo_dir.definir(f.get("direcao", "horizontal"), f.get("origem", "borda1"))
                self.mu_cor.set_rgba(_rgba(p["rgb"])); self.mu_cor2.set_rgba(_rgba(p["rgb2"])); self.mu_cor_batida.set_rgba(_rgba(p["rgb_batida"]))
                self._escolher(self.mu_fundo, f["modo"]); self.mu_fundo_cor.set_rgba(_rgba(f["cor"])); self.mu_fundo_cor2.set_rgba(_rgba(f["cor2"]))
                self.mu_sens.set_value(p["sensibilidade"]); self.mu_suave.set_value(p["suavizar"]); self.mu_espelhar.set_active(bool(p["espelhar"]))
            elif d.get("tipo") == "quadros":
                self.quadros = [{"cores": {int(k): tuple(v) for k, v in q.get("cores", {}).items()}, "ms": int(q.get("ms", 300))}
                                for q in d.get("quadros", [])] or [{"cores": {}, "ms": 300}]
                self.qi = 0; self.suave.set_active(bool(d.get("suave")))
            elif d.get("tipo") == "video":
                self.arquivo.set_text(d.get("arquivo", ""))
        finally:
            self.travado = False
        self._ver_degrades(); self._mostrar_quadro(); self._mudou_texto()

    # ---------- salvar / abrir ----------
    def _recarregar_salvas(self, selecionar=None):
        nomes = cr.listar(); self.salvas.set_model(Gtk.StringList.new(nomes))
        if selecionar in nomes: self.salvas.set_selected(nomes.index(selecionar))
        self.app.an_recarregar_lista()

    def _selecionada(self):
        nomes = cr.listar(); i = self.salvas.get_selected()
        return nomes[i] if nomes and i < len(nomes) else None

    def salvar(self):
        d = self.definicao()
        if not d["nome"]: self.app.dizer(_("Digite um nome para a animação.")); return
        if d["tipo"] == "video" and not os.path.isfile(os.path.expanduser(d["arquivo"])): self.app.dizer(_("Escolha um arquivo de vídeo, GIF ou imagem que exista.")); return
        cr.salvar(d); self._recarregar_salvas(d["nome"])
        self.app.dizer(_("Animação '{nome}' salva. Ela aparece na aba Animações como ★ {nome}.").format(nome=d["nome"]))

    def abrir(self):
        nome = self._selecionada()
        if not nome: self.app.dizer(_("Nenhuma animação salva.")); return
        try: self.carregar_definicao(cr.carregar(nome)); self.app.dizer(_("Animação '{nome}' aberta para edição.").format(nome=nome))
        except (OSError, ValueError) as e: self.app.dizer(_("Não foi possível abrir '{nome}':").format(nome=nome) + f" {e}")

    def excluir(self):
        nome = self._selecionada()
        if not nome: return
        cr.excluir(nome); self._recarregar_salvas(); self.app.dizer(_("Animação '{nome}' excluída.").format(nome=nome))

    def nova(self):
        tipo = self._codigo(self.tipo)
        self.carregar_definicao(copy.deepcopy({"reativa": cr.PADRAO_REATIVA, "texto": cr.PADRAO_TEXTO, "musica": cr.PADRAO_MUSICA, "quadros": cr.PADRAO_QUADROS, "video": cr.PADRAO_VIDEO}[tipo]))
        self.app.dizer(_("Animação nova (ainda não salva)."))

    def _escolher_arquivo(self):
        d = Gtk.FileDialog(title=_("Vídeo, GIF ou imagem"))
        def pronto(dlg, res):
            try: f = dlg.open_finish(res)
            except GLib.Error: return
            self.arquivo.set_text(f.get_path())
        d.open(self.app.get_active_window(), None, pronto)

    # ---------- editor de quadros ----------
    def _desenhar(self, area, cx, w, h):
        cores = self.quadros[(self._previa_i if self._previa else self.qi) % len(self.quadros)]["cores"]
        cx.set_source_rgb(.08, .08, .1); cx.paint()
        for k, (x, y, kw, kh) in self.app.rects.items():
            r, g, b = cores.get(k, (0, 0, 0))
            cx.set_source_rgb(r / 255, g / 255, b / 255); cx.rectangle(x + 2, y + 2, kw - 4, kh - 4); cx.fill()
            cx.set_source_rgb(.35, .35, .4); cx.set_line_width(1); cx.rectangle(x + 2.5, y + 2.5, kw - 5, kh - 5); cx.stroke()
            lum = .3 * r + .6 * g + .1 * b
            cx.set_source_rgb(*((0, 0, 0) if lum > 130 else (.85, .85, .85))); cx.set_font_size(8)
            cx.move_to(x + 4, y + 13); cx.show_text(_(self.app.nomes.get(k, str(k)))[:10])

    def _tecla_em(self, x, y):
        for k, (kx, ky, kw, kh) in self.app.rects.items():
            if kx <= x < kx + kw and ky <= y < ky + kh: return k
        return None

    def _pintar_em(self, x, y, apagar, inicio=False):
        if inicio: self._ini = (x, y)
        k = self._tecla_em(x, y)
        if k is None: return
        cores = self.quadros[self.qi]["cores"]
        if apagar: cores.pop(k, None)
        else: cores[k] = tuple(_lista_rgb(self.pincel.get_rgba()))
        self.area.queue_draw(); self._mudou()

    def _pintar_tudo(self):
        cor = tuple(_lista_rgb(self.pincel.get_rgba()))
        self.quadros[self.qi]["cores"] = {k: cor for k in aula.TECLAS_VALIDAS}; self.area.queue_draw(); self._mudou()
    def _apagar_tudo(self):
        self.quadros[self.qi]["cores"] = {}; self.area.queue_draw(); self._mudou()
    def _copiar_teclas(self):
        cores = {k: self.app.fundo for k in self.app.rects} if any(self.app.fundo) else {}          # cor de fundo da aba Teclas, com as cores próprias por cima
        cores.update(self.app.cores)
        self.quadros[self.qi]["cores"] = {k: tuple(min(255, x) for x in v) for k, v in cores.items()}; self.area.queue_draw(); self._mudou()

    def _mostrar_quadro(self):
        self.travado = True
        self.rot_quadro.set_text(_("Quadro {i} de {n}").format(i=self.qi + 1, n=len(self.quadros))); self.ms.set_value(self.quadros[self.qi]["ms"])
        self.travado = False
        self.area.queue_draw()
    def _ir(self, i):
        self.qi = i % len(self.quadros); self._mostrar_quadro()
    def _novo_quadro(self, copia):
        atual = self.quadros[self.qi]
        self.quadros.insert(self.qi + 1, {"cores": dict(atual["cores"]) if copia else {}, "ms": atual["ms"]})
        self.qi += 1; self._mostrar_quadro(); self._mudou()
    def _excluir_quadro(self):
        if len(self.quadros) == 1: self.quadros[0] = {"cores": {}, "ms": self.quadros[0]["ms"]}
        else: del self.quadros[self.qi]; self.qi = min(self.qi, len(self.quadros) - 1)
        self._mostrar_quadro(); self._mudou()
    def _mudou_ms(self):
        if self.travado: return
        self.quadros[self.qi]["ms"] = int(self.ms.get_value()); self._mudou()

    def _alternar_previa(self, botao):
        if self._previa: GLib.source_remove(self._previa); self._previa = None
        if not botao.get_active(): self.area.queue_draw(); return
        self._previa_i = self.qi
        def passo():
            self._previa_i = (self._previa_i + 1) % len(self.quadros); self.area.queue_draw()
            self._previa = GLib.timeout_add(max(20, self.quadros[self._previa_i]["ms"]), passo)
            return False
        self._previa = GLib.timeout_add(max(20, self.quadros[self._previa_i]["ms"]), passo)
