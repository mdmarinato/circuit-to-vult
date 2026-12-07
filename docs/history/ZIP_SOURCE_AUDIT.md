# circuit2vult — Repository Audit (verified against the uploaded source)

Scope: every tracked file in `circuit-to-vult-main.zip` (4,302 lines of Python/HTML/Vult, excluding `package-lock.json` and PDFs). Method: read the code, ran the unit tests, ran the full 9-stage pipeline on `examples/monotron_DELAY_sch.pdf`, and ran a sensitivity experiment. All numbers below were measured, not estimated. Items marked **(not verified)** could not be checked here (no network, so `npm ci`/`vultc` and the browser were not run).

> This document supersedes the hypotheses in `AUDIT_AND_GAP_ANALYSIS.md` Part A. Where they differ, this one is correct.

---

## 1. Executive summary

| Question | Verified answer |
|---|---|
| Does the Monotron sound come from the circuit? | **No.** The final instrument is a fixed text template. Experiment below proves extracted values do not affect it. |
| Does the PDF reading work? | **Partially.** 142 components found, 132 with values, 213 nets. But only 13 of 142 components have both terminals connected; 59 have none. Net-to-pin linking is mostly broken. |
| Is there a general PDF → DSP path? | **Only RC filters** (`converter.py` + `vector_rc.py`). This path is genuinely circuit-derived and tested. It is the real seed of the product. |
| Is code visible? | A collapsed "Inspect the compiled model's Vult source" panel exists in `monotron.html`. No traceability to the schematic, no highlighting, no provenance. |
| Is the project in English? | **No.** The whole `circuit2vult/` package (≈1,200 accented characters), JSON keys (`designador`, `componentes`, `blocos`, `pagina`, `confianca`), enum values and CLI output are Portuguese. |
| Why doesn't it sound like the real Monotron? | It is a generic synth voice (saw → 2×SVF → delay → tanh) with hardcoded constants, not a model of the Korg circuit. See §4. |

### The decisive experiment
Tampered `components.json` (set C21, R71, VR1, C1, R3 to 999 k) and re-ran the Vult generator on the same `blocks.json`/`nets.json`:

```
monotron_delay.vult: IDENTICAL
vcf.vult:            IDENTICAL
vco.vult:            IDENTICAL
delay.vult:          IDENTICAL
```

**Component values have zero influence on the generated Monotron DSP.** The extraction stage only produces comments (`// Componentes: …`, `// Confiança: 0.8`) above fixed template text. By contrast, the RC path passes its test: changing 100 nF → 200 nF changes the coefficients (cutoff 159 → 79.6 Hz).

---

## 2. Measured pipeline results (Monotron PDF)

| Stage | Result | Verdict |
|---|---|---|
| triage / extract | runs | OK |
| components | 142 detected: R 70, C 33, Q 12, TP 6, D 2, F 2, IC 2, L 1, LED 1, VR 1, **OUTROS 12** (junk such as `AHC14`) | Partial: designators from text only; no symbol recognition |
| values | R71 = 4.7 k ✔, C21 = 3300 p ✔, VR1 = 500 K ✔; Q1 = `2SA1774` (part number, fine); **IC1 value = "SW"** ✘ | Partial |
| pins on components | **141 of 142 components have an empty `pinos` list**; only IC pins (3 on IC1) exist | Broken |
| nets | 213 nets, only **56 have any pin**, 88 pin refs total, 95 have labels, some labels are noise (`BY`, `FOR`, `DESIGNED`, `C41748`, `C81000P`) | Broken/noisy |
| repair report | 13 comps with 2 ends, 49 with 1 end, **59 with none**; but reports `total_redes: 0` and `designadores_detectados: 0` | **Bug**: validator reads wrong keys, so its own statistics are wrong |
| blocks | VCO 19, LFO 22, VCF 17, DELAY 15, AMP 16, POWER 23, OUTROS 30; confidence hardcoded 0.8 | Assignment by box labels/proximity, not topology |
| SPICE | netlists per block generated; many "sem conexões - pulando" (skipped) | Not usable as a reference yet |
| vultgen | 9 files, top-level is a static template | Template, not conversion |

Unit tests: 2 tests, both pass (`tests/test_vector_rc.py`). They only cover the RC fixture. Nothing tests the Monotron path, audio, or any pipeline stage.

---

## 3. File-by-file audit

Verdict legend: KEEP · REFACTOR · REWRITE · DELETE · MOVE.

