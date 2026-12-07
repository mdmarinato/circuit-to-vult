# circuit2vult — Plano de Atualização: Conversão 1:1 (PDF de esquemático → Vult, peça por peça)

> Documento para o Codex. Objetivo: evoluir o `circuit2vult` de "prova de conceito com templates comportamentais" para um **pipeline determinístico, rastreável e verificável** em que o usuário envia o PDF de um esquemático (ex.: Korg Monotron Delay) e o sistema gera um módulo Vult onde **cada componente do esquemático corresponde a uma peça do código gerado**, validado contra um simulador de referência (SPICE).

---

## 0. Como o Codex deve trabalhar (leia primeiro)

1. **Auditoria antes de código.** Leia na ordem: `PROJECT_MEMORY.md`, `README.md`, `converter.py`, `vector_rc.py`, `circuit2vult/*`, `scripts/build_lab.py`, `web/*`, `tests/*`. Gere `docs/AUDIT.md` com: fluxo de dados real, funções públicas, o que é hardcoded, o que é genérico, cobertura de testes.
2. **Não quebrar o que funciona.** O caminho do esquemático Korg de referência (aceito por SHA-256) e o build `python scripts/build_lab.py --compiler node_modules/.bin/vultc` → `monotron.html` são **golden regression**. Todo PR precisa manter ambos verdes.
3. **Trabalhe em fases pequenas** (seção 7). Cada fase termina com testes passando, `PROJECT_MEMORY.md` atualizado e um resumo curto do que mudou.
4. **Nunca invente valores.** Se um valor de componente, pinagem ou nó não puder ser extraído do PDF com confiança, marque como `unresolved` com motivo, e exiba na UI. Falha explícita > resultado plausível errado.
5. **Tudo rastreável.** Cada componente, nó e linha de Vult gerada deve apontar de volta para (página, bbox) do PDF.

---

## 1. Estado atual (o que o README confirma)

| Área | Situação hoje |
|---|---|
| Entrada | PDF de referência Korg aceito **pelo digest SHA-256**; para outros PDFs, netlist em texto ou "single-cell vector drawing" |
| Extração genérica | Apenas filtros RC de 1ª ordem (low-pass / high-pass); resistor IEC + 2 placas de capacitor, fios ortogonais, labels IN/OUT/GND |
| Controles | Resistor variável de dois terminais `VR1`… vira controle de resistência |
| Modelo do Monotron | **Templates comportamentais** (cyBORG Delay monotrem, 48 kHz), não simulação componente a componente |
| Validação | "Concordância com medições de um Monotron Delay físico ainda não estabelecida" |
| Saída | `monotron.html` offline com Vult compilado via `vultc -jscode`; função `Player_monotron_delay_do` |
| Pacotes | `circuit2vult/` (extração, conectividade, classificação de blocos, geração DSP), `web/`, `scripts/`, `tests/`, `examples/` |

> Observação: esta análise foi feita a partir do README. O conteúdo de `PROJECT_MEMORY.md` e do código-fonte não foi inspecionado; a fase 0 serve para confirmar/corrigir as premissas abaixo.

### Lacunas em relação ao objetivo "1:1"

1. **O Monotron é um caso especial, não um resultado do pipeline.** Reconhecer o PDF por hash e aplicar blocos prontos é um *lookup*, não uma conversão. O Monotron precisa sair do mesmo pipeline que qualquer outro PDF.
2. **Vocabulário de componentes mínimo.** Só R, C e pot em RC. Faltam diodos, BJT, JFET, op-amps, OTA, chaves, indutores, fontes, CIs de delay, conectores, jumpers.
3. **Sem netlist canônica.** Não há representação intermediária (IR) única, serializável e versionada entre "extração" e "geração".
4. **Geração por template, não por componente.** Não há mapeamento componente → módulo Vult nem composição por conectividade.
5. **Sem solver de circuito.** Não há análise nodal / estado-espaço / WDF; logo, interação entre estágios (carregamento, impedâncias) não é modelada.
6. **Sem verificação contra referência.** Sem SPICE golden, sem métricas (Bode, transiente, THD), sem tolerâncias.
7. **Sem tratamento de PDFs raster/escaneados**, múltiplas páginas, hierarquia, net labels entre páginas, barramentos.
8. **Sem rastreabilidade** PDF ↔ netlist ↔ Vult.
9. **Controles limitados** (pot de 2 terminais); pots de 3 terminais (wiper), chaves, trimpots e taper log/lin não tratados.

