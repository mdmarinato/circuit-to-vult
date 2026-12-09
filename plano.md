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

- Usar a Barton como fonte principal da linha de conversão. Selecionar da lista mestre o próximo módulo conforme a oportunidade de teste. Manter ID, nome e categoria oficiais na ficha, junto com a classificação técnica, revisão, dependências e direitos por arquivo. Reunir apenas os materiais dos módulos em trabalho. Monotron e as demais fontes ficam como referências secundárias. [Lista mestre Barton](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Catálogo de fontes](database/README.md)
- Para cada módulo, revisar esquema e pinagem, guardar uma netlist de referência, preparar casos de teste e separar arquivos disponíveis para consulta dos que podem ser redistribuídos ou usados em treinamento. Buscar fotos e, quando houver, exemplos sonoros com condições documentadas. Áudio de referência é opcional para cadastrar e converter. Use estímulos gerados para testar o código e registre a comparação física quando houver captura pareada.
- Degradar originais verificáveis para 96 e 72 DPI com inclinação, ruído e compressão. Acrescentar fotos reais e circuitos com formatos de símbolo diferentes. Separar treino e avaliação por circuito e família de variantes. Registrar confusões de símbolos, tokens, pinos e fios para orientar a próxima rodada de rótulos e regras.
- Usar OCR, reconhecimento de símbolos e extração de conectividade em etapas mensuráveis. Treinar com exemplos autorizados e anotados. Manter uploads dos usuários fora do conjunto de treino por padrão.
- Preservar os resultados do benchmark dos três scans com RapidOCR, incluindo **24/24 em 96 DPI, 12 rascunhos verificados e 11 bloqueios por pino aberto**. Medir o ganho de 72 DPI na mesma referência e avaliar separadamente a conversão de módulos completos. [Benchmark](PROJECT.md#degraded-scan-benchmark)

## Projetos em trabalho

- **BMC011 · Wave Animator**, categoria analógica. Conversão funcional do scan colorido da página de sinal da revisão auditada e validação física pendente. [README do módulo](database/circuits/bmc011/README.md) · [Ficha](database/circuits/bmc011/record.json)
