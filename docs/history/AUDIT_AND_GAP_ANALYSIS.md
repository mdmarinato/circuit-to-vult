# circuit2vult — Audit, Gap Analysis and Proof-of-Concept Requirements

> Companion to `PLANO_CODEX_pdf_to_dsp.md` (translate that plan to English as part of Task 0.2 below).
> **Project language policy: everything is English** — code, comments, identifiers, UI strings, docs, commit messages, test names, error messages. (Optional i18n layer for the UI may come later; the source of truth is English.)

## 0. How to read this document (important)

This document has two parts:

- **Part A — Verified facts**: what could be confirmed from the public repository landing page (README, file listing) and from the maintainer's screenshot of the running `monotron.html`.
- **Part B — Audit protocol for Codex**: Codex has the full repository checked out. It must perform the **file-by-file audit** itself, following the template below, and commit the result as `docs/AUDIT.md`. Anything in Part A marked *(to verify)* is a hypothesis that Codex must confirm or refute by reading the code.

> Limitation: the individual source files (`converter.py`, `circuit2vult/*`, `web/*`, `scripts/build_lab.py`, `tests/*`, `PROJECT_MEMORY.md`) could **not** be read when this document was written. No claim below about their internal quality is a fact until Codex verifies it.

---

# PART A — Verified facts and honest assessment

## A1. Repository inventory (from the file listing)

| Path | Declared purpose (README) |
|---|---|
| `app.py` | Development server (port 3000): `/`, `/monotron`, `/workbench` |
| `converter.py` | PDF → Vult conversion entry |
| `vector_rc.py` | Vector drawing reader for a single-cell first-order RC filter |
| `index.html` | Upload UI |
| `monotron.html` | Generated offline instrument ("cyBORG Delay monotrem") |
| `circuit2vult/` | Extraction, connectivity, block classification, DSP generation |
| `web/` | Editable lab interface + Vult compiler entry point |
| `scripts/build_lab.py` | Rebuilds `monotron.html` using `vultc -jscode` |
| `tests/` | Tests (content unknown) |
| `examples/` | `monotron_DELAY_sch.pdf`, `vector_rc.pdf` (+ a cascade test PDF mentioned in the Codex chat) |
| `PROJECT_MEMORY.md` | Project memory, activation guide, roadmap |
| `package.json`, `package-lock.json`, `requirements.txt` | Node (pinned `vultc`) and Python deps |
| `.gitignore`, `README.md` | — |

Repository state: 7 commits, no releases, no CI visible, no stars/forks.

## A2. What the README itself admits (and what it means for the proof of concept)

1. **"The converter accepts the bundled reference schematic by its SHA-256 digest."**
   → The Monotron path is **recognition of a known file**, not general reading. The PDF is not the source of the DSP; a pre-written template is.
2. **"The reference DSP uses behavioral templates."**
   → The Monotron DSP is a *hand-written musical imitation* parameterized by panel controls, not a simulation derived from the schematic's component values.
3. **"Agreement with measurements from a physical Monotron Delay has yet to be established."**
   → There is zero evidence the sound matches the real device. The maintainer's perception (screenshot session: "doesn't sound like the real one") is consistent with this.
4. **General PDFs: only first-order RC low-pass/high-pass**, from a text netlist or a *single-cell* vector drawing.
   → The "upload any circuit PDF" promise is currently true only for a toy case.
5. **Codex's own status note (screenshot):** "The Monotron complete still depends on modeling the analog stages and comparison with hardware." and the next milestone is identifying the three terminals of the potentiometer in the PDF and validating its control under load.
   → Agrees with items 1–3. The project is at "RC filter works end-to-end; Monotron is a showcase".

## A3. The maintainer's three concerns, answered

### Concern 1 — "The Monotron doesn't sound like the real one"
Expected, given A2. Likely causes *(to verify in the DSP code and fix in order of audible impact)*:

