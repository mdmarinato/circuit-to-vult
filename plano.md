# Circuit2DSP · Plano de conversão e validação

A experiência final é **enviar o arquivo → Converter → ouvir e baixar o código Vult**. A conversão automática deve preservar o circuito e o comportamento de áudio medidos sob as mesmas condições. Depois de converter, o usuário pode baixar a netlist e consultar as evidências. A revisão manual fica em uma opção separada. Se faltarem conexões, valores ou informações de comportamento indispensáveis, a interface mostra exatamente o que faltou e preserva o que conseguiu reconhecer.

## Entradas

| Entrada | Caminho de conversão | Evidência necessária |
| --- | --- | --- |
| Netlist, `.cir`, `.net`, `.sp`, `.spice`, `.netlist` e `.txt` | Interpretar texto, unidades, modelos e subcircuitos | Topologia, parâmetros, alimentação e pontos de entrada e saída |
| Markdown `.md` e `.markdown` | Localizar o bloco de netlist ou arquivo associado | Bloco inequívoco e dependências disponíveis |
| PDF vetorial ou com texto | Preservar linhas, símbolos e texto nativos | Junções, pinos, páginas, hierarquia e referências cruzadas |
| PDF escaneado, PNG, JPG/JPEG e GIF estático | Corrigir orientação, reconhecer símbolos, fios e rótulos, montar a netlist | Conexões e valores coerentes com o esquema |
| Foto de esquema ou de placa | Corrigir perspectiva e reflexos. Na placa, cruzar as duas faces com pinagem e lista de peças | Continuidade das trilhas, vias, orientação e pinagem. Camadas internas e firmware exigem evidência complementar |

