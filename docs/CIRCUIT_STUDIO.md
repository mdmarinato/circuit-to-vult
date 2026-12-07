# Circuit Studio integration

Open `/studio` on the development server. The imported standalone page includes a live node and current diagram, scope, component sliders, probe selection, equations and four examples. With the server running, PDF upload posts to `/studio/netlist`. The Python analyzer returns normalized designators, nets and SI values from supported RC inputs. This endpoint requires no Vult compiler. The Studio renders and executes that netlist with its own JavaScript linear solver.

The standalone file accepts pasted and uploaded text offline. Its PDF.js path requires network access and a selectable netlist block. The hosted Studio uses this path as a fallback for text netlists outside the Python RC subset. It retains the current circuit when a new input fails to parse or solve.

## Evidence and open work

- HTTP verification uses the bundled cascade and checks all five component values. Chromium headless loaded all four presets and imported the cascade PDF through the backend. The canvas-independent solver produced finite nonzero samples, and invalid input left the cascade loaded.
- The existing 16 ngspice cases qualify compiled Vult through a separate runner. A direct cross-check of the Studio JavaScript solver against those reference decks is pending. Listening quality, visual review and the PDF.js fallback remain unverified.
- The Studio equation view describes the JavaScript solver. Integrate extracted pin geometry, source ranges and compiled Vult with the existing workbench coverage so the diagram can lead back to the original drawing and generated code.
- Replace ScriptProcessorNode with AudioWorklet, qualify controls and solver behavior across sample rates, and add explicit coverage for singular circuits, clipping, nonlinear devices and the generic Sallen–Key PDF path.

## External reference candidate