---

## 2. Definição de "1:1" (níveis de fidelidade)

| Nível | Nome | Critério de aceite |
|---|---|---|
| **L0** | Topologia 1:1 | Toda peça e toda ligação do PDF aparece na netlist; nenhuma peça/ligação extra. Verificado por checklist e diff automático contra netlist manual |
| **L1** | Componente 1:1 | Cada refdes da netlist tem exatamente um módulo/instância Vult correspondente (ou um *stamp* no solver), com valor e pinagem do PDF |
| **L2** | Comportamento 1:1 vs SPICE | Resposta AC e transiente do Vult dentro de tolerância definida frente a ngspice rodando a mesma netlist |
| **L3** | Hardware | Comparação com gravações/medições de unidade física (fora do escopo automático; deixar hooks para importar WAV e comparar) |

Meta deste plano: **L0 + L1 + L2 para o Monotron Delay e para um corpus de circuitos de teste**. L3 apenas preparado.

---

## 3. Arquitetura-alvo do pipeline

```
PDF ─► [A Ingestão] ─► [B Extração geométrica] ─► [C Reconhecimento de símbolos]
        │                                              │
        │                                              ▼
        │                                  [D Conectividade / nets]
        │                                              │
        ▼                                              ▼
   Raster? OCR/visão ───────────────────────►  [E Netlist canônica (IR JSON)]
                                                       │
                          ┌────────────────────────────┼─────────────────────────┐
                          ▼                            ▼                         ▼
                 [F Validação ERC]          [G Export SPICE (.cir)]     [H Geração Vult peça-por-peça]
                          │                            │                         │
                          ▼                            ▼                         ▼
                  relatório de                ngspice (golden)            vultc → JS/C++
                  incertezas                          │                         │
                                                      └──────► [I Comparador] ◄─┘
                                                                   │
                                                                   ▼
                                                  [J Workbench: PDF ↔ netlist ↔ Vult ↔ gráficos]
```

### 3.1 IR canônica (`circuit.json`) — contrato central

Versione com `schema_version`. Campos mínimos:

```json
{
  "schema_version": "1.0",
  "source": { "file": "monotron_DELAY_sch.pdf", "sha256": "...", "pages": 1 },
  "components": [
    {
      "refdes": "R12",
      "type": "resistor",
      "value": { "raw": "10k", "si": 10000.0, "unit": "ohm", "tolerance": null },
      "pins": { "1": "N_017", "2": "N_018" },
      "provenance": { "page": 1, "bbox": [x0, y0, x1, y1], "symbol_confidence": 0.97 },
      "flags": []
    }
  ],
  "nets": [
    { "id": "N_017", "names": ["VCC_FILT"], "pins": ["R12.1", "C5.1"], "provenance": [...] }
  ],
  "controls": [
    { "id": "CUTOFF", "refdes": "VR2", "kind": "pot3", "range": [0, 1], "taper": "unknown" }
  ],
  "ports": { "inputs": [], "outputs": ["OUT"], "ground": "0", "supplies": ["VCC"] },
  "unresolved": [
    { "what": "value", "refdes": "C9", "reason": "texto ilegível/ambíguo", "candidates": ["100n", "10n"] }
  ]
}
```

Regras: nada é descartado silenciosamente; ambiguidades vão para `unresolved[]`; `flags` indica coisas como `value_inferred`, `pin_order_guessed`.

---

## 4. Trabalho por estágio

