"""Captura da tela no Wayland/GNOME + PipeWire + GStreamer.
1º tenta a interface do próprio GNOME (org.gnome.Mutter.ScreenCast, a do gravador de tela): não abre janela de aprovação.
Se ela não existir, usa o portal xdg-desktop-portal (ScreenCast), que pede aprovação numa janela do sistema.
Uso: cap = CapturaTela(); cap.iniciar(); quadro = cap.quadro()  ->  PIL.Image RGB (LARG x ALT) ou None; cap.parar()."""
import os, time
from i18n import _
import gi
gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0")
from gi.repository import Gio, GLib, Gst, GstApp
from PIL import Image

LARG, ALT = 360, 100                    # resolução intermediária (o teclado tem proporção ~3,6:1)
TOKEN_ARQ = os.path.expanduser("~/.config/aula-tela-token")
PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
MUTTER = "org.gnome.Mutter.ScreenCast"


class ErroCaptura(Exception): pass


class CapturaTela:
    def __init__(self):
        Gst.init(None)
        self.pipeline = self.sink = self.sessao = self.sessao_mutter = None
        self._n = 0

    # ---- portal ----
    def _pedido(self, metodo, tipo, args, opcoes, espera=90.0):
        """Chama um método do portal e espera a resposta (sinal Request.Response)."""
        self._n += 1; token = f"aula{os.getpid()}x{self._n}"
        opcoes["handle_token"] = GLib.Variant("s", token)
        caminho = f"/org/freedesktop/portal/desktop/request/{self.remetente}/{token}"
        resp = {}
        def cb(con, remetente, path, iface, sinal, params): resp["r"] = params.unpack()
        sid = self.con.signal_subscribe(PORTAL[0], "org.freedesktop.portal.Request", "Response", caminho, None, Gio.DBusSignalFlags.NONE, cb)
        try:
            self.con.call_sync(PORTAL[0], PORTAL[1], "org.freedesktop.portal.ScreenCast", metodo,
                               GLib.Variant(tipo, (*args, opcoes)), None, Gio.DBusCallFlags.NONE, -1, None)
            fim = time.time() + espera
            while "r" not in resp and time.time() < fim:
                while self.ctx.iteration(False): pass
                time.sleep(0.02)
        finally:
            self.con.signal_unsubscribe(sid)
        if "r" not in resp: raise ErroCaptura(_("o portal não respondeu (a janela de aprovação foi ignorada?)"))
        codigo, resultado = resp["r"]
        if codigo != 0: raise ErroCaptura(_("compartilhamento de tela recusado ou cancelado"))
        return resultado

    # ---- GNOME (Mutter), sem janela de aprovação ----
    def _iniciar_mutter(self, espera=8.0):
        chamar = lambda caminho, iface, metodo, args=None: self.con.call_sync(MUTTER, caminho, iface, metodo, args, None, Gio.DBusCallFlags.NONE, 5000, None)
        sessao = chamar("/org/gnome/Mutter/ScreenCast", MUTTER, "CreateSession", GLib.Variant("(a{sv})", ({},))).unpack()[0]
        try:
            fluxo = chamar(sessao, MUTTER + ".Session", "RecordMonitor",
                           GLib.Variant("(sa{sv})", ("", {"cursor-mode": GLib.Variant("u", 1)}))).unpack()[0]   # "" = monitor principal
            no = {}
            def cb(con, remetente, path, iface, sinal, params): no["id"] = params.unpack()[0]
            sid = self.con.signal_subscribe(MUTTER, MUTTER + ".Stream", "PipeWireStreamAdded", fluxo, None, Gio.DBusSignalFlags.NONE, cb)
            try:
                chamar(sessao, MUTTER + ".Session", "Start")
                fim = time.time() + espera
                while "id" not in no and time.time() < fim:
                    while self.ctx.iteration(False): pass
                    time.sleep(0.02)
            finally:
                self.con.signal_unsubscribe(sid)
            if "id" not in no: raise ErroCaptura(_("o GNOME não entregou o fluxo de vídeo da tela"))
        except Exception:
            try: chamar(sessao, MUTTER + ".Session", "Stop")
            except GLib.Error: pass
            raise
        self.sessao_mutter = sessao
        return no["id"]

    def _montar(self, origem):
        desc = (f"pipewiresrc {origem} always-copy=true ! videoconvert ! videoscale ! "
                f"video/x-raw,format=RGB,width={LARG},height={ALT} ! appsink name=sink drop=true max-buffers=1 sync=false")
        self.pipeline = Gst.parse_launch(desc)
        self.sink = self.pipeline.get_by_name("sink")
        self.pipeline.set_state(Gst.State.PLAYING)

    def iniciar(self, ao_status=None):
        self.ctx = GLib.MainContext.new(); self.ctx.push_thread_default()
        self.con = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.remetente = self.con.get_unique_name()[1:].replace(".", "_")
        try:
            no = self._iniciar_mutter()
            self._montar(f"path={no}")
            if ao_status: ao_status(_("Captura de tela ativa."))
            return
        except GLib.Error as e:
            if "inhibited" in str(e):              # o GNOME recusa captura com a sessão bloqueada (e o portal ficaria 90 s esperando)
                raise ErroCaptura(_("a tela do computador está bloqueada; desbloqueie e inicie de novo"))
        except ErroCaptura:
            pass                                   # sem a interface do GNOME: cai no portal
        if ao_status: ao_status(_("Criando sessão de captura de tela…"))
        r = self._pedido("CreateSession", "(a{sv})", (), {"session_handle_token": GLib.Variant("s", f"aulasess{os.getpid()}")})
        self.sessao = r["session_handle"]
        op = {"types": GLib.Variant("u", 1), "multiple": GLib.Variant("b", False), "cursor_mode": GLib.Variant("u", 1),
              "persist_mode": GLib.Variant("u", 2)}
        try: op["restore_token"] = GLib.Variant("s", open(TOKEN_ARQ).read().strip())
        except OSError: pass
        self._pedido("SelectSources", "(oa{sv})", (self.sessao,), op)
        if ao_status: ao_status(_("Aprove o compartilhamento de tela na janela que o sistema abriu (escolha o monitor)."))
        r = self._pedido("Start", "(osa{sv})", (self.sessao, ""), {})
        if r.get("restore_token"):
            try:
                os.makedirs(os.path.dirname(TOKEN_ARQ), exist_ok=True); open(TOKEN_ARQ, "w").write(r["restore_token"])
            except OSError: pass
        fluxos = r.get("streams") or []
        if not fluxos: raise ErroCaptura(_("nenhuma tela foi compartilhada"))
        no = fluxos[0][0]
        res, lista_fd = self.con.call_with_unix_fd_list_sync(
            PORTAL[0], PORTAL[1], "org.freedesktop.portal.ScreenCast", "OpenPipeWireRemote",
            GLib.Variant("(oa{sv})", (self.sessao, {})), None, Gio.DBusCallFlags.NONE, -1, None, None)
        fd = os.dup(lista_fd.get(res.unpack()[0]))
        self._montar(f"fd={fd} path={no}")
        if ao_status: ao_status(_("Captura de tela ativa."))

    def quadro(self):
        """Último quadro como PIL.Image RGB (LARG x ALT), ou None se ainda não chegou nenhum."""
        if not self.sink: return None
        amostra = self.sink.try_pull_sample(5 * Gst.MSECOND)
        if not amostra: return None
        buf = amostra.get_buffer(); ok, info = buf.map(Gst.MapFlags.READ)
        if not ok: return None
        try: dados = bytes(info.data)
        finally: buf.unmap(info)
        if len(dados) < LARG * ALT * 3: return None
        return Image.frombytes("RGB", (LARG, ALT), dados[:LARG * ALT * 3])

    def parar(self):
        if self.pipeline: self.pipeline.set_state(Gst.State.NULL); self.pipeline = None
        if self.sessao_mutter:
            try: self.con.call_sync(MUTTER, self.sessao_mutter, MUTTER + ".Session", "Stop", None, None, Gio.DBusCallFlags.NONE, 3000, None)
            except GLib.Error: pass
            self.sessao_mutter = None
        if self.sessao:
            try:
                self.con.call_sync(PORTAL[0], self.sessao, "org.freedesktop.portal.Session", "Close", None, None, Gio.DBusCallFlags.NONE, -1, None)
            except GLib.Error: pass
            self.sessao = None