### Root

| File | What it really does | Problems | Verdict |
|---|---|---|---|
| `app.py` (71 lines) | `http.server` on port 3000: `/`, `/workbench`, `/monotron`, `/examples/vector_rc.pdf`, POST `/convert`, `/analyze`. 10 MB upload cap, 15 s compile timeout | Binds **`0.0.0.0`** (exposed to the LAN); no content-type or `%PDF` check; uses `self.rfile.read(size)` fully in memory; temp file named `entrada.pdf` (Portuguese); runs `vultc` as subprocess per request; no CORS/CSP headers; single-threaded `HTTPServer`; only catches `ValueError`/`SubprocessError` | REFACTOR |
| `converter.py` (122) | `analyze(pdf)`. **If SHA-256 == `ce0d8d…20ae` → runs the whole `circuit2vult.py` pipeline as a subprocess** and returns `monotron_delay.vult`. Else parses `.netlist` text or calls `read_vector_rc`, builds a bilinear RC filter | **The hash shortcut lives here.** Evidence list for the Monotron is just "N candidates; e.g. R3 on page 1" (not electrical evidence). Hand-written numerics (`k = 2·48000·R·C`) are correct for RC only. Sample rate hardcoded 48000. Subprocess invocation of a script by path instead of an import | REFACTOR (remove shortcut from default path; call pipeline as a library) |
| `vector_rc.py` (108) | Geometric tracer for one isolated IEC resistor + two capacitor plates + orthogonal wires + IN/OUT/GND text | Works and is tested, but is a single-purpose special case (one cell, orthogonal only, IEC only). Hardwired to RC | KEEP as regression fixture, then **absorb** into the generic symbol/net stages |
| `index.html` (≈1.7 KB) | Basic upload form | Minimal; no preview/evidence | REWRITE (replaced by Studio UI) |
| `monotron.html` (182 KB) | Generated offline instrument; embeds PDF as base64, Vult source, compiled JS kernel, hashes, evidence | Generated artifact committed to git (diff noise). Rebuild determinism **(not verified)**. Embeds Korg's PDF (rights question). Uses deprecated `ScriptProcessorNode` | KEEP as build output; stop committing it (publish as release asset) |
| `PROJECT_MEMORY.md` | Honest roadmap; its milestone 1–7 plan is sound and consistent with this audit | States "Keep product copy in English" — repo does not comply | KEEP, update |
| `README.md` | Accurate about limits (hash, templates, no hardware validation) | Says Monotron is "converted"; should say "reference template mode" | REFACTOR |
| `package.json` / `package-lock.json` | Pins `vult@0.4.15` | `"private": true`, no license | KEEP |
| `requirements.txt` | `numpy==2.3.5`, `pdfplumber==0.11.9` | Missing test/lint deps; `validate.py`/`spice.py` expect `ngspice` binary (undeclared) | REFACTOR |
| `.gitignore` | Ignores `__pycache__`, `.venv`, `node_modules` | Missing `build/`, `out/`, `*.raw`, `.DS_Store` | REFACTOR |
| *(missing)* | — | **No LICENSE, no CI, no lint config, no CONTRIBUTING, no THIRD_PARTY** | ADD |

### `circuit2vult/` (the pipeline package)

Global problems: **not a Python package** (no `__init__.py` at top level; stages run as subprocesses via `python circuit2vult.py`); every module has its own `main()`/argparse; data exchanged as JSON files with **Portuguese keys**; `generator.py` does `sys.path.insert(0, …)` and imports siblings as top-level modules; no shared schema; no type-checked IR.