### A. Ingestão
- Detectar tipo: PDF vetorial, PDF raster/escaneado, imagem (PNG/JPG), netlist SPICE (`.cir/.net`), KiCad netlist (`.net`), formato texto atual.
- Multipágina: tratar páginas como folhas; resolver net labels/off-page connectors entre páginas.
- Normalizar transformações (rotação de página, CTM, escala) antes de extrair geometria.
- **Remover o gate por hash** como mecanismo de reconhecimento. O hash passa a ser apenas *metadado* e chave de cache/teste golden.

### B. Extração geométrica (PDF vetorial)
- Extrair paths (linhas, curvas, retângulos), texto com posição/fonte, e imagens embutidas (PyMuPDF/pdfminer; escolher o que o código já usa).
- Pré-processar: unir segmentos colineares, snap em grade, tolerância configurável, detectar junções (T, cruzamento com/sem ponto), pontes/saltos.
- Separar camadas lógicas: fiação, símbolos, texto, molduras/legendas.

### C. Reconhecimento de símbolos
Construir uma **biblioteca de símbolos declarativa** (`circuit2vult/symbols/*.yaml`) com: geometria característica, pontos de pino, variantes (IEC/ANSI, rotações/espelhamentos), regras de desambiguação por texto (R/C/L/D/Q/U/VR/SW…).

Prioridade de tipos (ordem de implementação):
1. R, C (cerâmico/eletrolítico polarizado), VR/pot 2 e 3 terminais (wiper), GND, VCC/V+/V-, labels de net
2. Diodo, LED, Zener
3. BJT NPN/PNP (pinos B/C/E por posição + seta)
4. JFET/MOSFET
5. Op-amp (pinos +, −, OUT, V+, V−), comparador, OTA
6. Chaves/SPDT/jack com normalling
7. Indutor/transformador
8. CIs genéricos (retângulo com pinos numerados) — com **tabela de modelos por part number** (ver seção F do Vult)

Cada reconhecimento devolve `confidence` e candidatos alternativos. Abaixo de limiar → `unresolved`.

### D. Conectividade
- Grafo de nets a partir de fios + junções + labels; union-find com regras explícitas para cruzamentos sem junção.
- Associar texto de valor/refdes ao componente mais próximo com regra de desempate documentada (distância + orientação + alinhamento).
- Parser de valores SI robusto: `4.7k`, `4k7`, `100n`, `0.1u`, `µ`, `Ω`, `pF/nF/uF`, `MEG` vs `m`.
- Resolver `GND` múltiplos como um único nó; identificar rails de alimentação.

### E. Netlist canônica
- Emitir `circuit.json` + relatório legível (`netlist.md`) listando todos os componentes e nets.
- **Round-trip**: `circuit.json` → SPICE → ngspice deve rodar sem erro de sintaxe.

### F. Validação (ERC)
Regras mínimas: pino flutuante, net com um único pino, curto entre rails, op-amp sem realimentação identificável (aviso), capacitor polarizado invertido (aviso), refdes duplicado, valor ausente. Saída: lista com severidade (`error/warn/info`) exibida no workbench.

### G. Export SPICE
- Gerar `.cir` com modelos de dispositivo (`.model`) coerentes com a biblioteca.
- Fontes de estímulo parametrizáveis (senoide, degrau, varredura AC).
- Esta é a **referência dourada** para L2.

### H. Geração Vult peça-por-peça (núcleo do pedido)

**Princípio:** cada refdes do esquemático → uma entidade nomeada no Vult, preservando o refdes (ex.: `R12`, `C5`, `Q1`). Comentários no código gerado citam `page/bbox`.

Estratégias, em ordem de preferência (implementar como backends selecionáveis):

