# Auditoria inicial do upload no Studio

A auditoria usou Chromium 156.0.8078.79, no serviço Python, com viewports de 320, 390, 768 e 1280 px. O exemplo inicial, o PDF vetorial RC e o scan de passa-alta com pino aberto serviram de casos reproduzíveis. O teste com teclado acionou o botão de arquivo e o navegador recebeu os fixtures via Playwright.

| Achado na linha de base | Como foi observado | Primeira correção |
| --- | --- | --- |
| Overflow a 320 px | O seletor de exemplos expandia a largura rolável até 345 px nos três estados. Os demais viewports medidos ficaram na largura esperada. | Limitar o seletor e o campo de relatório da revisão à largura disponível. O teste de Studio confere o reflow a 320 px com o painel aberto e fechado. |
| Próxima ação de revisão distante da mensagem | O scan abria o estado de revisão enquanto o foco ficava no botão de upload. A mensagem indicava o painel, que podia ser aberto com Enter quando sua seção recebia foco. | Colocar a ação **Open Manual review** junto ao status e mover o foco para o painel ao ativá-la. |
| Probe pelo ponteiro | A seleção dos nós do SVG exigia clique. | Expor um seletor nativo dos mesmos nós, sincronizado com o clique no SVG. |
| Osciloscópio em sobreposição | O canvas ocupava espaço sobre o desenho por posicionamento absoluto. | Colocar o osciloscópio abaixo do esquema e rotular seus dois sinais. |

O estudo incluiu [o fluxo atual no código](../../web/circuit-studio.html) e a proposta experimental de UI enviada com `studio-instrument-a11y.patch`. A versão incorporada usa um seletor nativo para o probe e a mensagem de revisão existente com uma ação direta. A trilha de upload depende de dados confiáveis do serviço. O formulário já oferece coordenadas por texto para região e âncoras; a conclusão integral da revisão com teclado ainda precisa de um roteiro dedicado.

A matriz inicial cobre dimensões emuladas e interação em Chromium. Leitores de tela reais, axe, captura por câmera, toque em aparelho físico, zoom de 400% e critérios restantes da WCAG precisam de verificação própria.

## Evolução incorporada do protótipo

A paleta grafite, os estados de foco e o contraste do botão selecionado foram integrados ao HTML atual. As abas usam setas, Home e End, e o esquema oferece uma descrição textual das conexões. O importador mostra o andamento junto ao botão de arquivo, permite cancelar a espera e verifica o limite de 10 MB antes do envio. Uma resposta antiga é descartada quando a pessoa cancela ou escolhe outro arquivo. O navegador aborta a própria requisição; o processamento já iniciado no servidor pode continuar. O Studio usa um estado indeterminado enquanto aguarda a API.

O teste Chromium cobre o cancelamento com a requisição pendente, a recusa de arquivo acima do limite, a troca de abas por teclado, a revisão direta e o reflow a 320 px. A navegação com tecnologias assistivas em aparelhos reais permanece pendente.

O painel identifica o arquivo, mostra seus dados e oferece a próxima ação conforme o resultado. Durante a análise, o indicador é indeterminado. A seleção de nós no próprio esquema usa setas e Enter ou Espaço, com um único nó na ordem de Tab. O seletor nativo oferece a mesma seleção. O teste em Chromium cobre a confirmação por teclado, os estados do painel e a recusa de um arquivo compactado incompatível.