| File | What it does | Findings | Verdict |
|---|---|---|---|
| `circuit2vult.py` (443) | Orchestrator for 9 stages via subprocess; resume/`--end` support | Subprocess-per-stage hides errors, slows runs, blocks library use and incremental UI updates. Stage enum mixes numbering (docstring says 0–8, validate says 9). Output "OK" even when repair reports 59 unconnected components | REWRITE as in-process `pipeline/runner.py` with callbacks and per-stage JSON artifacts |
| `triage.py` (132) | Checks vector vs. raster, text layer | Fine idea; keep as stage 0 | KEEP/REFACTOR |
| `extract.py` (242) | pdfplumber → lines/curves/rects/text with coordinates | Solid basis. Uses pdfplumber only (no pymupdf). Curve handling to verify | KEEP/REFACTOR |
| `components.py` (408) | Designator regex + nearest value text + nearest symbol bbox; type from first letter | **No symbol recognition**; type inferred from letter. 12 junk "OUTROS" (e.g., `AHC14`). IC value "SW" is wrong. `pinos` empty for non-ICs → root cause of the broken connectivity. `associar_simbolo` picks a bbox, not terminals | REWRITE core: symbol library with pin positions |
| `nets.py` (505) | Union-find over line segments, junction dots, net labels, pin snapping (`SNAP_TOL`) | Right design. Fails because components have no pins; label detection takes arbitrary text as net names (`BY`, `FOR`, `DESIGNED`). No handling of crossings-without-dot beyond heuristic | REFACTOR |
| `repair.py` (455) | Validation rules + "auto repair" + confidence | **Reads wrong JSON keys** (`total_redes: 0`, `designadores_detectados: 0` while 213 nets/142 designators exist) → statistics and confidence are unreliable. "auto_reparar" is shallow | REFACTOR (fix keys, add tests) |
| `blocks.py` (372) | Detects box labels (VCO/LFO/VCF/DELAY/AMP/POWER) and assigns components by proximity/connectivity | **Not topology recognition**; relies on printed labels in the Korg PDF. Confidence hardcoded 0.8 for every block. Will not generalize to other PDFs | REWRITE as topology matchers; keep label-based as a hint |
| `spice.py` (540) | Builds ngspice netlist per block; runs ngspice | Skips unconnected components silently (warnings only). Pin mapping for ICs partially hardcoded. Valuable as the future *reference simulator* | KEEP/REFACTOR |
| `validate.py` (443) | Compares SPICE vs. Vult (DC/AC/transient), binary `.raw` parser | Requires `ngspice` and `vultc` on PATH; the generated Vult is a template so this comparison cannot currently pass meaningfully **(not run)** | KEEP, make it the fidelity gate |
| `vultgen/__init__.py` | Re-exports classes | Docstring claims three strategies; only templates are active | KEEP |
| `vultgen/generator.py` (≈260) | Maps block type → template via `block_strategies`; `LINEAR` → MNA is `NOT YET IMPLEMENTED`; `OUTROS` skipped; **`_generate_main` appends the static top-level string from `templates.py`** | This is where "conversion" becomes copy-paste: block code is a header comment + template; the top-level is fixed. Component values are never used | REWRITE |
| `vultgen/templates.py` (≈300) | Hand-written Vult for VCO, LFO, MS-20-style VCF (2 cascaded TPT SVF), PT2399 delay, TPA6111 amp, bias, top-level instrument | See §4: hardcoded 55 Hz base, 12–136 kHz clock, Q 0.5–20, 20 Hz–20 kHz, LFO 0.1–30 Hz, mix/resonance fixed; VCO builds pulse and returns only saw; `mem x = expr` semantics must be checked in Vult (each `mem` with initializer evaluated once?) **(not verified)**; comments mix PT/EN | REFACTOR into parametrized Jinja templates fed by extracted values |
| `vultgen/linear.py` (≈400) | MNA + trapezoidal discretization, builders for R/C/V/I/E/G + ideal op-amp; examples (RC, Sallen-Key) | **The most valuable code for the PoC**, but never invoked by the converter; not tested | KEEP, wire in, test against analytic responses |
| `vultgen/nonlinear.py` (≈280) | JFET VCR, diode (tanh), op-amp saturation, soft clip generators | Claims "calibrated against SPICE" — no evidence in repo | KEEP, add calibration tests |

### `web/`

| File | Findings | Verdict |
|---|---|---|
| `lab.html.in` (308) | Instrument UI template with `@@TOKEN@@` placeholders. Contains a collapsed **Vult source viewer**, hashes, evidence. Audio via **`ScriptProcessorNode`** (deprecated, main-thread, glitch-prone). Knob maps: rate/int/cutoff/time ×5, feedback ×4.85, `vco_pwm` 2.5 fixed, **resonance fixed 1**, **mix fixed 2.5**. Ribbon sets `pitch` (CV). Pre-allocation OK | REFACTOR: AudioWorklet, expose all parameters, add provenance + code drawer |
| `player-entry.vult` | Default arguments to `monotron_delay_do(2.0,2.5,0.0,…)` | KEEP |
| `workbench.html` (68) | RC workbench: shows evidence, downloads Vult, plays compiled filter | Good seed for Studio UI | REFACTOR |