A cobertura de formatos evolui independentemente da cobertura de componentes. [Estado atual do conversor](PROJECT.md) · [Intake de imagens e texto](https://github.com/mdmarinato/circuit-to-vult/pull/31)

## Da entrada ao código

1. Identificar o conteúdo real, separar as páginas úteis e guardar a origem de cada trecho reconhecido. Priorizar texto e geometria nativos quando disponíveis.
2. Montar um grafo com componentes, pinos, nós, valores, unidades e origem de cada evidência. Distinguir cruzamentos de junções, conferir alimentação e marcar valores ambíguos. Manter o OCR atual e usar etapas adicionais apenas quando trouxerem ganho medido.
3. Validar o grafo contra pinagens e regras elétricas. Bloquear exportação automática onde um pino aberto, conexão contraditória ou modelo ausente mudar o comportamento. Reportar ambiguidades com a região do arquivo correspondente.
4. Simular o circuito e compilar o Vult. Nos analógicos, cobrir resposta, saturação, dinâmica, ruído e modulação quando fizerem parte do comportamento. Nos digitais, validar níveis lógicos, vetores de entrada e saída, estado, reset, clock, temporização e firmware quando aplicável. Nos híbridos, testar cada bloco e a interação entre eles.
5. Renderizar o áudio com a mesma entrada, amplitude, frequência, controles, alimentação, estado inicial, carga e taxa de amostragem que a referência. Comparar cada saída separadamente. Para escuta, controlar volume e explicitar qualquer remoção de DC ou ajuste de ganho.

## Quando chamar de 1:1

| Camada | Critério de aceitação por circuito |
| --- | --- |
| Circuito | Componentes, valores, polaridades e grafo pino a pino iguais à referência verificada, incluindo alimentações, controles e saídas. Aceitar nomes de nós equivalentes. |
| Código | Vult compilado e executado sob estímulos reproduzíveis. Testar casos nominais, extremos de controles e condicionamento de entradas e saídas. |
| Comportamento | Comparar com simulação independente e, quando disponível, captura da unidade física. Medir amplitude, offset, frequência, transientes e espectro conforme o módulo. Nos digitais, exigir correspondência dos estados e transições dentro da janela de temporização definida. |
| Áudio | Comparar tomadas com estímulo e controles conhecidos. Reportar erro por saída, alinhamento e tolerância definida antes do teste. Para partes aleatórias ou ruidosas, comparar distribuição e espectro. Demos sem sinal de entrada e posições dos controles permitem uma comparação de timbre. |
| Automação | Repetir com arquivos representativos desde o upload até o áudio e o código, sem intervenção. Publicar acertos, erros e abstenções separadamente, com o denominador. |

Publicar o exemplo no Studio com fonte, netlist, código, estímulo e resultado do teste. Identificar separadamente os modelos de referência feitos à mão e os circuitos já suportados pelo conversor.

## Banco de referências e melhoria do reconhecimento

- Começar pelo Waveform Animator e seguir a ordem do índice da Barton. Registrar posição, revisão, tipo analógico/digital/híbrido, formatos, dependências, permissão de reutilização e estágio de conversão de cada módulo. [Índice Barton](https://www.bartonmusicalcircuits.com/synthstuff.html) · [Catálogo de fontes](database/README.md)
- Para cada módulo, revisar esquema e pinagem, guardar uma netlist de referência, preparar casos de teste e separar arquivos disponíveis para consulta dos que podem ser redistribuídos ou usados em treinamento. Buscar fotos e exemplos sonoros com condições documentadas.
- Degradar originais verificáveis para 96 e 72 DPI com inclinação, ruído e compressão. Acrescentar fotos reais e circuitos com formatos de símbolo diferentes. Separar treino e avaliação por circuito e família de variantes. Registrar confusões de símbolos, tokens, pinos e fios para orientar a próxima rodada de rótulos e regras.
- Usar OCR, reconhecimento de símbolos e extração de conectividade em etapas mensuráveis. Treinar com exemplos autorizados e anotados. Manter uploads dos usuários fora do conjunto de treino por padrão.
- Preservar os resultados do benchmark dos três scans com RapidOCR, incluindo **24/24 em 96 DPI, 12 rascunhos verificados e 11 bloqueios por pino aberto**. Medir o ganho de 72 DPI na mesma referência e avaliar separadamente a conversão de módulos completos. [Benchmark](PROJECT.md#degraded-scan-benchmark)

## Primeiro módulo · BMC011 Waveform Animator

O piloto parte do esquema da página 3, com três LFOs, comparadores e soma de áudio. A [transcrição SPICE](fixtures/barton/bmc011.cir) e o [modelo Vult](web/references/bmc011_wave_animator.vult) foram construídos a partir do esquema para servir de referência ao futuro reconhecimento automático. Ambos usam alimentação nominal de ±12 V e excursão aproximada de ±11 V. O Vult usa queda de 0,65 V no diodo. [Projeto BMC011](https://www.bartonmusicalcircuits.com/saw/index.html) · [Manual e esquema](https://www.bartonmusicalcircuits.com/saw/documentation.pdf)

Os exemplos oficiais incluem sinais dente de serra, triangular e senoidal. A documentação descreve mudanças de afinação e velocidade dos LFOs durante as tomadas. Uma comparação quantitativa física precisa de uma captura seca e processada com os mesmos controles. [Serra](https://www.bartonmusicalcircuits.com/mp3s/waveansaw.wav) · [Triangular](https://www.bartonmusicalcircuits.com/mp3s/waveantri.mp3) · [Senoidal](https://www.bartonmusicalcircuits.com/mp3s/waveansin.mp3)

Para repetir o teste e renderizar os dois WAVs locais, instale as [dependências de verificação](PROJECT.md#verify-and-rebuild), incluindo `libngspice0`, e rode:

```sh
python scripts/check_bmc011.py --audio-dir /tmp/bmc011
```

O teste compara o Vult compilado com ngspice. O misturador apresentou **0,0044 V RMS** de erro em 603 pontos, com pico de **0,0066 V**. A diferença de frequência dos três LFOs ficou abaixo de **0,04%** nos controles testados. Os dois WAVs usam seno de 110 Hz, amplitude de ±3 V, 48 kHz e a mesma escala de tensão. Para concluir o piloto, faltam uma referência física pareada e a extração automática da topologia em arquivos ainda desconhecidos.

### Upload da revisão verificada

O PDF anexado coincide byte a byte com o manual da Barton de 8 de abril de 2013. O Studio identifica essa revisão pelo SHA-256 e entrega a [netlist SPICE conferida](fixtures/barton/bmc011-pins.cir), o Vult e um WAV de quatro segundos renderizado pelo código compilado. Esse caminho usa os pinos conferidos do PDF conhecido. Outros PDFs seguem a conversão e a revisão existentes. A leitura automática de uma nova foto, scan ou revisão do BMC011 continua na fase 2.

| Componente | Conferência no PDF |
| --- | --- |
| TL072, página 3 | Pinos 1–3: saída invertida `negin`, nó inversor com 100 kΩ de IN e 47 kΩ de realimentação, GND. Pinos 5–7: GND, soma das três células com realimentação de 220 kΩ, saída antes do resistor de 1 kΩ. |
| TL074, página 3, uma instância por célula | 1–3: comparador, triângulo, IN. 5–7: GND, soma local, saída do misturador. 8–10: triângulo, nó integrador, GND. 12–14: limiar de Schmitt, GND, saída de Schmitt. |
| Célula, páginas 3 e 5 | 120 kΩ e ânodo do 1N4148 recebem a saída do comparador. O cátodo, o triângulo, o sinal invertido, o offset de −12 V e a realimentação chegam ao somador local. Cada saída passa por 330 kΩ antes da soma final. Capacitor de 100 nF no integrador e pot de 1 MΩ com terminais 1 e 2 unidos no divisor de 10 kΩ/220 Ω. |
| Alimentação, páginas 4 e 5 | TL072 pino 8 positivo e 4 negativo. TL074 pinos 4 positivo e 11 negativo. J1 pino 1 positivo, 2–3 GND, 4 negativo. X1 pinos 9–10 positivos, 3–8 GND e 1–2 negativos. R32/R33 de 10 Ω, dois capacitores de 10 µF e oito de 10 nF. |

A netlist exportada inclui um estímulo e uma carga de teste. O WAV usa o modelo comportamental em Vult, com três posições nominais definidas por resistência. A validação com uma captura física pareada segue pendente.

Para repetir o upload automatizado em Chromium, rode:

```sh
BMC011_PDF=/caminho/documentation.pdf python scripts/check_studio.py
```

### Terminais de amplificadores operacionais nos scans

A extração experimental compara contornos triangulares apontados para a direita e procura traços junto aos dois contatos de entrada e à saída. O relatório contém coordenadas normalizadas e evidência geométrica. A posição vertical ainda não identifica `+` e `−`, e um traço no terminal não comprova continuidade até outro componente.

O endpoint `POST /scan-terminals` recebe a imagem ou o PDF em bytes. Para PDFs, use `X-Scan-Page` com o número da página, começando em 1. O resultado é `needs_review` e não alimenta o exportador nem o OCR atual.

```sh
curl -fsS -H 'Content-Type: application/pdf' -H 'X-Scan-Page: 3' \
  --data-binary @documentation.pdf http://127.0.0.1:3000/scan-terminals
python scripts/check_bmc011_scan_terminals.py documentation.pdf
```

O benchmark parte da página 3 do manual e testa imagens em escala de cinza a 96 e 72 DPI, com inclinação de −1°, 0° e +1° e contraste integral ou reduzido a 70%. Os 18 contatos visíveis dos seis símbolos foram localizados em cada uma das 12 variantes, dentro de 5 pixels das marcações conferidas. O teste mede localização em rasters produzidos a partir de uma fonte. O próximo marco é resolver polaridade, componentes, junções e fios, obter o mesmo grafo elétrico da netlist conferida e compilar e renderizar o resultado a partir do scan antes do deploy.
