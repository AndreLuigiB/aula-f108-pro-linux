# Notas de desenvolvimento (diário técnico)

Medições, decisões e problemas encontrados, na ordem em que aconteceram. Para usar os aplicativos, veja o [README](../README.pt-BR.md).

Aparelhos: microfone **Maono PD100X**, teclado **AULA F108 Pro**, lâmpada **Tramontina T-Smart (Tuya)**.

## AULA F108 Pro (USB 0c45:800a)
| Arquivo | Para quê |
|---|---|
| `aula-controlador` / `aula_controlador.py` | App GTK4 (abas Efeitos, Teclas, Animações, Tela, Atalhos) |
| `aula_f108.py` | Biblioteca do protocolo (efeitos, perfil, quadro rápido, tela, relógio) |
| `aula_animacoes.py` | Motor de animações em tempo real (~30 quadros/s), reativas e musicais |
| `aula_tela.py` | Captura da tela (portal ScreenCast + PipeWire + GStreamer) para a animação "Espelhar a tela" |
| `aula_semfio_teste.py` + `udev/60-aula-f108.rules` | Teste do modo 2,4 GHz (precisa instalar a regra com sudo) |
| `aula_teclas.py` + `aula_mapa.json` | Nomes das teclas (índice de luz → tecla), obtidos por calibração |
| `aula_calibrar.py` | Calibração: acende uma tecla por vez; `python3 aula_calibrar.py 20 5 74` refaz só alguns índices |

Config do app: `~/.config/aula-controlador.json` (perfil atual, animação, perfis nomeados).

### Protocolo (hidraw da interface 3, relatório *feature* de 64 B; dados da tela na interface 2)
- Comando = `04 18`, `04 CC 00 00 00 00 00 00 NN`, pacotes de dados de 64 B, `04 02` (aplicar). O teclado leva ~50 ms por passo e responde `00 01` no byte 3 quando aceita; `EPIPE` = ocupado (repetir).
- Efeito: CC=0x13, NN=1; dados `[efeito R G B 0 0 0 0 colorful brilho(1-5) veloc(1-5) direção 0 0 aa 55]`. Efeito `0x80` = modo personalizado (mostra o perfil guardado).
- **Perfil guardado no teclado**: CC=0x23, NN=9, 144 entradas `[índice R G B]` (posição = índice) + `aa 55`; depois `modo_personalizado()`. Sobrevive a desligar o cabo.
- **Tempo real**: CC=0x20, NN=8, 128 entradas; fechar com `04 02` (sem `04 18`). Chega a ~50 quadros/s. O teclado volta ao perfil guardado quando para de receber.
- Índice da tecla = `1 + 18*linha + coluna` na matriz interna (nem sempre visual: Backspace=103, Num Enter=106); use `aula_teclas.nomes()`.
- Tela 240×135 RGB565 LE; blocos de 4096 B na interface 2 com confirmação `01 5a 02` por bloco (sem esperar a confirmação, trava em ~80%). Atraso por quadro: ~2 ms por unidade (medido).
- Relógio: CC=0x28: `00 01 5a ano mês dia h m s 00 dia_da_semana(dom=0)`.
- **Não use** Reset Keyboard/Factory Reset, `04 11`/`04 27` (remapeamento) nem mude a "resposta" sem saber o que faz.

### Luzes laterais e barra do logo
Só por atalhos do teclado (Fn + …, ver aba Atalhos). O teclado aceita o comando mas nada muda (confirmado pelo projeto parsiya/f108-pro e testado aqui).

## Maono PD100X (352f:0108)
`maono_pd100x.py`, `maono-controlador` (app GTK) e `luzes mic N`. Presets válidos de 0 a 12; 13 ou mais travam. Nunca gravar os registradores 0x1008 (DFU) e 0x100A (reset).

## Lâmpada Tuya
`configurar_lampada.py <ACCESS_ID> <ACCESS_SECRET> <região>`: falta criar o projeto na Tuya Cloud para obter a chave local.

