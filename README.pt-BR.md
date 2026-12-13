# AULA F108 Pro no Linux — RGB, cor por tecla, animações e tela

**[Read in English](README.md)**

Aplicativo para Linux (GTK 4, Python) que controla o teclado **AULA F108 Pro** **sem o programa do fabricante, sem Windows e sem
root**:

- os 19 efeitos de fábrica, com cor, brilho, velocidade e direção;
- cor por tecla gravada no teclado, com padrões de arco-íris e degradê;
- animações em tempo real calculadas no PC: de ambiente, **reativas** (a luz segue as teclas que você aperta), de **música** (reagem
  ao que está tocando), **espelho da tela** (ambilight) e **as suas próprias**, feitas num editor embutido;
- imagens, GIFs e vídeos na tela de 240×135 do teclado, e acerto do relógio;
- trava da tecla Windows e tempo para apagar.

Aparelho: **AULA F108 Pro** com tela LCD, com fio (USB `0c45:800a`). O dongle 2,4 GHz (`05ac:024f`) funciona só para os efeitos
de fábrica. **Não** é o modelo "V2", com display de pontos 7×7 (USB `38a6:2739`); para esse, veja
[ViktorGozhiy/aula-f108-pro-v2](https://github.com/ViktorGozhiy/aula-f108-pro-v2).

O protocolo foi obtido de capturas USB do programa oficial para Windows, a partir do trabalho de
[parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT). Detalhes: [docs/PROTOCOL.md](docs/PROTOCOL.md) (em inglês).

A interface está em **português** e **inglês**: segue o idioma do sistema (inglês quando não há tradução para ele) e a lista 🌐 na
barra de abas troca o idioma.

---

## Sumário
- [Telas](#telas)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Usando o aplicativo](#usando-o-aplicativo)
- [Sincronia com lâmpada](#sincronia-com-lâmpada)
- [Linha de comando e biblioteca](#linha-de-comando-e-biblioteca)
- [Onde ficam as configurações](#onde-ficam-as-configurações)
- [Segurança: o que não fazer](#segurança-o-que-não-fazer)
- [Limitações conhecidas](#limitações-conhecidas)
- [Traduções](#traduções)
- [Arquivos](#arquivos)
- [Créditos e licença](#créditos-e-licença)

## Telas

| Efeitos | Cor por tecla | Animações em tempo real |
|---|---|---|
| ![](docs/img/teclado-efeitos.png) | ![](docs/img/teclado-teclas.png) | ![](docs/img/teclado-animacoes.png) |
| **Criar a sua animação** | **Tela do teclado** | **Atalhos** |
| ![](docs/img/teclado-criar.png) | ![](docs/img/teclado-tela.png) | ![](docs/img/teclado-atalhos.png) |

## Requisitos

- Linux com **GTK 4** e **PyGObject** (Python 3.10+). Desenvolvido e testado no Ubuntu com GNOME (Wayland).
- **GStreamer** + **PipeWire** para o espelho da tela e as animações de música (`pw-record`).
- **Pillow** para imagens/GIFs na tela do teclado.

Ubuntu/Debian:

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil pipewire-bin
```

Fedora: `sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils`
Arch: `sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire`

O espelho da tela usa a interface de captura do próprio GNOME (`org.gnome.Mutter.ScreenCast`, sem janela de permissão) e, em outros
ambientes, o portal ScreenCast do `xdg-desktop-portal` (pede permissão uma vez).

## Instalação

```bash
git clone https://github.com/AndreLuigiB/aula-f108-pro-linux.git
cd aula-f108-pro-linux
./install.sh
```

O instalador:
1. confere os pacotes do sistema acima;
2. põe o **AULA F108 Pro controlador** no menu de aplicativos (em `~/.local/share`, sem root);
3. oferece instalar a **regra udev** de `udev/` (pede `sudo`). Ela dá ao usuário logado acesso às interfaces HID do teclado, e
   assim o aplicativo nunca precisa de root. Se o teclado já estava conectado, desconecte e conecte o cabo uma vez depois.

Regra udev à mão:

```bash
sudo cp udev/60-aula-f108.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add
```

O arquivo precisa manter o prefixo `60-`: regras de número 70 ou mais rodam depois do `uaccess` e não têm efeito.

**Atualizar:** `git pull` na pasta (o atalho do menu roda direto dela). **Desinstalar:** `./uninstall.sh` (as configurações em
`~/.config` ficam).

## Usando o aplicativo

Toda mudança vai para o teclado na hora; não há botão "aplicar".

### Efeitos
Os 19 efeitos de fábrica (Static, SingleOn, SingleOff, Glittering, Falling, Colourful, Breath, Spectrum, Outward, Scrolling,
Rolling, Rotating, Explode, Launch, Ripples, Flowing, Pulsating, Tilt, Shuttle) e o Apagado, com cor, "Colorido" (arco-íris),
brilho 1–5, velocidade 1–5 e direção. As combinações podem ser salvas com nome.
É a única aba que também funciona pelo dongle 2,4 GHz.

### Teclas (cor por tecla)
Clique numa tecla ou arraste um retângulo para selecionar; Shift/Ctrl soma ou tira teclas. Com "Pintar ao selecionar" marcado, as
teclas selecionadas já pegam a cor atual. Os dois quadrados, **Cor das teclas** e **Cor de fundo** (das teclas sem cor própria),
usam o mesmo círculo cromático: clique num quadrado para escolher qual o círculo ajusta. Padrões: **arco-íris** e **degradê**, cada
um na horizontal ou na vertical, partindo de uma das bordas ou do centro. Os perfis podem ser salvos com nome. O resultado fica
gravado na memória do teclado e continua lá depois de desconectar.

### Animações (em tempo real)
Animações calculadas no PC e enviadas ao teclado a uns 15–20 quadros por segundo:
- **Ambiente**: onda arco-íris, respiração, onda de duas cores, chuva, fogo, estrelas piscando;
- **Reativas** (reagem às teclas que você aperta): brilho, ondas, arco-íris;
- **Música** (reagem ao que toca no PC): barras de espectro, pulso do grave, arco-íris pelo volume, colunas coloridas, flash na
  batida, ondas na batida;
- **Espelhar a tela** (ambilight): cada tecla mostra a cor média da área correspondente da tela;
- as suas animações da aba **Criar**, marcadas com ★.

Cor principal, segunda cor, velocidade e brilho mudam ao vivo. Quando a animação para, o teclado volta ao perfil gravado nele.

### Criar
Editor de animações próprias, salvas em `~/.config/aula-animacoes/`. "Testar no teclado" mostra as mudanças ao vivo.
- **Reativa**: um fundo (sólido, degradê, arco-íris…) e uma forma que sai de cada tecla apertada: tecla, onda circular, explosão,
  linha, coluna, cruz, X, varredura ou cometa. Velocidade, tamanho, duração e **rastro**.
- **Texto**: o teclado "digita" um texto sozinho, acendendo a tecla de cada caractere, com regras de cor, ritmo regular ou humano, e
  letras que somem ou ficam acesas.
- **Música**: o som desenha uma forma (barras, linhas, colunas, VU, círculo, pulso, cintilar) com uma regra de cor (fixa, degradê,
  pela frequência, pelo nível, ciclo, troca na batida) e um efeito opcional na batida (flash, onda, X, varredura).
- **Quadros**: pinte as teclas quadro a quadro, defina a duração de cada um e a transição, seca ou suave.
- **Vídeo**: um vídeo, GIF ou imagem espelhado nas teclas.

Todo degradê (fundos e regras de cor) pode ser horizontal ou vertical e partir de uma das bordas ou do centro.

### Tela
Envie uma imagem, GIF ou vídeo para a tela de 240×135 do teclado (até 255 quadros; uns 2 s por quadro para enviar), com opções de
preencher/esticar, e acerte o relógio do teclado pelo do PC. O envio pausa a animação em andamento e a retoma depois.

### Atalhos
- Botões que fazem o mesmo que os atalhos Fn da iluminação (liga/desliga, efeito seguinte/anterior, próxima cor, brilho ±,
  velocidade ±).
- **Trava da tecla Windows** (Fn + Win).
- **Tempo para apagar**: desliga a luz do teclado depois de 1, 5 ou 30 minutos sem uso, ou nunca.
- Uma lista de todos os atalhos Fn do teclado.

As luzes laterais, a barra do logo, as opções da tela, a conexão e o modo de sistema são tratados dentro do teclado: a tecla Fn nunca
chega ao PC e não se conhece comando USB para eles (o programa oficial também não controla as luzes laterais deste modelo).

## Sincronia com lâmpada

Enquanto o aplicativo está aberto, ele publica a cor atual do teclado (efeito, perfil por tecla ou o quadro atual da animação) em
`$XDG_RUNTIME_DIR/luzes-teclado.json`. O aplicativo companheiro [tuya-lamp-linux](https://github.com/AndreLuigiB/tuya-lamp-linux)
lê esse arquivo e faz uma **lâmpada Wi-Fi Tuya / Smart Life acompanhar a luz do teclado**, inclusive as animações de música e o
espelho da tela.

## Linha de comando e biblioteca

```bash
LUZES_LANG=pt ./aula-controlador      # força um idioma (pt, en)
python3 aula_calibrar.py              # refaz o mapa índice da luz -> tecla
python3 aula_semfio_teste.py          # teste do dongle 2,4 GHz
```

Os módulos Python servem de biblioteca:

```python
import aula_f108 as aula
with aula.abrir() as t:                       # com fio se houver; senão o dongle 2,4 GHz (só efeitos)
    t.efeito("breath", 254, 0, 120, brilho=5, velocidade=3)
    t.perfil({39: (254, 0, 0)})               # cor por tecla gravada no teclado (índice 39 = W; as que faltam ficam apagadas)
    t.modo_personalizado()                    # mostra o perfil por tecla gravado
    t.relogio()                               # acerta o relógio
```

As cores vão de 0 a 254 (o programa oficial nunca manda 255).

## Onde ficam as configurações

| Caminho | Conteúdo |
|---|---|
| `~/.config/aula-controlador.json` | cores atuais, perfis, efeitos/animações salvos, opções |
| `~/.config/aula-animacoes/*.json` | animações feitas na aba Criar |
| `~/.config/aula-f108-pro-linux.json` | idioma da interface |
| `$XDG_RUNTIME_DIR/luzes-teclado.json` | cor atual do teclado, para a sincronia com lâmpada (na memória; some ao sair da sessão) |

## Segurança: o que não fazer

- **Não** use Reset Keyboard / Factory Reset, e não segure **Fn + Esc por 3 s** (zera o teclado).
- **Não** envie comandos de remapear teclas (`04 11`, `04 27`) sem conhecer o formato; uma tabela errada estraga teclas até zerar.
- Dois programas mandando quadros ao teclado ao mesmo tempo atrapalham um ao outro (não há trava entre processos).

## Limitações conhecidas

- Durante uma animação em tempo real, a interface de comandos do teclado (interface 3) é desligada do `usbhid` e usada pelo usbfs com
  limite de 120 ms, porque pelo hidraw um pedido que o teclado perde (cerca de uma vez a cada 4–8 minutos) travava a animação pelos
  5 s fixos do kernel. Ela é devolvida quando a animação para. A digitação e a tela não são afetadas.
- **Dongle 2,4 GHz**: só efeitos. Cor por tecla, animações, tela e relógio precisam do cabo. Bluetooth: não se conhece canal de
  comandos.
- Luzes laterais e barra do logo: só pelos atalhos Fn (ver acima).
- As animações reativas leem as teclas apertadas pela própria interface HID do teclado para saber qual acender. Nada é guardado nem
  enviado; a leitura só existe enquanto uma animação reativa roda.
- Testado em um teclado (F108 Pro, com fio, firmware de fábrica de 2026), GNOME no Ubuntu. Outros modelos AULA podem usar o mesmo
  protocolo, mas não foram testados. Relatos de outros teclados e ambientes são bem-vindos nas issues.

## Traduções

O português é o idioma de origem no código; cada tradução é um JSON em `locale/` que liga o texto em português ao traduzido. Para
uma língua nova, copie `locale/en.json` para `locale/<código>.json` (por exemplo `es.json`), traduza os valores, mantenha os
`{marcadores}` como estão e acrescente a língua em `IDIOMAS` no `i18n.py`.
`LUZES_I18N_FALTAM=/tmp/faltam.txt ./aula-controlador` registra os textos que ainda não têm tradução.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `aula_controlador.py` / `aula-controlador` | o aplicativo |
| `aula_f108.py` | biblioteca do protocolo (efeitos, cor por tecla, quadros em tempo real, tela, relógio, funções) |
| `aula_animacoes.py` | motor das animações em tempo real (ambiente, reativas, música, espelho da tela) |
| `aula_criador.py`, `aula_criar_aba.py` | motor das animações próprias e a aba Criar |
| `aula_tela.py` | captura da tela (Mutter ScreenCast / portal + PipeWire + GStreamer) e fontes de vídeo/GIF |
| `aula_teclas.py`, `aula_mapa.json`, `aula_calibrar.py` | índice da luz → nome da tecla, e a ferramenta de calibração que gerou o mapa |
| `aula_semfio_teste.py` | teste do dongle 2,4 GHz |
| `luzes_estado.py` | publica a cor atual para a sincronia com lâmpada |
| `i18n.py`, `locale/` | traduções |
| `udev/` | regra udev para acesso sem root |
| `docs/PROTOCOL.md` | o protocolo do teclado (em inglês) |
| `docs/NOTAS-DESENVOLVIMENTO.md` | notas de desenvolvimento e medições |

## Créditos e licença

- [parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT): engenharia reversa do protocolo do F108 Pro, base deste projeto.

Sem ligação com a AULA ou a Epomaker. Use por sua conta e risco.

Licença: [MIT](LICENSE).