| # | Probable cause | Why it matters | Fix |
|---|---|---|---|
| 1 | **Naive (aliasing) sawtooth/square/triangle** | Digital aliasing is the most recognizable "cheap" sound; the real VCO is analog and band-limited by circuit | PolyBLEP/BLAMP or oversample ×4–8 + decimate; model the VCO's actual waveshape (the real saw is a shaped RC ramp, not an ideal ramp) |
| 2 | **Filter is generic, not the Monotron's** | The Monotron's character is its 2-pole resonant low-pass with feedback and its nonlinearity | Identify the real filter topology from the schematic (Korg "35"-style / MS-20-style structures use a Sallen-Key/OTA-like core with feedback). Model with zero-delay-feedback (ZDF/TPT) integrators + `tanh`-type saturation at the feedback/transistor-pair. **Confirm topology from the PDF first, do not assume** |
| 3 | **Resonance/cutoff mapping wrong** | Pot taper, control voltage → frequency law (exponential vs. linear) define "feel" | Derive from the schematic: pot values, taper, resistor network → CV; fit f(c) against measurements |
| 4 | **Delay is a clean digital delay** | Real analog-style delay darkens each repeat (filter in feedback), adds noise, clock whine, time-modulation artifacts, and saturates when feedback is high | Add LP filter + soft clip in feedback loop, optional BBD/echo-chip behavior, interpolated fractional delay, delay-time smoothing (pitch-shifts when turned) |
| 5 | **LFO routing/shape** | In the real unit the LFO modulates pitch and/or filter cutoff depending on the switch; depth law matters | Reproduce routing exactly from the schematic and manual; verify with measured depth |
| 6 | **Ribbon → pitch law** | Real ribbon is a resistive divider into the VCO CV; glide, range and non-linearity are part of the feel | Model divider + slew/lag; calibrate range against the real instrument |
| 7 | **Output stage / levels** | Coupling HP, amp saturation, headroom | Model the output HP and soft clipping; calibrate loudness to the real device |
| 8 | **Fixed 48 kHz without anti-aliasing of nonlinearities** | Nonlinear stages alias | Oversample nonlinear blocks |
| 9 | **No measurement-based calibration** | Without reference data, "sounds right" is subjective | Section A4 |

### Concern 2 — "I don't know if it's really pulling from the circuit"
Today, for the Monotron: **no, not in the sense you want** (hash match + template). The product must **prove provenance on screen**. Required feature: the **Provenance Panel** (see Part C, Task 4.3): every DSP parameter and every line of generated Vult shows a tag:

- `FROM_CIRCUIT` — computed from components/values extracted from the PDF (with the formula and the component IDs shown)
- `FROM_PANEL` — user control
- `FROM_TEMPLATE_CONSTANT` — hardcoded in a template (listed with a justification)
- `MANUAL_OVERRIDE` — edited by the user

The project is only considered a "converter" when `FROM_TEMPLATE_CONSTANT` is a small, documented minority and the hash shortcut is gone from the default path.

### Concern 3 — "I don't have visualization of the code"
Confirmed from the screenshot: the instrument page shows the panel and keyboard only. The README says a "Signal lab" section exists (reference PDF, compiler input, SHA-256s), but the generated Vult is not presented next to the schematic with traceability. Required: the **Pipeline Studio** UI from the main plan (PDF overlay ↔ block diagram ↔ Vult source, click-through in both directions, plus compiled JS/C++ tabs).

## A4. What is missing to *prove the concept* (minimum credible evidence)

The concept is "a schematic PDF becomes working digital audio code that behaves like the circuit". To prove it, **all** of the following must be true and demonstrable:

| ID | Evidence | Status |
|---|---|---|
| P1 | Upload a PDF the system has never seen (hash-unknown) and obtain a working DSP | ❌ only RC toy cases |
| P2 | Monotron PDF processed **without** the hash shortcut yields the same block structure | ❌ |
| P3 | Every DSP parameter traceable to PDF components (Provenance Panel) | ❌ |
| P4 | Extraction accuracy measured against a human-made ground-truth netlist (precision/recall per component type) | ❌ |
| P5 | Block recognition by topology (not by file identity) | ❌ (RC only) |
| P6 | **Objective** audio comparison with the real device or a trusted circuit simulation (SPICE) | ❌ |
| P7 | Reproducible build + CI + golden audio tests | ❌ none visible |
| P8 | Visual backend (overlay, graph, code) | ❌ |
| P9 | Offline distributable (HTML/exe) that a non-developer can run | ⚠️ `monotron.html` yes; converter needs Python+Node |

### The fidelity strategy (how to get to "sounds like the real one" with evidence)

Do **not** rely on ears alone. Build a three-reference loop:

1. **Ground-truth netlist** of the Monotron Delay (human-verified from the PDF) → `tests/ground_truth/monotron_delay.json`.
2. **SPICE reference**: build an ngspice (or LTspice-exported) netlist of each stage (VCO, LFO, filter, delay, output) from that ground truth. Render reference audio/frequency responses offline. (Delay chip internals may need a behavioral source; document the approximation.)
3. **Hardware reference (best)**: the maintainer records the real Monotron Delay (line-in, 48 kHz/24-bit) with a fixed protocol (see Task 5.4): sweep cutoff at fixed pitch, sweep ribbon, LFO rate/depth extremes, delay time/feedback extremes, impulse-like gate. Store under `tests/reference_audio/` (only if rights allow; otherwise keep local and commit only extracted features).
4. **A/B tool in the UI**: load the reference WAV, play it against the model with level-matching, show overlay spectra, spectrogram, and metrics: fundamental error (cents), spectral centroid, harmonic amplitude profile (H1–H10), filter −3 dB point and resonance peak vs. knob position, delay repeat decay and spectral tilt per repeat, THD vs. level.
5. **Acceptance thresholds** (initial, to be tuned): fundamental ≤ 5 cents over the ribbon range; cutoff curve within ±10% across knob positions; harmonic profile within ±3 dB for H1–H8; delay repeat decay within ±1.5 dB per repeat.

---

# PART B — Mandatory file-by-file audit protocol (Codex)

Create `docs/AUDIT.md`. For **every tracked file** (`git ls-files`), one entry using this template. No file may be skipped. Generated/vendored files (`package-lock.json`, `monotron.html`) get a shortened entry but must record how they are generated and whether they are reproducible byte-for-byte.

```
### <path>
- Purpose (1–2 lines, as actually implemented):
- Public API / entry points:
- Size (LOC) and complexity hot spots:
- Inputs → Outputs (types, formats):
- Hardcoded assumptions / magic numbers / template constants (list each, with line refs):
- Hash- or filename-based special-casing (yes/no, where):
- Language/localization status (non-English identifiers, comments, strings — list):
- Error handling and failure modes (silent fallbacks? swallowed exceptions?):
- Tests covering it (file::test names) and coverage gaps:
- Security notes (file upload handling, path traversal, size limits, untrusted PDF parsing, `eval`/exec, subprocess calls):
- Dependencies and licenses:
- Verdict: KEEP | REFACTOR | REWRITE | DELETE | MOVE   — with the reason
- Concrete improvements (checklist, each testable):
```

### B1. Repository-wide checks (record results in `docs/AUDIT.md` §Global)

1. **Language sweep:** list every non-English identifier, comment, UI string, docstring, filename, commit message convention, and doc. Produce the translation checklist (see Task 0.3).
2. **Shortcut inventory:** grep for the Monotron SHA-256, `monotron`, filenames, and any `if hash ==` / `if name ==` logic. List every place behavior depends on file identity.
3. **Constant inventory for the Monotron model:** every numeric literal in the DSP templates, classified `FROM_CIRCUIT` / `FROM_TEMPLATE_CONSTANT` with proposed derivation from the schematic.
4. **Reproducibility:** run `scripts/build_lab.py` twice; diff `monotron.html` outputs; report nondeterminism (timestamps, ordering). Verify `vultc` is pinned and license-compatible.
5. **Architecture map:** actual module dependency graph (generate with `pydeps` or manual) → `docs/ARCHITECTURE_CURRENT.md`; identify circular imports, god modules, duplicated logic between `converter.py`, `vector_rc.py`, and `circuit2vult/`.
6. **Root clutter:** root contains `app.py`, `converter.py`, `vector_rc.py`, `index.html`, `monotron.html` — evaluate moving converter logic into `circuit2vult/` and UI into `web/`/`studio/`, leaving thin entry points.
7. **Test inventory:** list tests, what they assert, whether any test asserts *audio behavior*, whether any test runs without network and without the Monotron hash shortcut.
8. **CI/CD:** none visible → define.
9. **Security review of `app.py`:** upload size limit, content-type validation, temp file handling, path traversal, PDF parser resource limits (decompression bombs), no `shell=True`, CORS, binding to `127.0.0.1` by default, CSP headers for the served pages.
10. **Docs consistency:** README vs. reality; `PROJECT_MEMORY.md` freshness; remove claims not backed by tests.
11. **Licensing & attribution:** repository LICENSE (none visible!) — add one; third-party notices (Vult, pdf libs, fonts, any embedded assets); Korg trademark/attribution notices; rights status of embedded `monotron_DELAY_sch.pdf` (the README links the official Korg URL — evaluate whether embedding/redistributing the PDF inside `monotron.html` is acceptable; prefer a download-on-demand reference or user-supplied PDF).
12. **Branding naming:** "cyBORG Delay monotrem" vs. Korg Monotron trademarks — document the naming rationale and disclaimers.