The [vc-LFO folder](https://github.com/tkilla64/eurorack/tree/main/vc-lfo) provides a [schematic](https://github.com/tkilla64/eurorack/blob/main/vc-lfo/vc-LFO-schematic.pdf), a [KiCad BOM in HTML](https://github.com/tkilla64/eurorack/blob/main/vc-lfo/vc-LFO.html), and published controls and operating range. The repository declares MIT. Keep upstream attribution with any future vendored material.

The one-page PDF was printed by Microsoft Print to PDF. No selectable schematic text was recovered by pdftotext. The current Studio endpoint returned HTTP 422 for an unsupported vector path. The evaluated PDF SHA-256 is `43bddd086dd4afeefbdfbf0746540b61517cc970bbc865a6624411d9cd0066b8`. The BOM can check reference designators, values and part types independently. Its rows do not contain pin-to-net assignments. Pin topology needs an original KiCad schematic/netlist or an independently reviewed manual annotation.

The complete LFO uses TL074 op-amps, switching diodes, BJTs and a MOSFET. Use it as a held-out extraction and parts-accounting case. With independently verified nodes, choose a bounded stage and compare it to SPICE first. Full conversion requires nonlinear oscillator behavior, range switching and reset qualification, including the published 0.009–20 Hz operating range. The held-out RC cascade and Sallen–Key remain the initial proof-of-concept gates.

### vc-LFO inventory baseline

The normalized BOM fixture expands the 80 designators from the KiCad HTML introduced in upstream revision `4bc1c4b7492940b31f7f33bfdabf2f0e5fa35423`. It includes the source hashes and upstream MIT notice. Value comparison ignores case and whitespace. Unit equivalence, symbol geometry and pin connectivity require separate checks.

```sh
python circuit2vult/circuit2vult.py /path/to/vc-LFO-schematic.pdf --out build/vc-lfo --end components
python scripts/compare_component_inventory.py tests/corpus/vc_lfo/bom.json build/vc-lfo/components.json
```

The legacy run found 11,501 lines, 111 curves, one rectangle and zero selectable words. It detected 0 of 80 BOM designators, giving 0% recall and undefined precision. A separate grayscale render at 300 dpi with Tesseract sparse text mode (`--psm 11`) yielded 58 distinct exact BOM designator tokens of 80 (72.5%). That is raw token coverage. No nearby values, symbol ownership or pins were verified in the OCR experiment. Use geometric review before treating OCR tokens as component assignments.

### Spatial coverage audit for both schematics

`scripts/audit_pdf_labels.py` ties the reference inventory to the PDF hash and records label candidates with page, top-left PDF bounding box and OCR confidence where available. It reports missing, unexpected and repeated candidates per method. The BOM covers the vc-LFO parts inventory. The Korg reference covers only the annotated R71/C21/R73 region.

```sh
python scripts/audit_pdf_labels.py /path/to/vc-LFO-schematic.pdf tests/corpus/vc_lfo/bom.json --ocr-dpi 300
python scripts/audit_pdf_labels.py examples/monotron_DELAY_sch.pdf tests/corpus/monotron/r71_c21.json --ocr-dpi 300
```

OCR requires Poppler and Tesseract (observed with Tesseract 5.5.0). Omit the DPI option for native PDF text only.

| Report scope | Native exact labels | OCR exact labels | Additional OCR evidence |
| --- | --- | --- | --- |
| vc-LFO BOM | 0/80 | 56/80 | Six unexpected candidate strings, two repeated designators |
| Korg crop | 3/3 | 3/3 | No unexpected or repeated candidate strings in the crop |

The spatial report requires an entire OCR word to match the designator grammar. The earlier plain-text experiment also counted matches inside tokens with adjacent punctuation, giving 58 matches. Keep both measurements tied to their tokenization rules.

A full extraction pass requires an independently reviewed whole-sheet reference. Verify symbol identity, value and unit per designator, ordered terminals, and exact net membership including rails and off-sheet links. Resolve ambiguities and check opens and shorts before claiming completion. For the Korg crop, the separate topology regression already verifies the annotated local connections and tests interrupted wires and junction dots. Full-sheet coverage remains unverified for both circuits.

### Multi-resolution OCR

Repeat `--ocr-dpi` to compare passes and combine designator coverage. The aggregate keeps the methods that observed each candidate. Bounding boxes and confidence remain in each method's record so a reviewer can distinguish repeated readings from distinct labels.

```sh
python scripts/audit_pdf_labels.py /path/to/vc-LFO-schematic.pdf tests/corpus/vc_lfo/bom.json --ocr-dpi 150 --ocr-dpi 300 --ocr-dpi 600
```

| vc-LFO method | BOM designators found | Unexpected candidate strings |
| --- | ---: | ---: |
| 150 dpi | 24 | 13 |
| 300 dpi | 56 | 6 |
| 600 dpi | 59 | 4 |
| Combined | 66 | 17 |

The 600 dpi pass gives the best single-pass coverage here. The merged report finds seven further designators at the cost of thirteen additional unexpected strings. Review the 14 missing designators by region, including U1, U2 and SW1, and verify the positions and associated values of the recognized labels before using them for topology.

### Review candidate values near designators

Add `--nearby-values` to either spatial audit command. For each reference designator found, the report lists up to five words within 18 PDF points ranked by distance between bounding box edges. Each alternative includes its location and OCR confidence where available. The known value is used only to score the resulting list. Comparison ignores whitespace and case and does not combine adjacent words or normalize units.

| Reference and text source | Labels found | Reference value ranked first | Reference value among first five |
| --- | ---: | ---: | ---: |
| vc-LFO, 600 dpi OCR | 59 | 43 | 51 |
| Korg annotated crop, native text | 3 | 2 | 3 |

A designator is counted once per metric, including if any occurrence qualifies when OCR repeats it. These are candidate-ranking metrics. Nearby words can belong to adjacent components, so automatic assignment remains pending until symbol geometry and independent value fixtures support a reliable match.

### Paired KiCad and PDF fixture

The loaded cascade has a [KiCad schematic](../tests/corpus/rc/loaded_cascade.kicad_sch), a [vector PDF](../tests/corpus/rc/loaded_cascade.pdf) drawn independently with the same circuit, and an [independent SPICE deck](../tests/corpus/rc/loaded_cascade.cir). The normal verification gate compares the PDF graph against the versioned KiCad XML export before evaluating the compiled response. For a fresh export:

```sh
kicad-cli sch export netlist --format kicadxml -o /tmp/cascade.xml tests/corpus/rc/loaded_cascade.kicad_sch
python scripts/verify_rc_spice.py --kicad-netlist /tmp/cascade.xml
```

The fresh export must match the versioned numbered pin assignments. The PDF comparison checks both nets on each resistor or capacitor as an unordered pair, along with the value and ports. The report ties the PDF and schematic hashes to the KiCad pin map and the solver operations for each component. With KiCad 9.0.2, all five components and four nets matched. The compiled 48 kHz model reached 1.78 mV peak step error and stayed within 0.01 dB and 0.1° over all 37 AC points.

[KiCad Schematic API](https://github.com/circuit-synth/kicad-sch-api) and [SynthSpec](https://github.com/absmach/synth) remain candidates for generating additional fixtures. This fixture uses KiCad CLI for the reference and the existing ngspice runner for electrical checks.

[Noaidi at the reviewed revision](https://github.com/Thorwegian/noaidi-fpga-synth-kicad/tree/5447b36d2cb477dd8188e8ab7c9528481470cb36) uses SKiDL source in `circuit/` and compares its generated netlist with the KiCad PCB. Its PCB, code and netlist strategy are suitable for a later pin-to-pad comparison. The reviewed tree supplies no matching board-level schematic PDF and `.kicad_sch` pair. The FPGA gateware supplies the oscillator and signal-processing behavior, so the board connectivity alone cannot serve as a reference for synthesized audio.