1. **Backend "MNA/estado-espaço" (preferido para 1:1 real).**
   - Cada componente contribui com um *stamp* na matriz nodal modificada (MNA).
   - Elementos reativos via modelo companheiro (trapezoidal/bilinear) a 48 kHz (parametrizar `fs`); *pre-warping* opcional.
   - Não linearidades (diodo, BJT, JFET, op-amp saturando): Newton-Raphson com nº máximo de iterações fixo e *warm start*; documentar custo.
   - Para circuitos pequenos (Monotron), gerar a resolução já **simbolicamente pré-fatorada** (ex.: eliminação gaussiana desenrolada em Vult) para evitar arrays dinâmicos. Confirmar suporte a arrays/`mem` na versão pinada do `vultc`.
2. **Backend "blocos por conectividade" (híbrido).** Para subcircuitos reconhecidos (RC, filtro ativo, VCO relaxação, delay), usar módulo Vult parametrizado pelos **valores reais extraídos** (nunca constantes copiadas à mão). Cada módulo declara quais refdes consome; o gerador verifica que **todos** os refdes foram consumidos por exatamente um bloco ou por um stamp — senão falha com lista de "peças órfãs".
3. **Backend "WDF"** (opcional, futuro): árvore de ondas digitais para topologias série/paralelo.

**Regra de cobertura (invariante testável):**
`conjunto(refdes na netlist) == conjunto(refdes consumidos pelo gerador) ∪ conjunto(refdes explicitamente ignorados com justificativa)`.
O gerador emite `coverage.json` com essa conta; CI falha se houver peças órfãs.

**Controles:** pots de 3 terminais geram divisão de resistência `R*pos` / `R*(1-pos)` com taper configurável; chaves viram parâmetros discretos; todos expostos na assinatura da função `Player_<nome>_do` e no painel do `web/`.

**CIs especiais (ex.: delay do Monotron):** manter uma tabela `circuit2vult/models/ics.yaml` por part number → modelo Vult dedicado (com parâmetros do datasheet) e pinagem. Se o part number não está na tabela: `unresolved` + modelo *placeholder* **explicitamente marcado** como aproximação (flag `behavioral_approximation`), nunca silencioso.

### I. Comparador (verificação L2)
- Rodar ngspice (headless, `ngspice -b`) com a netlist exportada e o Vult compilado (via Node, usando o mesmo `vultc -jscode`) com mesmos estímulos.
- Testes: resposta AC (magnitude/fase em 20 Hz–20 kHz), transiente (degrau, senoide a várias frequências), THD em amplitudes crescentes, ponto de operação DC.
- Métricas: erro máximo em dB, erro RMS normalizado, desvio de frequência de corte, desvio de fase. Tolerâncias por teste em `tests/tolerances.yaml`.
- Relatório HTML/PNG com sobreposição SPICE × Vult.

### J. Workbench (`/workbench`)
- Visão em três painéis sincronizados: **PDF com overlays** ↔ **lista de componentes/nets** ↔ **Vult gerado**. Clicar numa peça destaca as três.
- Painel de incertezas (`unresolved`) com edição manual (corrigir valor/pino/tipo) e re-geração.
- Painel de cobertura (peças consumidas vs órfãs).
- Gráficos SPICE × Vult e botões de áudio para auditar.
- Exportar: `circuit.json`, `.cir`, `.vult`, `coverage.json`, relatório.

---

## 5. Caso-alvo: Korg Monotron Delay (`examples/monotron_DELAY_sch.pdf`)

Objetivo: **o mesmo PDF passa pelo pipeline genérico** e gera o Vult; o resultado novo é comparado com o modelo comportamental atual (que vira baseline, não verdade).

Checklist de blocos a localizar no esquemático (confirmar no PDF; não assumir topologia de memória):

- [ ] Alimentação e filtragem de rails; referências de tensão
- [ ] Ribbon controller → divisor/offset → entrada de controle do VCO
- [ ] VCO (forma de onda e conversão de controle → frequência)
- [ ] LFO (taxa, profundidade, destino da modulação)
- [ ] VCF (cutoff, e realimentação/ressonância se houver)
- [ ] Estágio de mixagem/VCA/saída e volume
- [ ] Delay: CI/clock, tempo, feedback, filtros de entrada/saída do delay, mix
- [ ] Saída/fone

