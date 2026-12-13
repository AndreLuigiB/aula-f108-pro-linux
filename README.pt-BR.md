# luzes-rgb — RGB do teclado AULA F108 Pro, do microfone Maono PD100X e de lâmpadas Tuya no Linux

**[Read in English](README.md)**

> **Idioma:** o aplicativo do teclado segue o idioma do sistema (português ou inglês) e tem uma lista 🌐 na barra de abas
> para trocar. Os aplicativos do microfone e da lâmpada ainda são só em português.

<p align="center"><img src="docs/img/icones.png" alt="Ícones: teclado, microfone e lâmpada"></p>

Aplicativos para Linux (GTK 4, Python) que controlam a iluminação RGB **sem o programa do fabricante, sem Windows e sem root**:

| Aparelho | O que dá para fazer |
|---|---|
| Teclado **AULA F108 Pro** (com fio, USB `0c45:800a`; dongle 2,4 GHz `05ac:024f` só para efeitos) | Os 19 efeitos de fábrica, cor por tecla gravada no teclado, animações em tempo real calculadas no PC (reativas, de música, espelho da tela e as suas próprias), imagem/GIF/vídeo na tela de 240×135, relógio, trava da tecla Windows, tempo para apagar |
| Microfone **Maono PD100X** (USB `352f:0108`) | Liga/desliga, brilho e as predefinições de cor/efeito |
| **Lâmpada Wi-Fi Tuya** (testada: Tramontina T-Smart; serve para qualquer lâmpada Tuya/Smart Life) | Cor, branco com temperatura, brilho, horários, animações e **sincronia com a luz do teclado** |