### `scripts/` and `tests/`

| File | Findings | Verdict |
|---|---|---|
| `scripts/build_lab.py` (48) | Calls `converter.analyze()` on the bundled PDF (→ **hash shortcut → template**), strips comments, appends `player-entry.vult`, runs `vultc -jscode`, replaces tokens. Output includes hash of the PDF as if the Vult derived from it | Reproducibility is likely good (no timestamps) **(not verified)**; semantic claim is misleading → label "REFERENCE TEMPLATE" |
| `tests/test_vector_rc.py` (31) | 2 tests, RC capacitance change and open wire | Good style (mutation of the PDF). **Pattern to replicate for every circuit.** | KEEP |
| *(missing tests)* | — | No tests for components/nets/blocks/vultgen/validate/audio/app | ADD |

---

## 4. Why the Monotron doesn't sound like the real one (code-level causes)

Verified in `templates.py` and `lab.html.in`:

1. **VCO**: naive phase accumulator; returns `saw_out` only (pulse/tri computed and discarded); `freq_base = 55.0` hardcoded; no band-limiting → audible aliasing. Real VCO shape/law not derived from the schematic.
2. **VCF**: two cascaded identical TPT state-variable sections with `q` mapped 0.5–20 exponentially; this is a generic 4-pole-ish response, not the Korg-35 style topology with its characteristic feedback and nonlinearity. Resonance is **fixed** by the UI (value 1 → low Q), so the filter never "screams" like the real one. `drive` is hardcoded 0 at the call site, so the tanh pre-saturation is inactive.
3. **LFO**: range 0.1–30 Hz and depth law invented; "INT." is applied as pitch modulation (`pitch_cv + modulation*depth/5`) while the filter modulation input is wired to `0.0` (the call passes `lfo_mod = 0.0`). The real unit's routing was not derived from the PDF.
4. **Delay**: clean linear-interpolated buffer; delay time maps linearly from a 12–136 kHz clock formula, `mix` is fixed; no feedback filtering/saturation, no clock noise; changing time jumps the read pointer (zipper/pitch artifacts). Feedback `*4.85` mapping is arbitrary.
5. **Output**: `tanh(audio*2*vol)` — no coupling filter, no calibration.
6. **Engine**: `ScriptProcessorNode` at a fixed 48 kHz context; any dropout is audible; no oversampling around nonlinear stages.
7. **No measurements**: no reference recordings, no SPICE comparison in the build, no acceptance thresholds.

Conclusion: the instrument is a competent *generic synth voice* styled like the Monotron, not a model of it.

---

## 5. What already works and should be preserved

- RC conversion end-to-end with a mutation-style test (`converter.py`, `vector_rc.py`, `tests/`).
- Reproducible-by-script lab build and pinned compiler (`package.json`).
- Honest README/PROJECT_MEMORY caveats and a sensible 7-step plan.
- Extraction primitives (`extract.py`, `triage.py`) and the union-find net builder design (`nets.py`).
- `vultgen/linear.py` MNA + trapezoidal machinery — the right engine for "values in → coefficients out".
- SPICE netlist generation (`spice.py`) as an independent reference path.

---

## 6. Prioritized improvement list (replaces earlier phase ordering where it conflicts)

**P0 — Make claims honest and the project safe (1 day)**
1. Add a visible banner in CLI/UI/`monotron.html`: "REFERENCE TEMPLATE — not derived from the PDF" whenever the hash shortcut or a template constant is used.
2. Bind server to `127.0.0.1`; validate `%PDF` header; reject non-PDF; add size/page limits (already 10 MB/20 pages) and CSP headers.
3. Add LICENSE, CI (ruff, mypy-lite, unittest/pytest, deterministic build check), `.gitignore` entries.
4. Add a **sensitivity test** to CI: tampering component values must change the generated Vult for any block marked "converted". Today this test would fail for the Monotron — that is the point.

**P1 — English-only (1–2 days)**
5. Translate identifiers, JSON keys (`designador→designator`, `componentes→components`, `blocos→blocks`, `pagina→page`, `confianca→confidence`, `redes→nets`, `pinos→pins`, `valor→value`, `tipo→type`, `nome→name`), enums, CLI messages, docstrings, comments, and test names. Provide a one-time migration map and a JSON schema versioned `1.0`.