Entregável: planilha viva `docs/monotron_parts_map.md` com a tabela abaixo preenchida automaticamente pelo gerador:

| Refdes | Tipo | Valor | Nets | Bloco | Módulo/stamp Vult | Status (`ok/unresolved/approx`) |
|---|---|---|---|---|---|---|

Critério de aceite do caso: 100% dos refdes presentes em `parts_map` com status ≠ `missing`; `coverage.json` sem órfãs não justificadas; testes L2 dentro de tolerância nos blocos filtro/VCO/delay, ou desvios documentados com causa (ex.: não linearidade não modelada).

---

## 6. Qualidade, testes e dados

### Corpus de circuitos de teste (`tests/corpus/`)
Criar PDFs **sintéticos** (gerados por script, ground truth conhecido) e reais, em dificuldade crescente:
1. RC LP / HP (já suportado — vira regressão)
2. RC em cascata (carregamento entre estágios)
3. Divisor com pot de 3 terminais
4. Filtro ativo Sallen-Key (op-amp ideal → op-amp com GBW)
5. Diodo clipper (não linearidade simples)
6. Estágio BJT emissor comum
7. Oscilador de relaxação (op-amp + RC)
8. Estágio de delay simplificado
9. Monotron Delay completo

Cada caso tem: PDF, `expected_circuit.json` (manual), `expected.cir`, tolerâncias L2.

### Testes obrigatórios
- **Unit:** parser de valores SI; reconhecimento de cada símbolo (inclui rotações/espelhos); união de nets.
- **Property-based (Hypothesis):** gerar netlists aleatórias válidas → renderizar PDF sintético → extrair → comparar com original (round-trip L0).
- **Golden:** build do `monotron.html` reprodutível (hash de saída estável ou diff semântico).
- **Cobertura de peças:** invariante da seção 4.H.
- **L2:** comparador SPICE × Vult por caso do corpus.
- **Robustez:** PDF rotacionado, com escala diferente, com ruído gráfico, com fonte diferente.

### CI
GitHub Actions: Python 3.11+, `npm ci`, ngspice instalado, rodar suíte completa + build do lab; publicar relatórios do comparador como artefatos.

---

## 7. Roadmap em fases (cada fase = 1 PR/entrega)

### Fase 0 — Auditoria e rede de segurança
- Gerar `docs/AUDIT.md`; mapear hardcodes (hash gate, constantes do Monotron).
- Congelar golden: testes que travam o comportamento atual (RC, Monotron, build do lab).
- **Aceite:** suíte golden verde; lista de hardcodes documentada.

### Fase 1 — IR canônica + export
- Definir `circuit.json` (schema JSON Schema em `docs/schema/`), serializar saída atual do extrator RC nesse formato.
- Export SPICE básico (R, C, V, fontes) e rodar ngspice no CI.
- **Aceite:** RC LP/HP: `circuit.json` e `.cir` gerados; AC do SPICE bate com o Vult atual.

### Fase 2 — Biblioteca de símbolos e extração ampliada
- Biblioteca declarativa de símbolos; adicionar pot 3 terminais, GND/rails, labels, diodo, BJT.
- Conectividade robusta (junções, cruzamentos, net labels, multipágina).
- **Aceite:** corpus 1–6 extraído com L0 100%.

### Fase 3 — Gerador peça-por-peça (backend MNA)
- Stamps para R, C, L, fontes, pots; companheiro bilinear; depois diodo/BJT/JFET com Newton.
- `coverage.json` + invariante de peças órfãs; comentários de rastreabilidade no Vult.
- **Aceite:** corpus 1–6 com L2 dentro de tolerância e cobertura 100%.

### Fase 4 — Op-amps, osciladores, CIs
- Modelo de op-amp (ideal → com GBW/slew/saturação de rail); tabela de CIs por part number.
- **Aceite:** corpus 7–8 com L2 documentado.

