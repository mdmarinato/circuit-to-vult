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

## Direção integrada do Studio

A entrega principal é uma conversão que a pessoa consegue **ouvir, inspecionar e baixar**, com a origem e o alcance da evidência ao lado do resultado. O Studio serve tanto quem quer experimentar um circuito quanto quem precisa verificar cada conexão. A experiência começa em um exemplo funcional e aprofunda a informação conforme a tarefa pede. Freeforge mantém o papel de hospedagem e roteamento já descrito no registro do projeto.

A Barton orienta a escolha de módulos. O BMC011 continua sendo o caso de ponta a ponta, o RC isola o comportamento do conversor e do método de medição, Falstad oferece uma comparação independente para um oscilador e o Monotron preserva dois trabalhos com escopos diferentes: a auditoria de um ramo e o player comportamental.

### Contrato entre conversão, verificação e interface

| Objeto | Onde nasce | O que a interface pode afirmar |
| --- | --- | --- |
| Circuito | Grafo existente com componentes, valores, pinos, nós e evidência de origem. Uma netlist revisada pode entrar no mesmo caminho. | Qual circuito ou trecho foi recuperado, quais valores são incertos e onde a conversão parou. |
| Resultado de conversão | O serviço classifica o arquivo e devolve circuito, módulo conhecido, material para revisão ou motivo de bloqueio. | Se pode ouvir, revisar ou exportar. O ponto do probe e o nó de saída ficam identificados individualmente. |
| Evidência | Teste ou relatório com escopo, referência, condições, versões e hashes dos artefatos pertinentes. | **Extração**, **Modelo** e **Hardware** aparecem como resultados independentes. Uma auditoria de ramo vale para aquele ramo; uma simulação vale para o modelo e as condições medidos. |
| Ficha | O `record.json` no catálogo existente registra a identidade, a revisão e os caminhos da evidência. | Origem, resultados, links e downloads. Um circuito avulso pode oferecer um rascunho baixável. A inclusão no catálogo é feita no repositório. |
| Comparação | Par de sinais com condições registradas, origem, saída, taxa, ganho e alinhamento. | A compatibilidade dos sinais determina as métricas disponíveis e o significado dos resultados. |

A primeira ficha de interface deve consumir o registro Barton já existente. Se Falstad e Monotron precisarem de um formato de leitura comum, derive uma vista a partir das fontes atuais. Adote schema quando houver um consumidor e exemplos reais que sustentem o contrato. Assim há um único registro editável por circuito e os relatórios permanecem reproduzíveis.

### Sequência de trabalho

| Ordem | Entrega | Como saber que está pronta |
| --- | --- | --- |
| 1 | **Auditar o upload e a revisão atuais** e **medir o RC de referência**, em paralelo. A auditoria lê o código e percorre a interface atual. O ensaio elétrico reutiliza o compilador e ngspice. | Auditoria com achados reproduzíveis e testes identificados por ambiente. Relatório RC com duas execuções equivalentes no mesmo ambiente e controle que detecta uma alteração no modelo. |
| 2 | **Melhorar os estados do upload** e **montar a suíte independente de reconhecimento**. | RC válido, BMC011, revisão, pino aberto, formato sem suporte, limite, rede e cancelamento têm resultado e ação claros. A suíte independente tem verdade de referência, controles negativos e divisão por circuito ou família de layout. |
| 3 | **Mostrar evidências e ficha no Studio**, começando pelo BMC011 e pelo relatório de RC. Reordenar o espaço visual a partir dos achados da auditoria. | A pessoa consegue voltar da afirmação ao ensaio ou à fonte. Os acessos atuais continuam disponíveis e os três eixos correspondem aos registros. |
| 4 | **Adicionar comparação de áudio**, primeiro com um par sintético conhecido e depois com material compatível do catálogo. | Troca sincronizada, ganho e alinhamento testados com parâmetros conhecidos. As métricas aparecem conforme a classe do par. |
| 5 | **Ampliar cobertura elétrica e de reconhecimento** conforme os bloqueios medidos. | O novo bloco tem um caso de referência, controles e relatório. Hardware BMC011, Monotron completo e novos estágios avançam com os insumos descritos abaixo. |

