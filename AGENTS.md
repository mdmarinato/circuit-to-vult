# Guia de trabalho do Circuit2DSP

Use [plano.md](plano.md) para prioridades de produto, [PROJECT.md](PROJECT.md) para resultados e operação, e [database/README.md](database/README.md) para o contrato do catálogo. A Barton continua como fonte principal. O BMC011 é o caso ativo. Monotron e Falstad são referências com escopos próprios.

## Conversão e evidência

- Use o grafo de componentes, pinos, nós e valores como fronteira entre extração e DSP. Preserve a origem da evidência e a possibilidade de validar o mesmo circuito a partir de uma netlist revisada.
- Registre três resultados independentes por circuito e revisão. **Extração** compara topologia e valores com o esquema. **Modelo** compara o Vult compilado com uma referência independente. **Hardware** compara com uma captura pareada do aparelho. Uma demo sonora é opcional para cadastro e conversão.
- Explicite valores ilegíveis, pinos ambíguos e topologias sem suporte. Preserve o que foi reconhecido e bloqueie a exportação quando a informação faltante afetar o comportamento. Identifique modelos comportamentais e parâmetros estimados.
- Compare uma saída por vez com estímulo, controles, carga, estado inicial e taxa de amostragem documentados. Use referência analítica quando houver e ngspice para medições elétricas. Para circuitos digitais ou híbridos, verifique também níveis, estados, transições e temporização conforme o bloco.
- Trabalhe com circuitos pequenos que acrescentem uma capacidade verificável. Use os bloqueios observados nos módulos do catálogo para escolher o próximo caso. Antes de ampliar um solver, cubra o comportamento atual com uma referência executável.
- Registre resultados com procedência, condições, versões e hashes quando necessários para repetir o ensaio. Para renders determinísticos, compare os hashes de duas execuções com as mesmas condições. Limite afirmações de fidelidade ao ramo, saída e condições testados. Guarde URL e hash de materiais externos. Redistribuição e treinamento dependem dos direitos de cada item.

## Verificação e documentação

Execute `make verify` com as dependências de [PROJECT.md](PROJECT.md#verify-and-rebuild). Use os testes focados enquanto modifica uma capacidade e mantenha os controles negativos. Atualize a fonte de `monotron.html` e regenere o HTML pelo script quando necessário. Registre decisões que alterem os contratos e seus critérios de aceitação junto à documentação existente.

A [linha de base de engenharia](PROJECT.md#linha-de-base-de-engenharia) relaciona o código atual às etapas de extração, modelagem, verificação e catálogo. Ela também registra o próximo passo de medição.

Para mudanças de Studio ou verificação, siga a [direção integrada](plano.md#direção-integrada-do-studio). Use o catálogo existente e associe cada alegação ao seu escopo de evidência. Preserve os fluxos de revisão, exportação, modo estático e acesso pelo prefixo publicado.