## Sem fio (dongle 2,4 GHz / Bluetooth)
- **Bluetooth**: o programa oficial não configura o teclado por Bluetooth; não há canal de comandos conhecido.
- **2,4 GHz** (dongle 05ac:024f), **testado e funcionando só para efeitos**: relatório de 32 B na interface 0xFF60 (`hidraw` do dongle): `05 10 00 modo R G B 0 0 0 0 colorful brilho velocidade direção 0 0 aa 55` (índices a partir do 0 do payload; os mesmos IDs de efeito do cabo). Confirmado: luz fixa verde e arco-íris. Luz por tecla, animações em tempo real, tela e relógio **exigem o cabo**.
- O módulo escolhe sozinho: `aula_f108.abrir()` usa o cabo se existir, senão o dongle (`TecladoSemFio`, só `efeito()`). O app faz o mesmo na aba Efeitos.
- Acesso ao dongle: `sudo cp udev/60-aula-f108.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add` (o nome precisa começar com `60-`: regras `99-` chegam tarde demais para o `uaccess`).
- Para voltar ao perfil de cores guardado depois de usar um efeito sem fio, é preciso conectar o cabo e usar `modo_personalizado()` (ou aplicar uma cor na aba Teclas).

## F3 apagava nas animações em tempo real (erro de ritmo no envio, corrigido)

Sintoma: a cada ~10 s o F3 apagava por ~2,1 s e o teclado recusava quadros (`04 20 00 ff`) nesse intervalo.
Causa: os 8 blocos do quadro e o `04 02` eram mandados colados. Às vezes o teclado perde um bloco; aí lê o
`04 02 00 00` de fechamento como o 8º bloco, isto é, a entrada "tecla 4 (F3) = cor 2,0,0", e fica ~2 s esperando
o fechamento que nunca chega (o mesmo tempo de espera aparece se o `04 02` for omitido).
Correção em `Teclado.quadro()` (ritmo medido na captura do programa oficial):
- ~3 ms entre os blocos de dados e ~8-9 ms antes do `04 02`;
- reenviar o `04 02` se o `04 02 00 01` não vier em ~30 ms (não esperar no `04 02 00 ff`: ele aparece também
  quando o `04 02` foi lido como dado, e esperar nele traz os apagões de volta);
- a resposta a um GET repete o código do comando: só aceitar o cabeçalho com `04 20 00 01`;
- consultar o status a cada ~10 ms (a cada 2 ms o teclado fica ocupado com mais frequência).
Medido com a câmera (só o F3 aceso, 90 s): nenhum apagão, ~16 quadros/s, nenhum quadro recusado.

## Captura da tela (espelhamento)

`aula_tela.py` usa primeiro `org.gnome.Mutter.ScreenCast` (sem janela de aprovação) e só cai no portal se ela não
existir. Com a sessão bloqueada o GNOME responde "Session creation inhibited": a captura não é possível.

## Animações próprias (aba "Criar")

`aula_criador.py` (motor + armazenamento em `~/.config/aula-animacoes/*.json`) e `aula_criar_aba.py` (interface).
Cinco tipos: **música** (o som do computador desenha uma forma: barras de baixo/de cima/do meio, linhas, colunas, medidor de volume,
círculo, pulso ou teclas cintilando; cor fixa, degradê pela altura, arco-íris pelas frequências, pela intensidade, de lado a lado,
girando com o tempo ou trocando a cada batida; reação opcional a cada batida: clarão, onda, X ou varredura), **texto** (o teclado "digita" sozinho um texto: acende a tecla de cada caractere, com ritmo regular ou irregular,
regra de cor fixa/arco-íris/por palavra/vogais/por letra/posição/aleatória, e letras que apagam ou ficam acesas até o fim da palavra
ou do texto; `aula_criador.teclas_do_texto` faz o mapa caractere → tecla), **reativa** (fundo + reação a cada tecla apertada: tecla, onda, explosão, linha, coluna, cruz, X, varredura,
cometa — com rastro ajustável: 0 = só a frente acesa, 1 = as teclas por onde a forma passou
ficam acesas e vão apagando; cor fixa, arco-íris, aleatória ou pela posição), **quadros** (pintados tecla por tecla,
com duração por quadro e transição seca ou suave) e **vídeo/GIF/imagem** espelhado no teclado (`aula_tela.CapturaVideo`).
As salvas aparecem na aba Animações com o prefixo `★ `. `aula_animacoes.rodar` aceita `parametros()["definicao"]`
(+ `"versao"`) para testar uma definição sem salvar, e `"toques_simulados"` para testes automáticos.

