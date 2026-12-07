# circuit2vult: leitura fiel do esquema para Vult e organização do projeto

## 0. Resumo

- Hoje o projeto lê bem um filtro RC desenhado, mas o DSP do Monotron não é gerado a partir das ligações do PDF. Ele vem de templates escritos à mão, escolhidos pelo hash do arquivo. Por isso ainda não existe conversão 1:1.
- O caminho para 1:1 tem quatro passos: ground truth manual de uma região, um grafo único de conexões usado pelos dois leitores, validação contra SPICE e geração de DSP a partir do grafo, começando pelo trecho linear.
- Antes de mudar código, organizar o git: confirmar o commit, criar um ramo por fase e juntar fixture, teste e código em cada commit.

## 1. Estado real do zip (verificado)

| Item | Achado |
| --- | --- |
| Git | O zip não tem `.git`. A árvore bate com a listagem pública do GitHub (branch `main`, 7 commits). O `PROJECT_MEMORY.md` cita `0f7c172` como baseline. Confirmar antes de qualquer alteração. |
| Testes | `python -m unittest discover -s tests` → 2 testes, OK. |
| Conversor RC | `vector_rc.py` e `converter.py` leem um resistor IEC, duas placas de capacitor, fios ortogonais e rótulos IN/OUT/GND. Geram um filtro bilinear a 48 kHz. Esse caminho é testado e funciona. |
| Monotron | Identificado pelo SHA-256 `ce0d8d05…`. `analyze()` roda `circuit2vult.py` para ler blocos e componentes, mas o `.vult` final sai de `vultgen/templates.py` (PT2399, VCO, LFO, VCF "MS-20 style", TPA6111). Os nomes vêm do esquema; a lógica não. |
| Pipeline `circuit2vult/` | Tem nets, componentes, `spice.py`, `validate.py` e `vultgen/linear.py` (MNA com discretização trapezoidal). O app não usa esse caminho para o Monotron. |
| PDF Korg | 1 página vetorial, 813 × 567 pt, 2.559 caracteres, 1.101 linhas, 532 curvas, 1 imagem. A extração encontra 118 designadores únicos, com ruído: `C41748` e `C41749` parecem artefatos e precisam ser verificados. |
| Posições (pt, origem no topo) | R71 em (632, 179), C21 em (653, 179), C22 em (656, 120), R72 em (420, 135). |
| Ausente no zip | Pasta `docs/`, Circuit Studio, `docs/MONOTRON_R71_C21.md`, `docs/ROADMAP.md`, `docs/CIRCUIT_STUDIO.md`. O texto que você colou descreve esses itens. Ou eles estão em outro commit ou branch, ou o texto descreve um estado planejado. Conferir com `git log --all`. |
| Idioma | `PROJECT_MEMORY.md` pede documentação de desenvolvedor em inglês. `circuit2vult/` está em português. Definir uma convenção. |

## 2. Por que a leitura atual não é 1:1

1. Os blocos são escolhidos por nome e os templates não consultam as redes. Se o esquema mudar, o DSP não muda.
2. Os valores de R71 e C21 entram apenas no modelo RC de teste. No Monotron não entram.
3. Os designadores têm ruído e a pinagem não é validada contra nada.
4. Não existe ground truth. Nenhum arquivo afirma "R71 liga X a Y".
5. Não há comparação de todo o circuito com SPICE. `validate.py` depende de blocos que o app não gera.
6. Os nomes PT2399, TPA6111 e "MS-20 style" aparecem nos templates. O zip não prova que esses componentes estão no esquema. Confirmar no PDF.

## 3. Caminho recomendado

**Fase 0. Ground truth (primeiro passo).**
Recortar a região em torno de R71 e C21 (aprox. x 600–700, y 100–220 pt), renderizar em 600 dpi e anotar à mão um JSON com designador, valor, pinos, junções, nets e incertezas. Salvar em `fixtures/monotron/r71_c21.truth.json`, com a fonte e o uso permitido.