### B2. Specific review points for files whose names imply known issues *(to verify)*

| File | Review focus |
|---|---|
| `converter.py` | Where the hash shortcut lives; replace with pipeline call; error handling for unsupported PDFs (must return structured "unsupported + why", not a generic failure) |
| `vector_rc.py` | Single-cell assumption; orthogonal-wire-only tracing; IEC-resistor-only; selectable-text value pickup — generalize into the symbol library + net builder; keep its tests as regression |
| `circuit2vult/*` | Separation of extraction vs. connectivity vs. classification vs. generation; whether blocks are matched topologically; whether IR exists as a serializable structure |
| `web/*` | Does the Vult entry point expose parameters for provenance? Is the UI i18n-ready? Is there a code/source viewer? Compiler-in-browser feasibility |
| `scripts/build_lab.py` | "Extracts the reference circuit blocks" — what exactly is extracted vs. hand-written? This answers Concern 2 definitively |
| `monotron.html` | Is the embedded Vult the *same text* as generated by the converter from the PDF? Add a build-time check that fails if they differ |
| `tests/*` | Add audio-behavior tests; add negative tests (unsupported PDFs) |

---

# PART C — Required changes (tasks Codex must add to the plan)

> These tasks **amend** the phases in `PLANO_CODEX_pdf_to_dsp.md`. Where they conflict, this document wins.

### Task 0.1 — Branch and audit
Branch `feat/pdf-pipeline-visual`. Execute Part B completely first. Commit `docs/AUDIT.md`, `docs/ARCHITECTURE_CURRENT.md`. **Stop and report** (summary of top 10 findings) before changing any behavior.

### Task 0.2 — Translate the plan
Translate `PLANO_CODEX_pdf_to_dsp.md` to `docs/ROADMAP.md` in English; keep the original out of the repo or in `docs/archive/`.

