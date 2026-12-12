#!/usr/bin/python3
"""Maono PD100X controlador de cor: janela com botões para as predefinições do microfone,
campo para enviar qualquer valor (0-255), liga/desliga e brilho."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
import maono_pd100x as mic

BOTOES = [
    ("Laranja", 0), ("Verde", 1), ("Ciano", 2), ("Magenta", 3), ("Arco-íris", 4),
    ("Laranja pulsando", 5), ("Verde pulsando", 6), ("Ciano pulsando", 7), ("Magenta pulsando", 8),
    ("RGB pulsando", 9), ("RGB 1/4 pulsando", 10), ("RGB pulsando 1/4 invertido", 11),
]
CSS = b"""
button.cor { padding: 10px 6px; }
.estado { font-size: 12px; opacity: .75; }
"""

class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="br.luigi.MaonoPD100XCor")
    def do_activate(self):
        if self.get_windows():                      # já aberto: clicar no ícone de novo só traz a janela para a frente
            self.get_windows()[0].present(); return
        css = Gtk.CssProvider(); css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(self.get_active_window().get_display() if self.get_active_window() else __import__("gi.repository.Gdk", fromlist=["Gdk"]).Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        w = Gtk.ApplicationWindow(application=self, title="Maono PD100X controlador de cor")
        w.set_default_size(460, -1)
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                        margin_top=14, margin_bottom=14, margin_start=14, margin_end=14)
        w.set_child(caixa)

        grade = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        for i, (nome, v) in enumerate(BOTOES):
            b = Gtk.Button(label=f"{nome}  ({v})"); b.add_css_class("cor")
            b.connect("clicked", lambda _b, v=v: self.enviar_preset(v))
            grade.attach(b, i % 2, i // 2, 1, 1)
        self.ultimo = None          # último número enviado diferente de 255
        self.travado = False
        self.btn_trava = Gtk.Button(label="Travar cor (255)"); self.btn_trava.add_css_class("cor")
        self.btn_trava.connect("clicked", lambda _b: self.alternar_trava())
        n = len(BOTOES); grade.attach(self.btn_trava, n % 2, n // 2, 1, 1)
        caixa.append(grade)

        linha = Gtk.Box(spacing=8)
        self.entrada = Gtk.Entry(placeholder_text="valor 0 a 255", hexpand=True)
        self.entrada.set_input_purpose(Gtk.InputPurpose.DIGITS)
        self.entrada.connect("activate", lambda _e: self.enviar_campo())
        env = Gtk.Button(label="Enviar valor"); env.connect("clicked", lambda _b: self.enviar_campo())
        linha.append(self.entrada); linha.append(env); caixa.append(linha)

        linha2 = Gtk.Box(spacing=8)
        lig = Gtk.Button(label="Ligar luz", hexpand=True); lig.connect("clicked", lambda _b: self.enviar_reg(0x2036, 1, "luz ligada"))
        des = Gtk.Button(label="Desligar luz", hexpand=True); des.connect("clicked", lambda _b: self.enviar_reg(0x2036, 0, "luz desligada"))
        linha2.append(lig); linha2.append(des); caixa.append(linha2)

        linha3 = Gtk.Box(spacing=8)
        linha3.append(Gtk.Label(label="Brilho"))
        self.brilho = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 99, 1)
        self.brilho.set_value(80); self.brilho.set_hexpand(True); self.brilho.set_draw_value(True)
        self._timer = None
        self.brilho.connect("value-changed", self.brilho_mudou)
        linha3.append(self.brilho); caixa.append(linha3)

        self.estado = Gtk.Label(label="Pronto.", xalign=0); self.estado.add_css_class("estado")
        self.estado.set_wrap(True); caixa.append(self.estado)
        w.present()

    def dizer(self, txt): self.estado.set_text(txt)

    def enviar_reg(self, addr, valor, ok):
        try:
            mic.enviar(bytes([3, addr & 0xFF, addr >> 8, valor & 0xFF, 0])); self.dizer(f"Enviado: {ok}.")
        except BaseException as e:
            self.dizer(f"Erro ao falar com o microfone: {e}")

    def enviar_preset(self, v):
        if v == 255: return self.alternar_trava()
        self.ultimo = v
        self.enviar_reg(0x2038, v, f"predefinição {v}")
        self.marcar_trava(False)

    def marcar_trava(self, travado):
        self.travado = travado
        self.btn_trava.set_label(f"Destravar ({self.ultimo})" if travado else "Travar cor (255)")

    def alternar_trava(self):
        if not self.travado:
            if self.ultimo is None:      # ainda não enviei nada: lê o valor atual do microfone
                try:
                    with mic.Sessao() as s: self.ultimo = s.ler(0x2038)
                except BaseException as e:
                    self.dizer(f"Não consegui ler o valor atual: {e}"); return
            self.enviar_reg(0x2038, 255, "255 (cor travada)")
            self.marcar_trava(True)
        else:
            self.enviar_reg(0x2038, self.ultimo, f"predefinição {self.ultimo} (destravado)")
            self.marcar_trava(False)

    def enviar_campo(self):
        t = self.entrada.get_text().strip()
        if not t.isdigit() or int(t) > 255: self.dizer("Digite um número inteiro de 0 a 255."); return
        n = int(t)
        if n == 255: return self.alternar_trava() if not self.travado else self.dizer("Já está travado.")
        self.ultimo = n; self.marcar_trava(False)
        self.enviar_reg(0x2038, n, f"predefinição {n}" + (" (fora da tabela 0 a 12: pode bugar)" if 12 < n < 255 else ""))

    def brilho_mudou(self, escala):   # espera o usuário parar de arrastar
        if self._timer: GLib.source_remove(self._timer)
        self._timer = GLib.timeout_add(250, self._aplicar_brilho)
    def _aplicar_brilho(self):
        self._timer = None
        n = int(self.brilho.get_value()); self.enviar_reg(0x2037, n, f"brilho {n}"); return False

if __name__ == "__main__":
    App().run(None)