O protocolo do teclado foi obtido de capturas USB do programa oficial para Windows, a partir do trabalho de
[parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT). Os registradores de luz do microfone são os mesmos documentados em
[letopg/pd200x-linux](https://github.com/letopg/pd200x-linux). Detalhes: [docs/PROTOCOL.md](docs/PROTOCOL.md) (em inglês).

---

## Sumário
- [Telas](#telas)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Aplicativo do teclado](#aplicativo-do-teclado-aula-f108-pro-controlador)
- [Aplicativo do microfone](#aplicativo-do-microfone-maono-pd100x)
- [Aplicativo da lâmpada](#aplicativo-da-lâmpada-lâmpada-controlador)
- [Linha de comando](#linha-de-comando)
- [Onde ficam as configurações](#onde-ficam-as-configurações)
- [Segurança: o que não fazer](#segurança-o-que-não-fazer)
- [Limitações conhecidas](#limitações-conhecidas)
- [Arquivos](#arquivos)
- [Créditos e licença](#créditos-e-licença)

## Telas

| Efeitos | Cor por tecla | Animações em tempo real |
|---|---|---|
| ![](docs/img/teclado-efeitos.png) | ![](docs/img/teclado-teclas.png) | ![](docs/img/teclado-animacoes.png) |
| **Criar animação** | **Tela do teclado** | **Atalhos** |
| ![](docs/img/teclado-criar.png) | ![](docs/img/teclado-tela.png) | ![](docs/img/teclado-atalhos.png) |

| Lâmpada: luz | Lâmpada: horários | Lâmpada: animações | Lâmpada: sincronia | Microfone |
|---|---|---|---|---|
| ![](docs/img/lampada-luz.png) | ![](docs/img/lampada-horarios.png) | ![](docs/img/lampada-animacoes.png) | ![](docs/img/lampada-teclado.png) | ![](docs/img/microfone.png) |

## Requisitos

- Linux com **GTK 4** e **PyGObject** (Python 3.10 ou mais novo). Desenvolvido e testado no Ubuntu com GNOME (Wayland).
- **GStreamer** + **PipeWire** para o espelho da tela e as animações de música (`pw-record`).
- **Pillow** para imagens e GIFs na tela do teclado.
- **tinytuya** (o instalador põe num `.venv` do projeto) para a lâmpada.

Ubuntu/Debian:

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil python3-venv pipewire-bin
```

Fedora: `sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils`
Arch: `sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire`

O espelho da tela usa a interface de gravação do próprio GNOME (`org.gnome.Mutter.ScreenCast`, sem janela de permissão); em
outros ambientes usa o portal ScreenCast do `xdg-desktop-portal`, que pede permissão uma vez.

## Instalação

```bash
git clone https://github.com/AndreLuigiB/luzes-rgb.git
cd luzes-rgb
./install.sh
```

O instalador:
1. confere os pacotes do sistema acima;
2. cria o `.venv/` com `Pillow` e `tinytuya`;
3. coloca **AULA F108 Pro controlador**, **Maono PD100X** e **Lâmpada controlador** no menu de aplicativos (em `~/.local/share`, sem root);
4. oferece instalar as **regras udev** da pasta `udev/` (pede `sudo`). Elas dão ao usuário logado acesso às interfaces HID dos
   aparelhos, para os aplicativos nunca precisarem de root. Se o teclado já estava conectado, desconecte e conecte o cabo uma vez depois.

Regras udev à mão:

```bash
sudo cp udev/*.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add
```

Os arquivos precisam manter o prefixo `60-`: regras com número 70 ou maior rodam depois do `uaccess` e não fazem efeito.

Desinstalar: `./uninstall.sh` (as suas configurações em `~/.config` ficam).

## Aplicativo do teclado (AULA F108 Pro controlador)

Toda mudança vai para o teclado na hora; não existe botão "aplicar".

### Efeitos
Os 19 efeitos de fábrica (Static, SingleOn, SingleOff, Glittering, Falling, Colourful, Breath, Spectrum, Outward, Scrolling, Rolling,
Rotating, Explode, Launch, Ripples, Flowing, Pulsating, Tilt, Shuttle) e o Apagado, com cor, "Colorful" (arco-íris), brilho 1–5,
velocidade 1–5 e direção. As combinações podem ser salvas com nome. É a única aba que também funciona pelo dongle 2,4 GHz.

### Teclas
Clique numa tecla ou arraste um retângulo para selecionar; Shift/Ctrl soma ou tira teclas. Com "Pintar ao selecionar" marcado, as
teclas selecionadas já recebem a cor. Os dois quadrados, **Cor das teclas** e **Cor de fundo** (para as teclas sem cor própria), usam
o mesmo círculo cromático: clique no quadrado para escolher qual cor o círculo ajusta. Padrões prontos: arco-íris e degradês horizontal
e vertical. Perfis podem ser salvos com nome. O resultado fica gravado na memória do teclado e sobrevive a desligar o cabo.

### Animações
Animações calculadas no PC e enviadas ao teclado a uns 15–20 quadros por segundo:
- **Ambiente**: onda de arco-íris, respiração, onda de duas cores, chuva, fogo, estrelas cintilando;
- **Reativas** (reagem às teclas apertadas): brilho, ondas, arco-íris;
- **Música** (reagem ao que está tocando no PC): barras de espectro, pulso de graves, arco-íris pelo volume, colunas coloridas, flash na batida, ondas na batida;
- **Espelhar a tela** (ambilight): cada tecla mostra a cor média da área da tela na mesma posição;
- as suas animações da aba **Criar**, marcadas com ★.

Cor principal, segunda cor, velocidade e brilho mudam ao vivo. Com "Iniciar sozinha quando eu mudar algo" marcado, qualquer mudança
inicia a animação. Ao parar, o teclado volta ao perfil guardado nele.

### Criar
Editor das suas animações, salvas em `~/.config/aula-animacoes/`. "Testar no teclado" mostra as mudanças na hora.
- **Reativa**: um fundo (cor única, degradê, arco-íris…) e uma forma que sai de cada tecla apertada: tecla, onda circular, explosão,
  linha, coluna, cruz, X, varredura ou cometa. Velocidade, tamanho, duração e **rastro** (0 = só a frente acesa; mais = as teclas por
  onde a forma passou continuam acesas e vão apagando).
- **Texto**: o teclado "digita" sozinho um texto, acendendo a tecla de cada caractere, com regras de cor (fixa, arco-íris, por palavra,
  vogais, por letra, pela posição, aleatória), ritmo regular ou irregular e letras que apagam ou ficam acesas.
- **Música**: o som desenha uma forma (barras de baixo/de cima/do meio, linhas, colunas, medidor de volume, círculo, pulso, cintilar)
  com uma regra de cor (fixa, pela altura, pela frequência, pela intensidade, de lado a lado, girando, trocando na batida) e um efeito
  opcional na batida (clarão, onda, X, varredura).
- **Quadros**: pinte as teclas quadro a quadro, com a duração de cada um e transição seca ou suave.
- **Vídeo**: vídeo, GIF ou imagem espelhado nas teclas.

### Tela
Envia imagem, GIF ou vídeo para a tela de 240×135 do teclado (até 255 quadros; uns 2 s por quadro para enviar), com opções de
preencher ou esticar, e acerta o relógio do teclado pelo do PC. O envio pausa a animação em andamento e a retoma depois.

### Atalhos
- Botões que fazem o mesmo que os atalhos Fn da luz das teclas (liga/desliga, efeito seguinte/anterior, cor seguinte, brilho ±, velocidade ±).
- **Trava da tecla Windows** (Fn + Win).
- **Apagar o teclado depois de** 1, 5 ou 30 minutos sem uso, ou nunca.
- Lista de todos os atalhos Fn do teclado.

As luzes laterais, a barra do logo, os ajustes da tela, a conexão e o modo de sistema são tratados dentro do teclado: a tecla Fn nunca
chega ao PC e não há comando USB conhecido para eles (o próprio programa oficial desliga o controle das laterais neste modelo).

## Aplicativo do microfone (Maono PD100X)

Liga/desliga a luz, ajusta o brilho e escolhe uma das predefinições (cores fixas, pulsando, RGB…). Os valores vão direto para os
registradores de luz do microfone pelo HID.

## Aplicativo da lâmpada (Lâmpada controlador)

Controla uma lâmpada Wi-Fi Tuya **pela rede local** (depois de configurada, sem passar pela nuvem).
Configuração inicial para obter a chave local: **[docs/TUYA-LAMP.md](docs/TUYA-LAMP.md)**.

- **Luz**: liga/desliga, círculo cromático, branco com brilho e temperatura (quente↔fria), "desligar sozinha daqui a N minutos"
  (contagem da própria lâmpada), luzes salvas. Ao abrir, o aplicativo lê o estado real da lâmpada.
- **Horários**: horários diários com uma ação (cor, branco, desligar). Valem enquanto o aplicativo estiver aberto (pode ficar
  minimizado). Na hora marcada, animação ou sincronia em andamento é parada e vale o horário.
- **Animações**: prontas (respirar, arco-íris, duas cores suave/seca, vela em duas cores, pulso, cores sorteadas) e as suas
  **sequências de passos** (cor + duração + "suave até o próximo"), salvas em `~/.config/luzes/animacoes-lampada/`.
- **Teclado** (sincronia): a lâmpada segue a luz do teclado, isto é, a cor do efeito, o perfil por tecla ou o quadro atual de uma
  animação em tempo real (inclusive música e espelho da tela). Segue a cor dominante ou a média, com "cor viva" e "apagar junto com o
  teclado". O aplicativo do teclado precisa estar aberto: ele publica a cor atual em `$XDG_RUNTIME_DIR/luzes-teclado.json`.

Medido na lâmpada testada: ela aceita umas 4–5 mudanças por segundo, então o aplicativo manda no máximo uma a cada 0,24 s (vale a
mais recente); na sincronia ela chega uns 0,4 s depois do teclado.

## Linha de comando

```bash
./luzes ligar | desligar | brilho 1-100 | cor <nome|#RRGGBB>   # microfone + lâmpada juntos
./luzes mic N                                                   # predefinição N do microfone
.venv/bin/python lampada.py "Arco-íris" 10                      # animação na lâmpada por 10 s
python3 aula_calibrar.py                                        # refaz o mapa índice de luz -> tecla
```

Os módulos também servem como biblioteca, por exemplo:

```python
import aula_f108 as aula
with aula.abrir() as t:                       # com fio se houver; senão o dongle 2,4 GHz (só efeitos)
    t.efeito("breath", 254, 0, 120, brilho=5, velocidade=3)
    t.perfil({39: (254, 0, 0)})               # cor por tecla gravada no teclado (39 = W; as outras apagadas)
    t.modo_personalizado()                    # mostra o perfil gravado
    t.relogio()                               # acerta o relógio
```

As cores vão de 0 a 254 (o programa oficial nunca manda 255).

## Onde ficam as configurações

| Caminho | Conteúdo |
|---|---|
| `~/.config/aula-controlador.json` | aplicativo do teclado: cores atuais, perfis, efeitos e animações salvos, opções |
| `~/.config/aula-animacoes/*.json` | animações criadas na aba Criar |
| `~/.config/luzes/config.json` | id, IP e **chave local** da lâmpada (permissão 600) |
| `~/.config/luzes/tuya_nuvem.json` | Access ID/Secret da nuvem Tuya, usados só pelo `configurar_lampada.py` (permissão 600) |
| `~/.config/luzes/lampada_app.json` | aplicativo da lâmpada: luz, horários, animação, sincronia |
| `$XDG_RUNTIME_DIR/luzes-teclado.json` | cor atual do teclado, para a sincronia da lâmpada (na memória; some ao sair da sessão) |

## Segurança: o que não fazer

- **Não** use Reset Keyboard / Factory Reset, nem segure **Fn + Esc por 3 s** (reseta o teclado).
- **Não** mande os comandos de remapeamento (`04 11`, `04 27`) sem conhecer o formato: uma tabela errada estraga teclas até resetar.
- Microfone: nunca grave os registradores `0x1008` (DFU) e `0x100A` (reset de fábrica), nunca mande o tipo 5 e não use predefinições 13 ou maiores.
- Dois programas mandando quadros ao teclado ao mesmo tempo se atrapalham (não há trava entre processos).

## Limitações conhecidas

- Enquanto uma animação em tempo real roda, a interface de comandos do teclado (interface 3) sai do `usbhid` e é usada pelo usbfs com
  tempo limite de 120 ms: pelo hidraw, um pedido que o teclado perde (cerca de uma vez a cada 4–8 minutos) congelava a animação pelo
  limite fixo de 5 s do kernel. Ela é devolvida quando a animação para. Digitação e tela não são afetadas.
- **Dongle 2,4 GHz**: só efeitos. Cor por tecla, animações, tela e relógio precisam do cabo. Bluetooth: sem canal de comando conhecido.
- Luzes laterais e barra do logo: só pelos atalhos Fn.
- As animações reativas leem as teclas apertadas na interface HID do próprio teclado, só para saber qual tecla acender. Nada é
  guardado nem enviado a lugar nenhum; a leitura só existe enquanto uma animação reativa está rodando.
- Testado em um teclado (F108 Pro com fio, firmware de fábrica de 2026), GNOME no Ubuntu. Outros modelos AULA podem usar o mesmo
  protocolo, mas não foram testados.
- Os horários da lâmpada só valem com o aplicativo dela aberto.

## Arquivos

| Arquivo | Para quê |
|---|---|
| `aula_controlador.py` / `aula-controlador` | aplicativo do teclado |
| `aula_f108.py` | biblioteca do protocolo do teclado (efeitos, cor por tecla, quadros, tela, relógio, funções) |
| `aula_animacoes.py` | motor das animações em tempo real (ambiente, reativas, música, espelho da tela) |
| `aula_criador.py`, `aula_criar_aba.py` | motor das animações próprias e a aba Criar |
| `aula_tela.py` | captura da tela (Mutter ScreenCast / portal + PipeWire + GStreamer) e fontes de vídeo/GIF |
| `aula_teclas.py`, `aula_mapa.json`, `aula_calibrar.py` | nomes das teclas por índice de luz, e a calibração que gerou o mapa |
| `aula_semfio_teste.py` | teste do dongle 2,4 GHz |
| `maono_pd100x.py`, `maono_controlador.py` / `maono-controlador` | biblioteca e aplicativo do microfone |
| `lampada.py`, `lampada_controlador.py` / `lampada-controlador` | motor da lâmpada (Tuya local, limite de ritmo, animações) e aplicativo |
| `configurar_lampada.py` | busca a chave local da lâmpada na nuvem Tuya e a acha na rede |
| `luzes_estado.py` | compartilha a cor do teclado com a lâmpada |
| `luzes.py` / `luzes` | linha de comando do microfone + lâmpada |
| `udev/` | regras udev para acesso sem root |
| `assets/icons/` | ícones e o script que os desenha |
| `docs/PROTOCOL.md` | protocolos do teclado, microfone e lâmpada |
| `docs/TUYA-LAMP.md` | configuração da lâmpada passo a passo |
| `docs/NOTAS-DESENVOLVIMENTO.md` | diário técnico com medições |

## Créditos e licença

- [parsiya/f108-pro](https://github.com/parsiya/f108-pro) (MIT): engenharia reversa do protocolo do F108 Pro, base deste projeto.
- [letopg/pd200x-linux](https://github.com/letopg/pd200x-linux): registradores de luz do Maono PD200X, os mesmos do PD100X.
- [tinytuya](https://github.com/jasonacox/tinytuya): protocolo local da Tuya.

Sem vínculo com AULA, Epomaker, Maono, Tuya ou Tramontina. Use por sua conta e risco.

Licença: [MIT](LICENSE).