### Task 0.3 — English-only standardization
- Rename identifiers/files/strings to English; no Portuguese (or other) text in code, UI, docs, tests, commit messages.
- Add a lint check in CI: a script `scripts/check_english.py` that flags non-ASCII-heavy identifiers and a configurable list of common Portuguese words in comments/strings (best-effort heuristic; allowlist for names such as the maintainer's).
- Record in `CONTRIBUTING.md`: "English only".

### Task 0.4 — Foundation hygiene
LICENSE (maintainer to choose; Codex proposes MIT/Apache-2.0 and asks), `CONTRIBUTING.md`, `NOTICE`/`THIRD_PARTY.md`, GitHub Actions CI (Python 3.11/3.12, Node LTS, `npm ci`, lint, tests, deterministic lab build check), `ruff`, `mypy` (gradual), `pytest`, pre-commit, `.editorconfig`, `Makefile` or `justfile` with `make dev|test|build|exe`.

### Task 1.x — IR and staged pipeline
As in the main plan (Phase 1), plus: **remove the SHA-256 shortcut from the default path**. Keep it only as `--use-reference-template` for regression comparison, and make the CLI/UI print a banner whenever it is used: **"REFERENCE TEMPLATE MODE — not derived from the uploaded PDF"**.

### Task 4.3 — Provenance Panel (new, mandatory)
Every generated parameter, Vult line and control carries `provenance: {kind, source_components, formula, confidence}`. UI shows a coverage meter: "Circuit-derived: X% | Template constants: Y% | Panel: Z%". Export it in the report. A build gate fails if `FROM_TEMPLATE_CONSTANT` exceeds a configurable budget for circuits that claim "converted".

### Task 4.4 — Code visibility (new, mandatory)
Tabs: **Vult source** (with syntax highlight and block markers), **Compiled JS**, **C++ export**, **IR JSON**, **Netlist**, **Source map**. Always visible next to the schematic; the instrument page (`monotron.html`) must have a "Show circuit & code" drawer that opens the same views offline.

### Task 5.1 — DSP fidelity overhaul (Monotron PoC)
Implement in this order, each behind a toggle so A/B comparison is possible and each with an audio regression test:
1. Band-limited oscillators (PolyBLEP) / oversampling.
2. Correct VCO law and ribbon divider + lag derived from schematic values.
3. Real filter topology identified from the PDF; ZDF integrators; resonance/feedback with saturation; cutoff law from pot network.
4. LFO routing and depth law from the schematic/switch.
5. Delay: fractional interpolated line, smoothing, feedback filter, soft clip, noise floor option.
6. Output stage: coupling HP, soft clip, gain calibration.
7. Global: oversampling for nonlinear blocks; sample-rate independence (44.1/48/96 kHz tested).

### Task 5.2 — Offline analysis harness
`tools/render_offline.py` + `tools/analyze.py`: render deterministic WAVs for defined parameter grids; compute metrics from §A4; produce `reports/fidelity_<date>.html` with plots. Used by CI (synthetic tests) and by the maintainer (hardware A/B).

### Task 5.3 — SPICE cross-check
For stages that are linear or mildly nonlinear, export ngspice netlists from the IR (`--emit spice`) and compare AC response and transient with the DSP model. This also doubles as a **correctness test of the extraction** (if the extracted netlist simulates like the datasheet/real behavior, extraction is right).

### Task 5.4 — Hardware recording protocol (maintainer deliverable)
Document `docs/HARDWARE_PROTOCOL.md`: connections (headphone out → interface, level), settings grid, 10 s takes, naming convention, metadata (battery voltage, serial), and how to load them in the A/B tool.

### Task 6.x — Distribution
HTML standalone + executable as in the main plan. Additionally: converter must run without Node by embedding the compiler or shipping a prebuilt binary; document the choice in an ADR.

### Task 7.x — Generalization ladder
Maintain `docs/SUPPORTED_CIRCUITS.md` with, for each circuit: PDF source/rights, ground truth, extraction metrics, block coverage, provenance coverage, fidelity metrics, known gaps. Ladder: RC → cascade RC (already mentioned in Codex chat) → Sallen-Key → diode clipper → simple synth VCO+VCF → Monotron Delay → another pedal/synth.

---

# PART D — Definition of "Concept Proven" (go/no-go checklist)

The proof of concept is accepted only when **all** boxes are checked, with artifacts linked in `docs/POC_REPORT.md`:

- [ ] A never-before-seen PDF (not in `examples/`, hash unknown) converts and plays; extraction report shows precision/recall.
- [ ] Monotron PDF converts with the shortcut disabled; block structure matches ground truth.
- [ ] Provenance coverage ≥ agreed threshold (suggest ≥ 80% of parameters circuit-derived) and every remaining constant is justified in writing.
- [ ] UI shows PDF overlay ↔ block graph ↔ Vult with bidirectional highlighting, offline.
- [ ] Fidelity report vs. SPICE and (if available) hardware meets §A4 thresholds, or the gap is quantified honestly in the README.
- [ ] CI green with audio regression tests; builds are deterministic.
- [ ] Distributable that a non-developer can double-click.
- [ ] README states precisely what is supported and what is not; no claim exceeds the evidence.
- [ ] LICENSE, NOTICE and trademark/attribution disclaimers present; rights for bundled PDFs resolved.
- [ ] Everything in English.

---

# PART E — Open questions for the maintainer (Codex: record answers in `docs/OPEN_QUESTIONS.md`)

1. Do you have access to a physical Monotron Delay for recordings (Task 5.4)? If not, SPICE becomes the only reference and fidelity claims must say so.
2. Preferred license?
3. Is it acceptable to embed the Korg PDF in distributed builds, or should users supply it?
4. Is the product name "cyBORG Delay monotrem" final? (Trademark/branding review.)
5. Target distribution priority: Windows `.exe` first, or single HTML first?
6. Is an optional vision-model fallback for scanned PDFs acceptable (requires user-supplied API key), or must everything run fully offline?
7. Which second circuit should follow the Monotron for generalization (suggest a diode clipper or Sallen-Key because they are simple, audible and verifiable)?

---

## Suggested first message to Codex

> Read `AUDIT_AND_GAP_ANALYSIS.md` and `PLANO_CODEX_pdf_to_dsp.md`. Create branch `feat/pdf-pipeline-visual`. Execute Task 0.1 only: perform the complete file-by-file audit (Part B) and commit `docs/AUDIT.md` and `docs/ARCHITECTURE_CURRENT.md`. Do not change behavior yet. Report the top 10 findings, specifically: (1) every place the Monotron SHA-256 or filename changes behavior, (2) what `scripts/build_lab.py` extracts from the PDF versus what is hand-written, (3) the list of numeric constants in the Monotron DSP and which ones could be derived from the schematic. Then wait for my go-ahead.