A base local já passou no `make verify` em cópia limpa. Use esse comando e faça o ensaio do Studio também com `CIRCUIT_PREFIX=1` ao tocar nos fluxos públicos. Registre o resultado do GitHub Actions quando houver PR. A auditoria local e o relatório de RC podem avançar antes disso.

O Studio já exibe a ficha do BMC011 e uma comparação A/B sintética. O benchmark de layouts independentes tem uma primeira linha de base com 18 casos. A expansão do reconhecimento parte dos valores e rotas ainda pendentes nesse conjunto. A ficha e o exemplo A/B reservam a validação de hardware para quando houver uma captura pareada. [Resultados locais](PROJECT.md#independent-layout-recognition-baseline) · [Protocolo físico e assistivo](docs/physical-validation.md)

### Primeira entrega de interface

Auditar a sequência **escolher arquivo → entender o resultado → revisar quando necessário → ouvir e baixar**. Exercitar 320 px para reflow, um viewport de celular, um de tablet e desktop, além de teclado, foco, zoom, contraste e movimento reduzido. Verificar mensagens com a árvore de acessibilidade e automatizar o que couber no Playwright atual. Emulação, axe e teste em aparelho ou leitor de tela real geram evidências diferentes. Registrar explicitamente quais foram executados. Usar WCAG 2.2 AA como referência para os casos relevantes, incluindo alvo de toque, alternativa ao arraste e foco visível.

A primeira mudança deve reaproveitar a página, os painéis e o solver. Um estado de upload precisa identificar o arquivo, o que ocorreu e a próxima ação. Distinguir reconhecimento, módulo conhecido, revisão necessária, topologia sem suporte e falha de serviço. Com a API atual, mostrar análise indeterminada. Só exibir percentuais ou etapas internas quando houver uma fonte real. Cancelar aborta a espera no navegador e descarta respostas antigas. Na revisão, oferecer campos e rotas navegáveis por teclado, alternativa ao arraste e indicação do motivo que impede exportar. Priorizar status e revisão antes de redesenhar o cabeçalho ou agrupar catálogos.

A direção visual é de instrumento de bancada. Usar cor com significado, texto junto aos estados e brilho reservado ao sinal ou ao foco. Em tela estreita, preservar acesso ao arquivo, ao resultado e à próxima ação antes de escolher uma disposição fixa de painéis. Tokens, tema claro, gavetas, i18n completo e reorganização de catálogo entram conforme os problemas observados. Preservar o modo estático, o prefixo publicado e os fluxos de escuta, Workbench e exportação.

### Primeiro relatório elétrico e benchmark independente

Começar pelo RC passa-baixa e passa-alta de **10 kΩ e 100 nF a 48 kHz**. O exportador atual usa a transformada bilinear com `k = 2·fs·R·C`. O check do Studio consulta ngspice em cinco frequências analógicas mapeadas para comparar com o domínio digital. O relatório deve explicitar os dois eixos de frequência, em vez de tratar esse mapeamento como ajuste dos coeficientes do filtro. Comparar:

1. **Analítico contínuo e ngspice na mesma frequência física**, para conferir a referência.
2. **Resposta discreta analítica e Vult compilado**, para medir erro de implementação.
3. **Modelo digital e referência contínua na mesma frequência nominal**, para expor o efeito do método de discretização. A comparação com o eixo mapeado ajuda a explicar a diferença.

Calcular ganho e fase num grid declarado a partir da resposta ao impulso e checar a cauda antes de truncar. Guardar pontos e resumo em JSON com netlist, hashes, versões, taxa e método. Medir a linha de base antes de fechar limites. Um controle com R alterado apenas no modelo deve produzir o desvio esperado. Verificar determinismo no mesmo ambiente e usar tolerâncias numéricas para comparar ambientes diferentes. CSV, gráficos, valores alternativos e 96 kHz são extensões posteriores. A segunda taxa depende de verificar ou parametrizar o emissor hoje fixado em 48 kHz.

Preservar o benchmark controlado de 33 casos como regressão. Construir a próxima suíte com layouts e valores independentes e netlists verificadas, registrando licença, origem e hash. Separar dev e teste por família de circuito antes de degradar imagens. Medir aceitação indevida, bloqueios corretos, conversões completas, campos corretos/incorretos/ilegíveis, rotas e correções humanas. Relatar denominadores e incerteza; zero aceitações indevidas nos controles é critério de regressão, não garantia geral. Medir scans físicos em uma rodada própria. Recomendações de captura na interface devem refletir essas medições.

### Comparação de áudio e próximas extensões

- **Ensaio pareado.** Usar o mesmo estímulo, controles e saída, com condições de captura e sincronização registradas. Habilitar métricas de forma de onda somente onde o alinhamento e a referência as sustentem. Apresentar o contraste elétrico com amplitudes calibradas; ganho para escuta é um ajuste separado e explícito.
- **Condições documentadas, estímulos diferentes.** Usar escuta e descrições por sinal; métricas agregadas entram apenas com justificativa para a pergunta analisada. **Demos com condições desconhecidas** servem para escuta. A bancada precisa preservar navegação por Tab e manter arquivos locais no navegador.
- **BMC011 físico.** Depende de uma unidade, interface calibrada e captura pareada. O catálogo pode oferecer suas demos e o render atual enquanto o eixo Hardware segue pendente.
- **Monotron completo.** Depende de netlist revisada, modelos por bloco e validação da composição. A fase não herda o resultado do ramo R71/C21/R73.
- **Outras extensões.** Multi-folha, Pultec, LA-2A, catálogo com filtros, espectro avançado e ABX entram quando houver uma tarefa ou hipótese que justifique cada uma. O Catálogo e o relatório devem orientar a escolha do próximo circuito.

### Origem desta síntese

| Material da conversa | Onde está incorporado | Trabalho que segue no plano |
| --- | --- | --- |
| `AGENTS.md` original, guia operacional | O [AGENTS.md](AGENTS.md) do repositório reúne o grafo como contrato, os eixos Extração, Modelo e Hardware, a revisão e a verificação reproduzível. A sequência deste plano usa circuitos pequenos e independentes como referência. | Ampliar a cobertura de dispositivos e solvers conforme os casos medidos. Usar os bloqueios do catálogo para escolher os próximos circuitos. |
| `AGENTS(1).md`, guia de execução | [PROJECT.md](PROJECT.md#linha-de-base-de-engenharia) registra a arquitetura, os testes e o escopo do Monotron. `make verify` é o ponto de entrada local e da CI. | Formular contratos e critérios de fidelidade conforme aparecerem dados e consumidores. Relatórios por bloco precedem uma alegação sobre o instrumento completo. |
| Resumo do Circuit2DSP para UI/UX | A [auditoria do Studio](docs/audit/studio-upload.md) e o [README](README.md) cobrem conversão, probe, audição, exportação, revisão manual e referências. | Observar esses fluxos em aparelhos e leitores de tela reais. |
| `AGENTS-UIUX.md` | A direção visual de bancada e as melhorias de teclado, foco e status estão no Studio. O [contrato acima](#contrato-entre-conversão-verificação-e-interface) define a relação entre ficha, evidência e comparação. | Usar o registro Barton na primeira ficha de interface. Implementar A/B com par de teste conhecido e associar métricas à comparabilidade. |
| `UIUX-AUDIT-UPLOAD(1).md` | A [auditoria](docs/audit/studio-upload.md) documenta o reflow a 320 px, o acesso à revisão, o probe e os estados comprováveis de importação. | Completar o roteiro de revisão por teclado, as avaliações com axe, zoom, câmera e aparelhos físicos. |
| `AGENTS-FIDELITY.md` | `make fidelity-report` realiza o primeiro ensaio de ganho e fase de RC. [PROJECT.md](PROJECT.md#verify-and-rebuild) documenta como reproduzir a medição. | Executar a suíte de reconhecimento com layouts independentes e controles negativos. BMC011 físico e Monotron completo seguem os pré-requisitos desta página. |
| HTML, patch e texto do protótipo | O Studio integra a paleta, o painel de importação, o progresso indeterminado, os atalhos e os controles acessíveis do esquema. A [auditoria](docs/audit/studio-upload.md#evolução-incorporada-do-protótipo) registra as adaptações e as verificações. | Só detalhar etapas de análise quando o serviço puder informar seu estado. |

O plano é o mapa das decisões e da ordem de trabalho. [PROJECT.md](PROJECT.md) registra o que foi medido, [AGENTS.md](AGENTS.md) orienta a execução, e [database/README.md](database/README.md) descreve o contrato do catálogo Barton.