## Travada de ~5 s nos quadros em tempo real (resolvida em 12/12/2026)

Medido em 11/12/2026: cerca de uma vez a cada 4–8 minutos de animação, o `SET_REPORT` do primeiro bloco de cores de um quadro
não é respondido pelo teclado e o `ioctl` do hidraw só volta depois do tempo limite fixo do kernel (5 s, `TimeoutError 110`);
a repetição seguinte funciona na hora e a animação continua. Enquanto isso o teclado fica com o último quadro parado.
Vistos: 1 em 480 s (música, 101 mil chamadas USB), 1 em 50 s, 1 em 60 s (este com o aplicativo aberto ao mesmo tempo);
0 em 2 × 150 s. Na captura do programa oficial (`kb3_y.pcap`, 143 mil transferências) não há nenhuma transferência com erro
ou acima de 1,3 ms, mas ela só tem uns 4 minutos de quadros ao vivo. Diferenças do oficial ainda não copiadas: ele faz UMA leitura
de estado depois do `04 20` e, se vier `04 20 00 ff`, reenvia o cabeçalho; uma leitura depois do `04 02`.
Caminho provável da correção: mandar os quadros por usbfs (`/dev/bus/usb`, o usuário já tem acesso) com tempo limite curto e repetição,
já que pelo hidraw o limite de 5 s não pode ser mudado. Falta testar com o teclado livre.

**Correção (12/12/2026):** durante as animações os relatórios da interface 3 vão pelo usbfs (`aula_f108.UsbDireto`):
`USBDEVFS_DISCONNECT_CLAIM` tira o usbhid só da interface 3 (digitação = interface 0 e tela = interface 2 continuam no usbhid),
os `SET_REPORT`/`GET_REPORT` vão por `USBDEVFS_CONTROL` com tempo limite de 120 ms e repetição, e no fim
`RELEASEINTERFACE` + `USBDEVFS_CONNECT` devolvem a interface ao usbhid (o `/dev/hidrawN` volta). Se um programa morrer no meio,
`aula_f108.abrir()` devolve a interface na próxima vez. Medido com o teclado livre: espelho da tela 180 s = 3.378 quadros
(18,8/s), 0 falhas, máx. 0,14 s; barras de música 480 s = 9.279 quadros (19,3/s), 0 falhas, **1 pedido perdido recuperado em
0,127 s** (antes seriam 5 s), máx. 0,18 s.

Não há trava entre processos: dois programas mandando quadros ao mesmo tempo (aplicativo + script) se atrapalham.

## Aplicativo: envio automático, itens salvos e prioridade da tela (11/12/2026)

- **Teclas**: selecionar já pinta com a cor escolhida e grava no teclado (opção "Pintar ao selecionar", `cfg["pintar_ao_selecionar"]`).
  Cor de fundo (`cfg["fundo"]`, escala 0–254) para as teclas sem cor própria; vai junto nos perfis salvos (chave `"fundo"`; perfis antigos = apagado).
- **Efeitos** e **Animações**: linha "nome + Salvar + lista + Carregar + Excluir" (`App.linha_salvos`, em `cfg["efeitos_salvos"]` e `cfg["anim_salvas"]`).
- **Animações**: qualquer mudança inicia a animação sozinha (opção "Iniciar sozinha quando eu mudar algo", `cfg["anim_auto"]`).
- **Atalhos**: botões que fazem pelo aplicativo o mesmo que os atalhos da luz das teclas (liga/desliga, efeito, cor, brilho, velocidade), mexendo nos
  controles da aba Efeitos. Luzes laterais, logo, tela, conexão, modo de sistema e trava do Windows não têm comando USB conhecido.
- **Tela**: `App.rodar(..., prioridade=True)` pausa a animação em andamento, faz o envio e religa o botão da animação.
- Reações: `x_viajante` removido; campo `rastro` (0–1) nas formas onda, linha, coluna, cruz, X e varredura; no cometa é o comprimento da cauda.

## Cores: quadrados + um círculo cromático por aba (11/12/2026)