class CapturaVideo(CapturaTela):
    """Mesma interface da CapturaTela, mas a imagem vem de um arquivo de vídeo (tocado em tempo real, em repetição)."""
    def __init__(self, arquivo):
        super().__init__(); self.arquivo = os.path.abspath(arquivo)

    def iniciar(self, ao_status=None):
        if not os.path.isfile(self.arquivo): raise ErroCaptura(_("vídeo não encontrado:") + f" {self.arquivo}")
        local = self.arquivo.replace("\\", "\\\\").replace('"', '\\"')
        desc = (f'filesrc location="{local}" ! decodebin ! '
                f"videoconvert ! videoscale ! video/x-raw,format=RGB,width={LARG},height={ALT} ! "
                f"appsink name=sink drop=true max-buffers=1 sync=true")
        self.pipeline = Gst.parse_launch(desc)
        self.sink = self.pipeline.get_by_name("sink")
        self.pipeline.set_state(Gst.State.PLAYING)
        if ao_status: ao_status(_("Vídeo em reprodução."))

    def quadro(self):
        msg = self.pipeline.get_bus().pop_filtered(Gst.MessageType.EOS | Gst.MessageType.ERROR) if self.pipeline else None
        if msg is not None:
            if msg.type == Gst.MessageType.ERROR: raise ErroCaptura(_("não foi possível decodificar o vídeo"))
            self.pipeline.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, 0)   # fim: volta ao começo
        return super().quadro()