**P2 — Fix the extraction core (3–5 days)** *(this is what unlocks everything)*
6. Replace letter-based typing with a **symbol library** (resistor IEC/ANSI, capacitor, polarized cap, inductor, diode/LED, BJT NPN/PNP, JFET, op-amp, IC rectangle with pin numbers, pot/trimpot, GND/VCC, jack) with declared pin offsets and 4 rotations ±mirror.
7. Populate `pins` for every component; connect to nets; target: **≥ 90 % of components with all terminals connected** (today 13/142 ≈ 9 %).
8. Filter junk designators (`AHC14`) and net labels (`BY`, `FOR`, `DESIGNED`); fix wrong IC value (`SW`).
9. Fix `repair.py` key bugs; add a regression test that statistics match the JSON.
10. **Ground truth**: hand-annotate a region (R71/C21, then the VCF, then the full sheet) in `tests/ground_truth/*.json`; report precision/recall per stage (PROJECT_MEMORY milestone 1).

**P3 — Make Monotron values matter (3–5 days)**
11. Convert templates to parametrized form: every constant must be either derived (formula + component IDs) or listed as an explicit `TEMPLATE_CONSTANT` with justification. Start with: VCF cutoff range from R/C/pot values; delay time range from PT2399 clock resistor; LFO rate range from its R/C; output gain from feedback resistors.
12. Wire `vultgen/linear.py` into the generator for linear sub-networks (coupling filters, bias, RC networks, op-amp stages); verify vs. SPICE and analytic responses (milestone 4).
13. Replace top-level static string with a generator that assembles block calls from the block graph.

**P4 — Fidelity (parallel, 5+ days)**
14. Identify the real VCO/VCF/delay topology in the schematic (ground-truth first). Implement ZDF/TPT with the real feedback structure, saturation, resonance law and cutoff law; band-limit oscillators; add feedback filtering and fractional smoothing to the delay; fix routing of LFO to pitch/cutoff per schematic; expose resonance and mix controls (or fix them to the schematic's value with a derivation).
15. Offline render + metrics harness (fundamental error, cutoff vs. knob, resonance peak, harmonic profile, delay decay) against SPICE and, if available, hardware recordings.
16. Move audio to `AudioWorklet`; oversample nonlinear stages.

**P5 — Visibility and distribution (parallel with P3)**
17. Provenance panel and code drawer (see `PLANO_CODEX_pdf_to_dsp.md` Phase 4 and `AUDIT_AND_GAP_ANALYSIS.md` Tasks 4.3–4.4): PDF overlay ↔ block graph ↔ Vult with tags `FROM_CIRCUIT | FROM_TEMPLATE_CONSTANT | FROM_PANEL`.
18. In-process pipeline runner with streaming stage artifacts (needed by the UI); remove subprocess-per-stage.
19. Do not commit generated `monotron.html`; publish as a release artifact. Resolve embedding the Korg PDF.
20. Package: PyInstaller `.exe` (bundles Python + `vultc`), then a static HTML build.

---

## 7. Proof-of-concept gap list (what is still missing)

| Needed evidence | Today |
|---|---|
| An unseen PDF (hash unknown) converts and plays | Only RC cells |
| Monotron PDF converts with the hash shortcut disabled | Not possible (values ignored; pins missing) |
| Every DSP parameter traceable to a component | None for Monotron |
| Extraction precision/recall vs. human annotation | No ground truth exists |
| Block recognition by topology | By printed box labels only |
| Objective audio comparison (SPICE and/or hardware) | None; `validate.py` exists but is not meaningful yet |
| CI + audio regression tests | None |
| Visual backend (overlay, graph, code ↔ schematic) | Collapsed source viewer only |
| Non-developer distributable with PDF upload | Needs Python + Node |

Smallest credible milestone to demonstrate the concept: **"Cascade of two RC stages + a Sallen-Key low-pass converted from unseen PDFs, with the sensitivity test, SPICE comparison within 1 dB, and a Studio view showing PDF ↔ code,"** followed by the **VCF block of the Monotron** (not the whole instrument) derived from the PDF with the same evidence. Whole-instrument fidelity comes after that.

---

## 8. Open items I could not verify here

- `npm ci` / `vultc` compilation and whether `monotron.html` rebuilds byte-for-byte.
- Browser behavior: actual audio levels, ScriptProcessor glitches, Vult `mem x = expr` initialization semantics.
- `ngspice` availability and whether `spice.py`/`validate.py` run end-to-end.
- Correct topology of the Monotron VCF/delay (requires reading the schematic closely with the maintainer).