Não há mais a janela de "cor personalizada" do GTK. Em toda aba com mais de uma cor, cada cor é um
**quadrado** (`Quadrado` em `aula_controlador.py`) e a aba tem **um único círculo cromático**
(`GrupoCores`): clicar num quadrado diz qual cor o círculo passa a ajustar (moldura azul + texto
"Ajustando: …"). Trocar de quadrado nunca altera nem envia nada; só mexer no círculo altera.

- **Teclas**: quadrados "Cor das teclas" e "Cor de fundo".
- **Animações**: "Cor principal" e "Cor de fundo / segunda cor" (antes eram dois círculos).
- **Criar**: todos os quadrados da página (fundo, reação, letras, som, batida, pincel) usam um círculo
  compacto na coluna da direita; ao trocar de tipo ele passa para a primeira cor da página e some na
  página de vídeo. O pincel dos quadros usa o mesmo círculo e não altera a animação.

`Quadrado` guarda 0–254 (`valor()`/`definir()`) e também atende `get_rgba()`/`set_rgba()`; uma cor
carregada de arquivo (0–255) volta exatamente igual enquanto não for mexida no círculo.

## Atalhos: trava da tecla Windows (11/12/2026)

Botão "Trava da tecla Windows" na aba Atalhos: `Teclado.config(resposta=1, sleep=2, bloq_win=…)` (comando de funções `04 17`,
que grava junto o repouso de 5 min e a resposta padrão; o estado fica em `cfg["trava_win"]` porque o teclado não o informa).
`config()` estava sem o rodapé `aa 55` nos bytes 62–63 (tinha ido parar dentro de um comentário): corrigido, sem ele o teclado ignora o pacote.
Os demais atalhos (laterais, logo, tela, conexão, modo de sistema, efeito GIF) continuam sem comando USB conhecido.

## Lâmpada: aplicativo próprio (11/12/2026)

`lampada-controlador` (`lampada_controlador.py`, atalho "Lâmpada controlador"); motor sem interface em `lampada.py`.
- A lâmpada é controlada pela rede local (tinytuya, protocolo 3.5). Conta Smart Life (o T-Smart não autoriza o QR da Tuya),
  projeto no centro **Eastern America**; `configurar_lampada.py` busca a chave. Reparear a lâmpada troca a chave.
- Medido: ~4-5 mudanças/s; acima disso ela enfileira. `Lampada.definir()` é "o último vale", um envio a cada 0,24 s.
- Abas: **Luz** (cor, branco, temperatura, desligar em N min, luzes salvas), **Horários** (valem com o programa aberto; na hora
  marcada param animação/sincronia), **Animações** (prontas + sequências de passos em `~/.config/luzes/animacoes-lampada/`),
  **Teclado** (sincronia).
- Sincronia: o controlador do teclado publica a cor atual em `$XDG_RUNTIME_DIR/luzes-teclado.json` (`luzes_estado.py`: efeito,
  perfil por tecla e cada quadro das animações, média e "pico"); o aplicativo da lâmpada lê a cada 0,2 s. Atraso medido ~0,4 s.
- Clicar no ícone com o aplicativo já aberto só traz a janela para a frente (antes montava uma segunda janela, e a
  primeira ficava desligada: os horários adicionados nela não apareciam na lista). Vale para os três aplicativos.

## Atalhos: tempo para o teclado apagar (12/12/2026)

Aba Atalhos, "Apagar o teclado depois de": Nunca / 1 minuto / 5 minutos / 30 minutos (`cfg["repouso"]`, byte 6 do comando de funções).
Vai junto com a trava da tecla Windows (`App._funcoes`), porque o teclado só aceita os dois no mesmo pacote.
30 minutos (valor 3): a travada vista no teste antigo foi da máquina virtual, não do teclado.

## Espelho da tela: preto/cinza escuro aparecia como branco (12/12/2026)

A imagem da tela vem com correção de gama (sRGB) e o LED é linear. Com `v ** 0.85` um fundo cinza-escuro (30/255) acendia a tecla
em ~41/254, que no LED parece branco forte. Agora `v ** 2.2` (luz linear): 30 → 2, 60 → 10, 128 → 55; preto apagado; branco e cores
vivas iguais.
