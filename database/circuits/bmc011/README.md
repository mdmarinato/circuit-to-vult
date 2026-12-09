# BMC011 · Wave Animator

A lista mestre da Barton registra **BMC011 — WAVE ANIMATOR** em *Analog projects*. A página do módulo usa o título **BMC11 Waveform Animator**. Três LFOs modulam uma entrada de áudio, e o circuito soma as três células em uma saída. [Lista mestre](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Categoria](https://www.bartonmusicalcircuits.com/synthstuff.html#analog) · [Projeto](https://www.bartonmusicalcircuits.com/saw/index.html)

## Arquivos e referência

- Fonte para conferência da placa e do circuito. [Foto original](https://www.bartonmusicalcircuits.com/saw/pic.jpg) · [Manual e esquema](https://www.bartonmusicalcircuits.com/saw/documentation.pdf)
- Gravações do fabricante com mudanças de controles e frequência durante a execução. [Dente de serra](https://www.bartonmusicalcircuits.com/mp3s/waveansaw.wav) · [Triangular](https://www.bartonmusicalcircuits.com/mp3s/waveantri.mp3) · [Senoidal](https://www.bartonmusicalcircuits.com/mp3s/waveansin.mp3)
- Modelo nominal com três células e alimentação de ±12 V. [Netlist pino a pino](../../../fixtures/barton/bmc011-pins.cir) · [Vult](../../../web/references/bmc011_wave_animator.vult) · [Ficha e checksums](record.json)

## Auditoria pino a pino

O PDF anexado coincide byte a byte com o manual da Barton de 8 de abril de 2013. O Studio identifica essa revisão pelo SHA-256 e entrega a [netlist SPICE conferida](../../../fixtures/barton/bmc011-pins.cir), o Vult e um WAV de quatro segundos renderizado pelo código compilado. Esse caminho usa os pinos conferidos do PDF conhecido. Scans compatíveis seguem a conversão descrita abaixo.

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

## Conversão a partir do scan

No Studio, envie a página 3 inteira em cores, como PDF de uma página, PNG ou JPEG. O leitor localiza os seis símbolos, distingue as entradas positivas e negativas e segue os segmentos e junções coloridos da folha. O perfil cadastrado verifica os rótulos nominais, compara as ligações medidas dos componentes com a netlist auditada e aceita o modelo Vult quando o grafo coincide. Os pinos de alimentação e as três cópias da célula vêm das páginas complementares do manual. O Vult compilado gera quatro segundos de WAV com uma senoide de 110 Hz e entrada de pico de 3 V.

| Validação | Resultado |
| --- | --- |
| Geometria dos seis amplificadores | 18/18 terminais nas 12 variantes de localização a 72 e 96 DPI |
| Conversão nominal em cores | 18/18 casos de PNG, JPEG e PDF rasterizado a 72 e 96 DPI, com inclinação de −1°, 0° e +1° |
| Controles de erro | Pino aberto, curto, marca de polaridade ausente e valor ausente retornam para revisão |
| Comportamento simulado | Erro de 0,0044 V RMS no misturador e diferença inferior a 0,04% nas frequências dos três LFOs |
| Áudio físico pareado | Pendente. As demos oficiais permitem comparação de timbre |

O catálogo marca o módulo como referência de teste. A geometria descrita neste perfil é a da revisão auditada. Fotos de placa, outros layouts e o reconhecimento completo em escala de cinza precisam de validação separada.

```sh
python scripts/check_bmc011_scan_conversion.py documentation.pdf --studio-fixture /tmp/bmc011-scan.pdf
BMC011_PDF=documentation.pdf BMC011_SCAN_PDF=/tmp/bmc011-scan.pdf python scripts/check_studio.py
python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local
```