### Fase 5 — Monotron pelo pipeline genérico
- Remover gate por hash do caminho de conversão; Monotron entra como qualquer PDF.
- Preencher `docs/monotron_parts_map.md` automaticamente; comparar com baseline comportamental.
- **Aceite:** seção 5.

### Fase 6 — Workbench 3 painéis + correção manual
- Overlays, edição de `unresolved`, re-geração, gráficos SPICE × Vult.
- **Aceite:** usuário corrige uma peça ambígua na UI e a netlist/Vult atualizam.

### Fase 7 — Entradas difíceis
- PDF raster/escaneado (detecção de símbolos por visão computacional + OCR para valores); importar netlists KiCad/SPICE.
- **Aceite:** ≥ 1 esquemático raster do corpus com revisão humana mínima.

### Fase 8 — Polimento e L3
- Performance (custo por amostra, número de iterações Newton), alvos de saída (JS, C++, VST via Vult), hooks para comparar com WAV gravado de hardware.

---

## 8. Riscos e decisões a registrar em `PROJECT_MEMORY.md`

| Risco | Mitigação |
|---|---|
| PDFs de esquemático variam muito em estilo | Biblioteca de símbolos declarativa + `unresolved` explícito + correção manual na UI |
| Custo computacional do MNA/Newton em tempo real | Pré-fatoração para circuitos pequenos, iterações limitadas, oversampling opcional, backend híbrido por blocos |
| Vult com limitações (arrays, laços) | Verificar versão pinada do `vultc`; desenrolar código gerado quando necessário |
| Modelos de semicondutores/CIs sem datasheet | Marcar `behavioral_approximation`, nunca esconder |
| Valores/pinagens extraídos errados | Confiança por item, ERC, comparação com SPICE e revisão humana |
| "Funciona no SPICE mas não no hardware" | L3 como etapa futura; documentar que L2 ≠ fidelidade ao produto físico |

---

## 9. Legal e atribuição

- Manter atribuição à Korg (esquemático e identificação do produto); o projeto é independente e não afiliado.
- Reforçar na UI e no README: "use materiais para os quais você tem direitos"; a conversão não concede direitos de propriedade intelectual de terceiros.
- Não embutir PDFs de terceiros além do já incluído sem confirmar licença/uso.

---

## 10. Critérios globais de conclusão

- [ ] Nenhum caminho de conversão depende de hash para reconhecer circuito
- [ ] `circuit.json` versionado, validado por JSON Schema
- [ ] Todo refdes do PDF aparece na netlist e é consumido por exatamente um bloco/stamp (ou ignorado com justificativa) — `coverage.json` limpo
- [ ] Export SPICE + comparador SPICE × Vult no CI com tolerâncias versionadas
- [ ] Monotron Delay convertido pelo pipeline genérico, com `monotron_parts_map.md` gerado
- [ ] Workbench com sincronização PDF ↔ netlist ↔ Vult e correção manual de incertezas
- [ ] `monotron.html` continua sendo gerado de forma reproduzível e funciona offline
- [ ] `PROJECT_MEMORY.md` e `README.md` atualizados (capacidades reais, limitações, como rodar testes)

---

## 11. Prompt sugerido para colar no Codex

```
Leia CIRCUIT2VULT_UPGRADE_PLAN.md na raiz do repositório e execute a Fase 0.
Gere docs/AUDIT.md, congele testes golden (RC, Monotron, build do lab) e
liste todos os hardcodes (inclusive o gate por SHA-256). Não altere comportamento.
Ao terminar, atualize PROJECT_MEMORY.md, rode toda a suíte e me devolva:
(1) resumo do que encontrou, (2) lista de lacunas confirmadas vs. as premissas
da seção 1, (3) ajustes sugeridos ao roadmap antes de iniciar a Fase 1.
Prossiga fase a fase, só avançando quando os critérios de aceite estiverem verdes.
```
