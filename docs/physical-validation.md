# Validação física e assistiva do Circuit2DSP

## BMC011 · captura pareada

**Estado atual:** pinagem, simulação, manual exato e scans compatíveis têm verificações reproduzíveis. A ficha mantém Hardware pendente até existir uma captura pareada, com estímulo, saída e ajustes documentados. As demos públicas permitem escuta contextual. [Ficha e evidência do BMC011](../database/circuits/bmc011/README.md)

Para iniciar o primeiro ensaio, é preciso ter acesso a uma unidade física e a uma interface cuja faixa de entrada e saída seja compatível com as tensões medidas. Use a alimentação do módulo conforme a documentação da revisão.

1. Anote revisão, alimentação, saída, posição dos controles e carga. Meça o nível de loopback e ruído de fundo da interface.
2. Capture simultaneamente o sinal de entrada e a saída do módulo. Para reproduzir a condição do exemplo, use senoide de 110 Hz a 3 V de pico **no módulo**, controles nominais e pelo menos 4 s de trecho útil a 48 kHz. Se as condições físicas forem outras, registre os valores e renderize o modelo nessas condições.
3. Registre a calibração, ganhos, offset e alinhamento. Compare a saída calibrada em volts, com métricas de forma de onda, espectro e frequência dos LFOs só quando os sinais permitirem. Use ganho de escuta separado. Guarde os hashes dos arquivos e a versão do modelo.
4. Atualize a ficha com a referência ao ensaio e seus limites. A comparação sintética de dois sinais conhecidos no Studio verifica o método da bancada.

## Monotron Delay · circuito completo

A auditoria de R71/C21/R73 e o controle de fio aberto continuam reproduzíveis pelo Studio e pela suíte Chromium/ngspice. A verificação do instrumento completo começa com uma netlist conferida por bloco. Registre componentes, alimentação, controles, conexões entre blocos e condições iniciais. Valide oscilador, modulação, filtro, delay e saída separadamente contra referências adequadas antes de validar o encadeamento. O ensaio físico exige uma unidade, entrada e saída capturadas e estado de controles documentado. O POC 00 continua apresentado como player comportamental. [Escopo no registro do projeto](../PROJECT.md#escopo-do-monotron)

## Verificação em aparelhos e leitores de tela

A suíte Chromium tem um roteiro opcional de axe para o Studio, o painel A/B, a revisão de scan e a ficha do BMC011 a 320 px. Use `AXE_CORE=/caminho/axe.min.js python scripts/check_studio.py` com axe-core 4.10.3 e as dependências de teste instaladas. Os testes automatizados também percorrem estados com teclado. [Auditoria do Studio](audit/studio-upload.md)

Ainda falta observar em aparelho físico a seleção de arquivo e a revisão por coordenadas, incluindo teclado virtual, toque, zoom e orientação. Percorra a mesma tarefa com VoiceOver ou TalkBack e anote foco, nomes de ações e anúncios de importação, revisão e exportação. Registre dispositivo, versão e passos para cada conclusão.