**Fase 1. Grafo único.**
Um modelo de dados (componentes, pinos, nets e origem na página) alimentado pelo leitor de texto e pelo leitor vetorial. Teste: as duas fixtures equivalentes produzem o mesmo grafo e os mesmos coeficientes.

**Fase 2. Cobertura de topologia.**
Rotação, escala, junções, cruzamentos sem conexão e símbolos de terra. Criar fixtures antes de criar regras. Cada mudança deve alterar o grafo do jeito esperado.

**Fase 3. Trecho linear, validado contra SPICE.**
Exportar o grafo como netlist, simular com ngspice e usar a resposta em frequência como referência. Gerar Vult com `vultgen/linear.py` a partir do grafo. Comparar ganho e fase em várias frequências. Alterar um componente e conferir se a mudança prevista acontece.
Antes de escolher o VCF como primeiro estágio, confirmar no esquema quais partes dele são lineares. Os transistores ficam como blocos separados.

**Fase 4. Não linear.**
Transistores, diodos e JFETs entram como modelos explícitos, rotulados como "modelo" e não como "extraído".

**Fase 5. Instrumento completo, bloco por bloco.**
Cada bloco registra a origem de cada parâmetro: medido no esquema, modelo ou ajuste manual.

## 4. Critérios de aceite

- **Pinagem:** cada terminal de R71 e C21 bate com a anotação. Incluir um rótulo vizinho concorrente e um fio aberto, que deve ser rejeitado.
- **Resposta:** ganho e fase em pelo menos 5 frequências, comparados com o ngspice, com tolerância definida antes do teste (por exemplo, 0,1 dB e 1°).
- **Sensibilidade:** alterar C21 muda a frequência de corte conforme a fórmula.
- **Som:** nada disso prova fidelidade sonora. Medir separadamente, com condições registradas.

## 5. Git e organização

- **Ramos:** `main` sempre estável (testes e build passam). Um ramo `feat/<fase>` por fase, com PR para `main`.
- **Commits:** pequenos, com fixture, teste e código juntos. Formato `area: ação`, por exemplo `extract: match R71 pins to ground truth`.
- **Tags:** `v0.1-rc-vector` marca o estado atual. Depois, uma tag por fase concluída.
- **`.gitignore`:** acrescentar `build/`, `out/`, `*.raw` e `*.cir`. Não ignorar os arquivos de ground truth.
- **Verificação antes de commit:** `python -m unittest discover -s tests` e `python scripts/build_lab.py --compiler node_modules/.bin/vultc`, comparando o hash do kernel.
- **Registro:** ao fim de cada fase, atualizar `PROJECT_MEMORY.md` com commit, fixture, comando, resultado observado e incertezas. O próprio projeto pede isso.
- **`monotron.html`:** regenerar só em PRs que mudem template ou lab, para o diff ser legível.

## 6. Prompt sugerido para o Codex

```
Work in the existing checkout. Do not change code yet.
1. Run `git status -sb` and `git log -5 --oneline --all`. Report the current HEAD and whether it matches 0f7c172.
2. Check whether any branch contains docs/, Circuit Studio, docs/MONOTRON_R71_C21.md or docs/ROADMAP.md. Report the branch names.
3. Run `python -m unittest discover -s tests` and report the result.
4. Create branch feat/ground-truth-r71-c21 from main. Do not commit yet.
Report the results before proposing any edits.
```

## 7. Próximos passos

1. Codex: executar o prompt acima e reportar HEAD, branches e resultado dos testes.
2. Você: confirmar se o esquema que vale é o `monotron_DELAY_sch.pdf` do zip e se R71/C21 são os pontos de partida.
3. Eu: gerar o recorte e o rascunho da anotação da Fase 0 para você revisar.
4. Decidir a convenção de idioma para a documentação do repositório.

## 8. Perguntas em aberto

- Os arquivos de `docs/` e o Circuit Studio existem em algum commit ou branch?
- O projeto aceita documentação em português, ou deve seguir o inglês do `PROJECT_MEMORY.md`?
- Quais componentes do Monotron o esquema realmente contém (PT2399, TPA6111 etc.)?
