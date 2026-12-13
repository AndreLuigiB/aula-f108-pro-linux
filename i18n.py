"""Tradução da interface. O texto de origem no código é o português; as outras línguas ficam em locale/<idioma>.json
({"texto em português": "tradução"}). Ordem de escolha do idioma: variável LUZES_LANG (ex.: LUZES_LANG=en ./aula-controlador) > idioma escolhido no
aplicativo (~/.config/aula-f108-pro-linux.json, "idioma": "pt" ou "en") > idioma do sistema (LANGUAGE, LC_ALL, LC_MESSAGES, LANG).
Português -> sem tradução; outro idioma sem arquivo próprio -> inglês. Texto sem tradução aparece em português.

Para traduzir para uma nova língua: copie locale/en.json para locale/<código>.json (ex.: es.json) e troque os valores."""
import json, os

_PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locale")
PREFERENCIA = os.path.expanduser("~/.config/aula-f108-pro-linux.json")
_ANTIGA = os.path.expanduser("~/.config/luzes-rgb.json")      # nome usado quando o projeto se chamava luzes-rgb
IDIOMAS = [("auto", "Automático (idioma do sistema)"), ("pt", "Português"), ("en", "English")]


def escolhido():
    """Idioma escolhido no aplicativo: "auto", "pt" ou "en"."""
    try:
        arq = PREFERENCIA if os.path.exists(PREFERENCIA) or not os.path.exists(_ANTIGA) else _ANTIGA
        with open(arq, encoding="utf-8") as f: v = json.load(f).get("idioma", "auto")
        return v if v in [c for c, _r in IDIOMAS] else "auto"
    except (OSError, ValueError, AttributeError):
        return "auto"


def escolher(codigo):
    """Guarda o idioma escolhido no aplicativo (vale a partir da próxima vez que um aplicativo abrir)."""
    try:
        with open(PREFERENCIA, encoding="utf-8") as f: d = json.load(f)
        if not isinstance(d, dict): d = {}
    except (OSError, ValueError):
        d = {}
    d["idioma"] = codigo
    os.makedirs(os.path.dirname(PREFERENCIA), exist_ok=True)
    with open(PREFERENCIA, "w", encoding="utf-8") as f: json.dump(d, f)


def _idioma():
    forcado = os.environ.get("LUZES_LANG", "").strip().lower()
    if forcado: return forcado.split("_")[0]
    if escolhido() != "auto": return escolhido()
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var, "")
        if v:
            v = v.split(":")[0].split(".")[0].split("@")[0].split("_")[0].lower()
            return "en" if v in ("c", "posix") else v
    return "en"


IDIOMA = _idioma()
_T = {}
if IDIOMA != "pt":
    for arq in (f"{IDIOMA}.json", "en.json"):
        try:
            with open(os.path.join(_PASTA, arq), encoding="utf-8") as f: _T = json.load(f)
            break
        except (OSError, ValueError):
            pass


_FALTAM = os.environ.get("LUZES_I18N_FALTAM")      # para tradutores: grava neste arquivo os textos sem tradução


def _(texto):
    """Texto traduzido para o idioma do sistema (ou o próprio texto, se não houver tradução)."""
    r = _T.get(texto)
    if r is not None: return r
    if _FALTAM and IDIOMA != "pt" and isinstance(texto, str) and texto.strip():
        try:
            with open(_FALTAM, "a", encoding="utf-8") as f: f.write(json.dumps(texto, ensure_ascii=False) + "\n")
        except OSError: pass
    return texto
