# circuit2vult

circuit2vult turns supported circuit descriptions into inspectable DSP. **Circuit2DSP** is the browser simulator and **Vult** is the first code export target.

## Quick start

Install Python 3.11 or newer, Node.js and npm, then run these commands from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

| Route | What it does |
| --- | --- |
| `/studio` | Load the [vector RC example](examples/vector_rc.pdf), a text netlist, or a PDF containing a selectable `.netlist` block. Explore node voltages, change component values and listen to the output. Select a component in the graph or **Component sources** to highlight its terminals on the uploaded vector PDF. Text netlists retain line numbers. |
| `/workbench` | Upload a PDF or text netlist, inspect the extraction evidence, listen to the compiled RC model, and use **Export Vult** to download the source. |
| `/monotron` | Play the **cyBORG Delay monotrem** reference instrument. Its Signal Lab provides the compiler input, fingerprints and the reference schematic. |

The server listens on port 3000. For local development, open `http://localhost:3000/studio` on the machine running the server. In a managed Cloud environment, use its shared browser or configured preview.

## Supported workflows

- **Vector PDFs.** The reader handles an isolated first-order low-pass or high-pass RC cell with one IEC rectangular resistor, two parallel capacitor plates, orthogonal wires drawn as lines or multi-segment paths, selectable component values, and IN and OUT labels. Ground can be specified by a GND label or by a connected three-bar or closed triangular symbol. Fixtures verify quarter-turn rotations, uniform resizing, T-junctions, crossings with and without dots, and ground symbols with connected and disconnected leads. Unknown symbols, ambiguous terminals and conflicting labels stop conversion. See [verification notes](#verification-evidence).
- **Linear netlists.** Circuit2DSP accepts resistors, two-terminal variable resistors, capacitors, inductors and ideal op-amps. Hosted PDF and netlist uploads use a shared graph with component and terminal provenance. Circuit2DSP simulates the graph in JavaScript. The Vult generator derives coefficients from the graph for first-order RC filters and fixed two-stage ladders with an optional output load at 48 kHz. It also exports fixed [series RLC](examples/series_rlc.cir) and [unity-gain Sallen-Key](examples/sallen_key.cir) low-pass circuits. Try [the loaded ladder netlist](examples/loaded_rc.cir) for a circuit with an output load. Use a `VR` designator for a variable resistance in a first-order RC model.
- **Korg schematic audit.** Upload the bundled [Monotron Delay schematic](examples/monotron_DELAY_sch.pdf) or select **Audit Korg schematic** in Circuit2DSP. The audit checks the annotated R71/C21/R73 branch and shows the pins on the source crop. The intact branch can be simulated with an ideal input and an explicit 10 kΩ test load. The synthetic open-wire case identifies the two disconnected terminals and disables branch simulation.
- **Offline playback.** Download [`monotron.html`](monotron.html) and open it in a browser. Press and slide on the ribbon to start audio. The complete instrument uses behavioral models for oscillator, modulation, filter, delay and amplifier. Its fidelity to physical hardware has yet to be measured. [Circuit2DSP HTML](web/circuit-studio.html) also runs independently with pasted netlists and text files. Its standalone PDF text reader loads PDF.js over the network.

## Verify and rebuild

```sh
python -m unittest discover -s tests -v
python scripts/check_examples.py
python scripts/check_studio.py
python scripts/build_lab.py --compiler node_modules/.bin/vultc
```

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the two second-order examples, and the isolated Korg branch. See [test requirements, test conditions and results](#circuit2dsp-verification-at-48-khz).

The lab build regenerates the tracked `monotron.html` using the locked Vult compiler. It embeds the reference PDF, exact compiler input, and generated JavaScript. Playback requires only the HTML and a browser.

## Project map

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `vector_rc.py`, `rc_ladder.py`, `second_order.py` | Vector RC recognition, wire tracing, and fixed two-stage RC, RLC, and Sallen-Key export |
| `web/circuit-studio.html`, `web/workbench.html` | Browser simulation and Vult export interfaces |
| `monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

## Resume development

Use the existing checkout. Review `git status -sb` and recent commits, follow the setup and verification commands above, and preserve work in progress. Continue with the first open experiment in the engineering roadmap. Record the tested commit, fixture, command, results and open assumptions here. Use English for interface copy and project documentation.

## Engineering roadmap

| Phase | Status | Remaining work |
| --- | --- | --- |
| 1. Reproducible development | Delivered | Maintain setup and verification commands. |
| 2. Reference lab and Vult workbench | Delivered | Keep browser playback and exports reproducible. |
| 3. Korg pin audit | Scoped delivery | Extend the verified R71/C21/R73 annotation to other stages. |
| 4. Circuit2DSP and shared graph | Delivered for supported inputs | Extend provenance as input coverage grows. |
| 5. Vector PDF recognition | In progress | Expand beyond isolated RC drawings with annotated examples. |
| 6. Graph-derived Vult | Partial delivery | Extend graph-derived export beyond the verified topologies. |
| 7. Hardware fidelity | Planned | Validate stages and compare against physical measurements. |
| 8. Packaging and native integrations | Planned | Package the service, compare JavaScript and C++, and verify a target integration. |

### External tools and research references

ngspice is the automated reference. BetterSPICE is an optional, external bench for cross-checking the same SPICE decks. Record the tool version, deck, analysis settings, frequencies, gain, phase and deviations together. The audited branch uses an ideal source, a 10 kΩ test load and C21 variants of 3300 pF and 6600 pF. Compare analog solvers at the same frequencies and use bilinear prewarping when comparing with 48 kHz Vult. BetterSPICE 1.1.0 matched ngspice on both audited variants at the five prewarped frequencies. The maximum differences were 5.94e-9 dB and 6.39e-9 degrees. The upstream project uses AGPL v3.0 with the Commons Clause. This workflow shares circuit data with an independent application. [BetterSPICE README and license](https://github.com/arwidcool/BetterSPICE/tree/e686b4e93a0a4a87e4699831ebde288489e3642a)

#### Reproduce the audited Korg comparison

Run `python scripts/spice_decks.py /tmp/circuit2vult-bench` to generate the 3300 pF and 6600 pF cases from the same audited netlist used by the automated checks. The generator requires verified pins. The two decks have the same unity AC source, wiring and 10 kΩ load, with a 20 Hz to 40 kHz sweep. Run `python scripts/check_betterspice.py --bspice /path/to/bspice` to repeat the comparison. Both imports matched all five components and reported zero warnings. The script reports V(OUT) gain and phase at each frequency and checks tolerances of 0.01 dB and 0.1 degrees. To compare against the digital model, use the discrete test frequencies and prewarping in the verification script. [Deck generator](scripts/spice_decks.py) · [BetterSPICE comparison](scripts/check_betterspice.py) · [Vult comparison](scripts/check_studio.py) · [Korg pin annotation](fixtures/monotron/r71-c21.json)

| Phase | Optional BetterSPICE checkpoint |
| --- | --- |
| 1 | Record the installed version and open a minimal SPICE deck. |
| 2 | Compare the workbench filter with a matching AC sweep. |
| 3 | Recreate the audited Korg branch using its verified pins and test load. |
| 4 | Compare net names and component values before comparing outputs. |
| 5 | Simulate a PDF-derived deck after its extracted pin graph is verified against the source. |
| 6 | Compare gain and phase for the two C21 variants and record any solver deviations. |
| 7 | Compare stage-level simulations alongside hardware measurements. Track model assumptions. |
| 8 | Include reproducible decks and optional bench results in release evidence. |

JosephsonCircuits.jl is a research reference for frequency-domain nonlinear analysis and harmonic balance, especially Josephson junction circuits. It is relevant if the project later needs periodic nonlinear operating-point analysis. The current passive audio test uses Circuit2DSP, Vult and ngspice. [JosephsonCircuits.jl](https://github.com/kpobrien/JosephsonCircuits.jl) · [Technical documentation](https://josephsoncircuits.org/stable)

#### Native KiCad and Circuit JSON

The archived tscircuit component converter exposes footprint conversion in its public entry point. Its README directs users to the maintained KiCad-to-Circuit-JSON and reverse converters. The archive is a reference for footprint geometry. Its license file says MIT, while its package manifest declares ISC. [Archived README, source and license at 96b794d](https://github.com/tscircuit/kicad-component-converter/tree/96b794de61062527b2c4bff523701bd1c9686a37) · [Forward converter](https://github.com/tscircuit/kicad-to-circuit-json) · [Reverse converter](https://github.com/tscircuit/circuit-json-to-kicad) · [Circuit JSON schema](https://github.com/tscircuit/circuit-json)

**Local evaluation.** Node 24.22.3 ran `kicad-to-circuit-json@0.0.170` in a temporary directory. It needed explicit installs of `@tscircuit/circuit-json-util@0.0.137` and `kicadts@0.0.66` to resolve missing runtime imports. Running `addFile`, `runUntilFinished` and `getOutput` on each native RC fixture returned two source components, four numbered source ports, five schematic traces and three named nets, with zero warnings. The fixture references R1 and C1 appear in schematic text. The value literals appear in `manufacturer_part_number` in these source component records. The optional check now traces the exported geometry from labels to numbered ports. All four terminals and value literals match the KiCad XML reference on both fixtures. Moving the ground lead in the high-pass source leaves R1.2 disconnected, matching the open-pin reference. [Low-pass fixture](fixtures/kicad/rc.kicad_sch) · [High-pass fixture](fixtures/kicad/high_pass.kicad_sch)

**Application to phases 4–6.** Use Circuit JSON as a second source of native schematic evidence. The current check matches component types, value literals and numbered pins. A production adapter would additionally need reliable instance references, normalized values and coverage for branching and hierarchy. Only promote an adapter that preserves these checks and the Vult output of the equivalent circuit. Native schematic evidence can also validate a PDF exported from the same source. PCB footprints can inform a later physical-design view.

Run the optional check from the repository root. It uses the upstream converter API and circuit2vult's fixture assertions. The tool packages live outside the application's dependency tree.

```sh
bench_dir="$(mktemp -d)"
npm install --ignore-scripts --prefix "$bench_dir" \
  kicad-to-circuit-json@0.0.170 @tscircuit/circuit-json-util@0.0.137 kicadts@0.0.66
node scripts/check_kicad_circuit_json.mjs "$bench_dir"
```

#### CircuitNet and scanned schematics

CircuitNet combines image segmentation and a CNN for hand-drawn symbols, then generates a JSON netlist and SVG/PNG. Its README reports 90% detection and 96.5% classification across five classes, including resistor, capacitor and inductor. These are upstream component metrics. Circuit2vult validation needs separate measurements for values, pin-to-wire connections, junctions and complete graph correctness. The upstream dataset incorporates material from circuit_recognizer. Record dataset and model provenance independently of the code's MIT license. [CircuitNet README and license at 7cbc99b](https://github.com/aaanthonyyy/CircuitNet/tree/7cbc99b976ccdfa9dccc9ad001a74acaaa5b35cb) · [Original training-data source](https://github.com/mahmut-aksakalli/circuit_recognizer)

**Application to phase 5.** Evaluate CircuitNet independently on annotated raster versions of the low-pass and high-pass RC fixtures and an open-pin control. Use candidate symbol boxes and classes as review evidence. Require verified values and pin-to-net topology before sending a graph to Vult. Track missed symbols, wrong classes, false joins and open leads independently. CircuitNet has been reviewed at the documentation level. Local model and graph results are pending.

#### SketchLogic and raster wire tracing

SketchLogic uses YOLO to detect seven digital gate classes in four orientations, then uses OpenCV preprocessing, skeletonization and contour-based wire tracing to export IRis diagrams. Its documented inputs are spacious hand-drawn logic sketches without wire crossovers. The checked-out source declares GPL-3.0. The trained release checkpoint is exercised in the detector-only benchmark below. [SketchLogic at 908a55b](https://github.com/ShahzaibAhmad05/SketchLogic/tree/908a55b76bd7ec4c2f134700c0527a7eec3a350c) · [Model inference](https://github.com/ShahzaibAhmad05/SketchLogic/blob/908a55b76bd7ec4c2f134700c0527a7eec3a350c/sketchlogic/model/inference.py) · [IRis](https://github.com/d-khalid/IRis)

**Application to phase 5.** CircuitNet remains the candidate for passive symbol detection. SketchLogic is a reference for isolating wires and associating their endpoints with detected symbols. Its gap-healing function performs morphological closing, which can join genuinely disconnected leads. Evaluate any analogous raster step on the annotated RC fixtures, including an open pin and crossings with and without junction dots. Preserve the original pixels and record inferred joins for review before exporting Vult. Keep the current vector reader as the baseline for the same electrical graph. [Image preprocessing and gap healing](https://github.com/ShahzaibAhmad05/SketchLogic/blob/908a55b76bd7ec4c2f134700c0527a7eec3a350c/sketchlogic/connector/image_handler.py) · [Wire connector](https://github.com/ShahzaibAhmad05/SketchLogic/blob/908a55b76bd7ec4c2f134700c0527a7eec3a350c/sketchlogic/connector/wiring/connector.py)

#### Mixed-signal measurement reference

Rishabh Verma's counter-type ADC demonstration documents a comparator, a four-bit counter and a binary-weighted DAC with 1 V steps. Its eSim/ngspice and Makerchip examples show how to inspect the stimulus, clock, comparator, staircase and counter output separately. The four-bit range is useful as a didactic quantization example. Its coarse steps and input-dependent conversion time make it unsuitable as the reference audio capture chain. This was a documentation review. [Reference circuit and waveforms at 5065434](https://github.com/Rishabh-zhcet/Analog-to-Digital-Converter/blob/5065434380c6ad62ca1a8fc4894db5e759eaf28c/README.md#refrence-circuit-diagram)

**Application to phase 7.** Separate capture-chain calibration from instrument tuning. First record a line-level loopback through the audio interface and check gain, clipping, noise and latency. Then record the same stimulus through the Monotron with documented knob positions, input level and sample rate. Save lossless PCM, calibrate the time and level alignment, and compare the measured gain/phase and delay echoes with the Vult render. Fit on one set of recordings and verify on separate recordings, retaining the unprocessed capture and the estimated measurement uncertainty. The verified Korg RC branch remains a software benchmark. Hardware recordings are pending.

#### Run the trained SketchLogic detector

The official v0.1.0 Windows release contains an 18 MB `SketchLogic.pt` checkpoint. The extractor verifies the GitHub release asset SHA-256 and reads the PyInstaller archive directly. The optional inference script verifies the extracted checkpoint SHA-256, checks all 28 class labels, and reports candidate boxes, gate types, orientations and confidence. Runtime weights are kept locally and retrieved from the upstream release. [Release and asset](https://github.com/ShahzaibAhmad05/SketchLogic/releases/tag/v0.1.0) · [Extractor](scripts/extract_sketchlogic_model.py) · [Inference](scripts/check_sketchlogic_model.py)

From the repository root, use an optional Python environment with PyInstaller 6.22.3 and Ultralytics 8.4.67. The benchmark ran with PyTorch 2.15.0+cpu.

```sh
curl -fL https://github.com/ShahzaibAhmad05/SketchLogic/releases/download/v0.1.0/sketchlogic.exe -o /tmp/sketchlogic.exe
python scripts/extract_sketchlogic_model.py /tmp/sketchlogic.exe /tmp/SketchLogic.pt
python scripts/build_raster_bench.py /tmp/circuit2vult-raster --dpi 144
python scripts/check_sketchlogic_model.py /tmp/SketchLogic.pt fixtures/raster/and_gate.png /tmp/circuit2vult-raster/*.png
```

On CPU, direct image inference detected the synthetic AND gate at 0° with confidence 0.867. It returned zero detections on all five 144 DPI analog fixtures at the 0.25 confidence threshold, consistent with the digital gate vocabulary on these inputs. The benchmark produces symbol proposals for review. Analog component classification and pin-level connectivity require separate evidence. [Synthetic AND fixture](fixtures/raster/and_gate.png)

#### Reproduce the raster benchmark

Run `python scripts/build_raster_bench.py /tmp/circuit2vult-raster --dpi 144` to render seven grayscale fixtures and a manifest. The low-pass and high-pass use the KiCad pin references. The open-pin case keeps R1.2 disconnected. Two synthetic crossings test the same geometry with and without a junction dot. The dotted case creates a net conflict and must block export. [Raster benchmark](scripts/build_raster_bench.py) · [KiCad pin checks](tests/test_kicad_fixture.py) · [Crossing fixtures](tests/test_vector_topology.py)

The benchmark also probes the known open lead before and after a 5×5 morphological closing, using Pillow to reproduce the operation described in SketchLogic. At 72 DPI, the blank rows in the measured strip dropped from 3 to 0. At 144 and 300 DPI they stayed at 6 and 13, respectively. This is pixel evidence of a false bridge at low resolution. Keep the original image available to review inferred joins. CircuitNet classifier weights remain unavailable in the reviewed tree and releases. SketchLogic wire tracing and IRis export remain unevaluated. [SketchLogic gap-healing source](https://github.com/ShahzaibAhmad05/SketchLogic/blob/908a55b76bd7ec4c2f134700c0527a7eec3a350c/sketchlogic/connector/image_handler.py)

#### CircuitNet component proposals on the raster fixtures

The pinned CircuitNet tree includes training data and notebooks. The detection notebook expects a saved Keras model at `/models/9000_1000_epocs_8_layers/`, and that model is absent from the reviewed tree. The project README declares MIT, but the pinned tree has no LICENSE file. The local experiment independently implements the documented morphology sequence through OpenCV and scikit-image. It uses an inverted binary mask for the grayscale fixtures and retains the upstream fixed pixel kernels and contour size threshold. The CNN, wire extraction and netlist generation remain unevaluated. [Object detection notebook at 7cbc99b](https://github.com/aaanthonyyy/CircuitNet/blob/7cbc99b976ccdfa9dccc9ad001a74acaaa5b35cb/notebooks/object_detection.ipynb) · [Local experiment](scripts/check_circuitnet_blobs.py)

| DPI | Low-pass boxes | High-pass boxes | Open-pin boxes | Crossing boxes | Junction boxes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 72 | 1 | 1 | 1 | 1 | 1 |
| 144 | 1 | 2 | 2 | 3 | 3 |
| 300 | 2 | 2 | 2 | 5 | 5 |

Each drawing contains two components. Box count alone does not verify their positions or classes. The matching counts for the open and closed high-pass fixtures illustrate why connectivity needs its own check. To repeat, install `opencv-python-headless==5.1.0.95` and `scikit-image==0.26.0` in an optional environment, generate the raster fixtures, then run `python scripts/check_circuitnet_blobs.py /tmp/circuit2vult-raster` there. The benchmark now scores proposals against manually checked KiCad symbol body boxes, excluding leads and text. The optional `--normalize-dpi` mode scales spatial parameters relative to 144 DPI. With one-to-one matches at IoU ≥ 0.5, both modes matched 0 of 6 annotated bodies at every resolution. The best individual IoU was 0.236 with fixed parameters at 300 DPI and 0.076 with scaled parameters at 72 DPI. These results are specific to body-only boxes and the three KiCad cases. The two crossing cases still report proposal counts. The optional IEC geometry detector now uses the same annotations. It identifies a rectangular body with leads or two parallel plates with a clear central gap, including by transposing the image. Use `python scripts/check_circuitnet_blobs.py /tmp/circuit2vult-raster --geometry` to repeat the evaluation.

| DPI | Correctly classified and localized bodies | Extra proposals | Lowest matched IoU |
| --- | ---: | ---: | ---: |
| 72 | 12/12 | 0 | 0.698 |
| 144 | 12/12 | 0 | 0.808 |
| 300 | 12/12 | 0 | 0.831 |

Matches require the correct component type and IoU ≥ 0.5. The six fixtures include the short-ground-lead layout, checked after tuning on the other cases. The crossings share their symbol geometry and vary junction evidence. The 36/36 result measures symbol bodies on this corpus. Connecting wires, reading values and recognizing unrelated drawings require separate validation. [Geometry detector](scripts/raster_rc_geometry.py)

#### Raster value candidates

Run `python scripts/check_raster_values.py /tmp/circuit2vult-raster` with the optional OpenCV environment and Tesseract 5.5.0. The script locates RC bodies, reads nearby crops from pixels and records the raw readings and crop coordinates. It proposes a value only when the readings yield a single unique literal with a supported suffix. This experiment covers kΩ resistor labels and m/u/n/p capacitor labels. The fixture values are used for scoring outside the reader. [Raster OCR experiment](scripts/check_raster_values.py)

| DPI | Correct values | Unresolved | Incorrect candidates |
| --- | ---: | ---: | ---: |
| 72 | 0/10 | 10 | 0 |
| 144 | 9/10 | 1 | 0 |
| 300 | 9/10 | 1 | 0 |

The counts cover five KiCad raster inputs, including the open-pin, short-lead and rotated-field variants. A second OCR pass rotates the crop above a component in both directions and accepts only complete value tokens. At 144 and 300 DPI, it recovers 22k on the separated rotated field and the nearby capacitor reads 220n. In the original low-pass fixture the rotated 10k value intersects the R1 designation in the rendered image, and the result stays unresolved. [Rotated-field schematic](fixtures/kicad/rc_rotated_fields.kicad_sch) · [PDF](fixtures/kicad/rc_rotated_fields.pdf) The two synthetic crossing inputs are available for inspection and are outside the table. Candidate values remain benchmark evidence. Before generating Vult from an image, the workflow also needs verified text association, wire endpoints and junctions.

#### PDF-assisted values and pin-level agreement

Add `--pdf-text` to `scripts/check_raster_values.py` to compare OCR candidates with the original PDF character layer. The benchmark registers the detected body back to the PDF page, reuses the same proximity and ambiguity rules as the vector reader, and records the value's source bounds. Agreement is reported separately from text-only recovery. Conflicting candidates remain unresolved. At both 144 and 300 DPI, the five KiCad cases give **10/10 values** with this mode, comprising nine agreements and one text-layer recovery of the overlapped 10k. Pixels alone give **9/10** at the same resolutions. At 72 DPI the original pixel-only result remains 0/10. [Value benchmark](scripts/check_raster_values.py) · [Shared PDF label reader](vector_rc.py)

The four connected KiCad fixtures preserve their four pin-to-net assignments and generate the same Vult as their corresponding reference circuits. The fifth fixture has an open ground pin. Its two component values are readable, but the converter rejects its incomplete topology. The rotated 22 kΩ/220 nF fixture is covered by a regression test that compares its graph pins and exact emitted source with an explicit netlist. These results measure a small RC corpus. They do not establish full-schematic or audio equivalence. [KiCad checks](tests/test_kicad_fixture.py)

Orientation-aware grouping and character bounds are documented by pdfplumber and discussed in its GitHub forum. Tesseract's quality guide covers rotation, crop segmentation and the 300 DPI recommendation. These sources support preserving original text evidence alongside OCR, especially when two visible glyphs overlap. [pdfplumber v0.11.9](https://github.com/jsvine/pdfplumber/tree/v0.11.9#extracting-text) · [Vertical text discussion](https://github.com/jsvine/pdfplumber/discussions/371) · [Word grouping discussion](https://github.com/jsvine/pdfplumber/discussions/412) · [Tesseract quality guide](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)

#### Additional schematic tools

- **CircuitSchematicImageInterpreter.** Charles R. Kelly's MIT-licensed project uses orientation-aware OCR, skeletonized Hough traces and graph extraction. The optional local wire probe reuses the same scikit-image primitive with a seeded orthogonal search and checks each proposed segment against the original pixels. A permissive physical gap allowance proposed a false join at 72 and 144 DPI. The ink check rejected those joins and retained the intact reference lead at all three resolutions. The experiment checks one known lead region. Unmarked crossings and full pin graphs need separate raster verification. Run `python scripts/check_raster_wires.py /tmp/circuit2vult-raster` in the optional raster environment. [Source and license at 343bc82](https://github.com/C-R-Kelly/CircuitSchematicImageInterpreter/tree/343bc821ad9831c26d12597dd62dfa5ce5101620) · [Paper](https://doi.org/10.1063/5.0177755) · [Local wire probe](scripts/check_raster_wires.py)
- **schematic-file-converter.** The Upverter converter is useful as a reference for separating format adapters from a shared representation. The reviewed KiCad parser targets legacy `.sch` and cache libraries, uses Python 2 constructs and marks pin connectivity as unfinished. Its approach is relevant for a future legacy-format adapter. Modern KiCad verification currently uses the native KiCad netlist and the tscircuit bench. [Upverter source at 5ef987e](https://github.com/machinaut/schematic-file-converter/tree/5ef987ed535fa5182ab5c773bc714423cac9a834) · [KiCad parser](https://github.com/machinaut/schematic-file-converter/blob/5ef987ed535fa5182ab5c773bc714423cac9a834/parser/kicad.py)

#### Genalyzer capture-chain benchmark

Analog Devices Genalyzer provides ADC-oriented spectral measurements from captured samples. Use it in Phase 7 to establish the interface loopback's noise, distortion and level before tuning the instrument. An optional command reads integer PCM WAV, selects a stable coherent tone window and reports amplitude in dBFS, THD in dBc, SNR, SINAD, SFDR, peak, DC offset and PCM rail hits. A rail hit is evidence of digital full scale. Analog overload can occur earlier. [Genalyzer source at 78315ee](https://github.com/analogdevicesinc/genalyzer/tree/78315eeba4dcfbda42215107ee8320d7ce29ca93) · [Upstream FFT example](https://github.com/analogdevicesinc/genalyzer/blob/78315eeba4dcfbda42215107ee8320d7ce29ca93/bindings/python/examples/real_analysis.py) · [Capture benchmark](scripts/check_audio_capture.py)

The default capture backend is circuit2vult code with NumPy. It uses the coherent fundamental, harmonics two through five, residual noise and the largest non-DC spur from a one-sided FFT. The code is tracked locally and runs offline. For an independent comparison, install `genalyzer==0.1.7` and `genalyzer-fftw==0.1.7` in a separate Python environment with NumPy and pass `--backend genalyzer`. The FFTW-enabled runtime stays in the optional benchmark. See upstream for GPL-v2 and ADI BSD licensing options. Record a 1 kHz tone at 48 kHz and select 48000 frames after transients settle. A rectangular FFT assumes the actual tone is coherent in the selected window. Use synchronized audio clocks where possible and verify coherence before interpreting noise or distortion. [Licensing and package setup](https://github.com/analogdevicesinc/genalyzer#licenses)

```sh
python scripts/check_audio_capture.py loopback.wav --tone 1000 --frames 48000 --start 48000
```

The synthetic verification encoded a 0.5-FS peak fundamental plus a 0.005-FS second harmonic at 48 kHz in each of 16-, 24- and 32-bit PCM. All three measured approximately −6.021 dBFS, −40 dBc THD and 40 dB SINAD, within 0.002 dB of the expected values, with no rail hits. An off-bin configuration was rejected. On the 24-bit fixture the local implementation and Genalyzer agreed within 3e-9 dB across amplitude, THD, SNR, SINAD and SFDR. A local regression adds a nonharmonic spur to verify the noise and distortion split. Apply the same measurement to an actual loopback and hardware capture at matched levels. Delay timing, feedback decay, frequency response and independent hardware recordings remain separate Phase 7 checks.

### Integration record and maintenance

| Reference | Delivered in this repository | Next use |
| --- | --- | --- |
| [KiCad and tscircuit](#native-kicad-and-circuit-json) | KiCad fixtures, PDF graph checks and the optional Circuit JSON comparison script | Verify multi-sheet reference names and pin nets before exposing native import. |
| [CircuitNet](#circuitnet-and-scanned-schematics) and [SketchLogic](#sketchlogic-and-raster-wire-tracing) | Local raster fixture builder, proposal benchmarks and hash-verified SketchLogic extraction and inference scripts | Compare passive-symbol models and use original pixels to review wire joins. |
| [Kelly and Upverter](#additional-schematic-tools) | Local Hough wire probe and documented legacy format evaluation | Extend raster junction checks and assess native adapters against annotated graphs. |
| [BetterSPICE and JosephsonCircuits.jl](#external-tools-and-research-references) | Shared SPICE deck generation and the verified external BetterSPICE comparison. JosephsonCircuits.jl remains a research reference. | Extend comparisons to another verified stage. Evaluate nonlinear frequency-domain analysis when the circuit requires it. |
| [ADC reference](#mixed-signal-measurement-reference) and [Genalyzer](#genalyzer-capture-chain-benchmark) | Capture protocol, local PCM/FFT measurements and optional Genalyzer comparison | Run the loopback and hardware recordings, then evaluate the Vult model against an independent capture. |

Keep the project's adapters, algorithms, fixtures and expected results in Git so they remain available when upstream services change. Record the upstream repository, revision or release, license, and the relevant file or API beside each integration. When copying licensed source, retain its notice and identify local changes. For external checkpoints or binaries, pin the official artifact and digest where available and keep extraction reproducible. Use optional tools to compare results and record which checks still rely on them.

### Phase 1 · Project foundation and reproducible development

**Delivered.** The project started in `a56519c`. Commit `5ceed53` added the browser upload service, PDF conversion, extraction stages and the reference schematic. Commit `7bb715b` recorded the first development handoff. The historical plan examined a ZIP and named `0f7c172` as its baseline. The current Git checkout contains the later Studio and audit work.

The project is **circuit2vult**, its browser simulator is **Circuit2DSP**, and its first export target is **Vult**. The shared graph supports future export work in the existing repository.

The [README](#quick-start) owns setup and usage. Use Python 3.11 or newer, the pinned Python dependencies and `npm ci` for Vult 0.4.15. In the Cloud instance, setup, local uploads, dependency checks and the reproducible lab build were exercised. The saved Cloud configuration draft includes the install script and startup instructions. The draft still references `main` at the `circuit-to-vult` mount path. Publication of the saved environment version and restoration in a fresh task remain unverified. Development and verified product changes in this plan live on `feat/circuit-studio`.

**Working agreement.** Keep English documentation and interface copy. Make focused commits containing the fixture, assertion and implementation for each behavior change. Existing features remain on `feat/circuit-studio`. The original proposal's `v0.1-rc-vector` and per-phase tags were suggestions. No tags were present at the review baseline. Keep fixtures, especially committed `.cir` examples, under version control. Keep build and simulator scratch outputs outside the checkout or use narrow ignore rules for specific generated paths. Regenerate `monotron.html` when lab inputs change. Use a temporary build to verify reproducibility during unrelated work. [Licensing and credits](#licensing-and-credits) records the current repository license status and third-party terms.

**Verification.** Run the unit, example and Studio suites using the [README commands](#verify-and-rebuild). Record the commit, input fixture, toolchain, measured result, tolerances and remaining assumptions. Handle a failed check before treating the associated milestone as delivered.

### Phase 2 · Standalone reference instrument and Vult workbench

**Delivered.** Commit `88f9243` delivered the offline **cyBORG Delay monotrem** instrument. Commit `488bf21` added the Workbench and pinned the Vult compiler. Commit `3a14ae6` linked the official Korg schematic. Commit `0f7c172` added an isolated vector RC example and improved extraction for reference capacitors, including C21 and C43.

- `/monotron` serves [the generated standalone instrument](monotron.html). It includes a ribbon controller, volume, LFO rate, depth and waveform, filter cutoff, delay time and feedback. The Signal Lab carries the reference PDF, exact compiler input, generated JavaScript and SHA-256 fingerprints. Historical Chromium checks verified nonzero audio and changes from the controls.
- `/workbench` accepts schematic PDFs or text netlists for supported exports. It displays extraction evidence and generated source, auditions compiled models and offers **Export Vult**. `POST /analyze` supplies the evidence and compiled browser kernel for supported linear circuits. `POST /convert` returns the source download.
- `scripts/build_lab.py --compiler node_modules/.bin/vultc` builds the reference HTML from the behavioral model, lab template and Vult entry point. The last recorded reproducibility check produced byte-identical HTML with SHA-256 `dd6efd3e7f5a6c0b2bb64ba1b6a7768eb78c16c6d31e4c1da373f8e378c81648`.

**Boundary.** The bundled Korg file is recognized by its SHA-256 digest. Its full playable model uses behavioral templates. The diagram supplies audit evidence, while the templates supply the executable model. Physical hardware fidelity belongs to phase 7. The playable lab remains a useful reference as better stage models are developed.

### Phase 3 · Korg ground truth and scoped pin audit

**Delivered for a bounded region.** The bundled one-page vector [Korg schematic](examples/monotron_DELAY_sch.pdf) is the reference. Commit `cae78bb` added the [annotated fixture](fixtures/monotron/r71-c21.json), [source crop](fixtures/monotron/r71-c21.png), and the scoped reader in `monotron_audit.py`. This is the implemented form of the original plan's proposed `r71_c21.truth.json`. The fixture records source, page, coordinates from the upper left, values, junctions, terminal assignments and open-wire geometry.

- **Electrical topology.** R71 (4.7 kΩ) and C21 (3300 pF) form a series branch in parallel with R73 (5.6 kΩ). The pins span three nodes. The `audio` label lies on the other side of R78. R73 and C19 supply nearby competing text. Compare the four R71/C21 terminals and the two R73 terminals individually.
- **Baseline finding.** The general extractor reported 142 candidates, 132 with value text and 63 with at least one connected pin. It missed all four R71/C21 terminal assignments and omitted the visible R51 and C19 candidates in that run. Doubling the extracted R71 or C21 value left the behavioral Vult statements unchanged. The source ZIP's count of 118 unique designators represents an earlier reported baseline. Candidate counts and validated inventories are different measurements. Suspect designators such as `C41748` and `C41749` still need manual review before a complete inventory can be claimed.
- **Scoped result.** The dedicated reader verifies the six annotated terminals on the intact drawing and reports missing, mismatched and open connections. The synthetic removal of one extracted wire segment separates R71-right from C21-left and disables branch simulation. Studio shows the crop, page, pin coordinates and status.
- **Response check.** Use an ideal input and an explicit 10 kΩ output test load. Compare gain and phase at 125, 500, 2000, 6000 and 12000 Hz for C21 at 3300 pF and 6600 pF, with ngspice frequencies prewarped for the bilinear model. The Studio comparison passed. The test fixture load is distinct from the surrounding hardware. For this parallel topology the acceptance measure is the predicted change in gain and phase as C21 varies. The first-order RC cutoff experiment is a separate fixture.

**Exit criterion.** Keep both the annotated graph and the failure cases reproducible. Extend manual ground truth stage by stage before relying on whole-page extraction. [Measured results and baseline comparison](#korg-monotron-delay).

### Phase 4 · Circuit2DSP, shared graph and source provenance

**Delivered for supported inputs.** The user-supplied standalone [original simulator prototype](https://claude.ai/artifact/42CShHHt113KdDRZ4L6WNi) added a generic linear-circuit simulator. Its initial Node checks covered RC, RLC and Sallen-Key math. Browser behavior, audio and PDF reading still needed integrated checks at that point. Commit `2b4032b` integrated Studio with Python. Commit `0b70557` introduced the versioned shared graph in `circuit_graph.py`. Commit `fc0762c` linked component selection to terminal highlights on the source PDF.

- Hosted Circuit2DSP accepts plain netlists, PDFs with a selectable `.netlist` block and supported vector RC drawings. Its parser and solver cover resistors, two-terminal variable resistors, capacitors, inductors and ideal op-amps. The simulator uses nodal equations with trapezoidal companion models and exposes model equations, component controls, live nodes and waveforms, and a selectable listening probe.
- PDF geometry, circuit connectivity, simulation and code generation have distinct stages. The shared graph carries component IDs and values, pins, nets, and source evidence as PDF coordinates or text line numbers. `POST /circuit-graph` serves the hosted Studio graph. `POST /netlist` remains available for the text interchange path. The Workbench exports compiled Vult separately. Studio's **Model equations** panel explains its solver equations.
- For the reference RC, a vector upload and equivalent text upload yield the same electrical graph. Tests compare the graph returned by Vult analysis with the graph used in Circuit2DSP. Chromium checks the rendered overlay after a 270° rotation, downloads compiled source through the Workbench and rejects a later invalid upload while retaining the last valid model.

**Remaining.** Expand source-coordinate feedback to additional readers and stages, including inferred versus verified evidence and actionable unresolved connections. Use the same graph when developing another compiler target. Keep text, PDF and fixture workflows covered by the same equivalence tests.

### Phase 5 · Vector topology and symbol coverage

**In progress.** The current drawing reader handles an isolated RC low-pass or high-pass cell with an IEC rectangular resistor, parallel capacitor plates, orthogonal wires, selectable values and IN/OUT labels. Commit `8795b39` added rotation, scaling, T-junctions and crossing checks. Commit `7ef918e` added connected three-bar ground symbols alongside labeled GND. Commit `ca9d404` added open, stroked multi-segment wire paths.

- Fixtures cover 90°, 180° and 270° rotations, scales from 0.45× to 2.5×, grounded and disconnected leads, T-junctions, and marked and unmarked crossings. Unmarked four-way crosses keep the axes separate, including when the strokes are split at the crossing. A filled dot joins them. If it creates conflicting labeled nets, conversion stops.
- The three-bar ground symbol requires a lead at the center of its longest bar. A nearby detached symbol cannot ground the floating lead. Grounding an OUT net with conflicting evidence is rejected.
- Equivalent line segments and multi-vertex paths yield the same graph, terminal coordinates and Vult. A 0.25-point fixture gap stays open, and a PDF move operation does not add a physical segment. Diagonal wire paths remain outside current coverage.

**Latest check.** A sideways capacitor with bent leads preserves the pin graph and Vult coefficients at 0° and 90°. The three-bar ground symbol also accepts uneven spacing with bounded gaps in the same direction. A 3/5-point fixture preserved the graph and coefficients at 0°, 90° and 270°. The same fixture with a 0.25-point lead gap was rejected. All 29 Python tests, the example checks and the Chromium/Vult/ngspice suite passed.

**Triangular ground.** A closed, stroked triangle can ground an orthogonal lead that ends at the center of its base. The fixture preserves the pin graph and Vult at all four quarter turns. The same drawing with a 0.25-point gap is rejected. All 31 Python tests, the example checks and the Chromium/Vult/ngspice suite passed.

**KiCad export experiment.** The original legacy fixture exported an empty netlist in KiCad 9.0.2. Its replacement embeds both symbols in a native schematic. The KiCad XML netlist confirms R1.1 → IN, R1.2 and C1.1 → OUT, and C1.2 → GND. The PDF fixture test matches all four wire endpoints to those pins in PDF points. Generate both outputs with the commands below. [Native schematic](fixtures/kicad/rc.kicad_sch) · [PDF export](fixtures/kicad/rc.pdf)

```sh
kicad-cli sch export netlist --format kicadxml -o /tmp/rc.xml fixtures/kicad/rc.kicad_sch
kicad-cli sch export pdf --exclude-drawing-sheet -o fixtures/kicad/rc.pdf fixtures/kicad/rc.kicad_sch
```

**KiCad RC import.** The reader separates the default KiCad PDF wire and symbol colors from annotation strokes. It reads literal component fields from property popups as data and traces the visible wire geometry. The bundled KiCad 9.0.2 export matches all four native terminal connections and produces the same Vult source as the equivalent vector RC example. The color path uses the default theme and accepts component property popups or selectable component fields. All 33 Python tests, example checks and the Chromium/Vult/ngspice suite passed.

**KiCad high-pass validation.** The second export swaps the capacitor and resistor. The imported pin graph matches the native netlist at all four terminals and selects the high-pass Vult generator. Moving the ground wire endpoint from 97.79 mm to 99.06 mm opens R1.2. KiCad reports that pin as unconnected, and the PDF converter rejects the open circuit. All 35 Python tests, example checks and the Chromium/Vult/ngspice suite passed. [High-pass schematic](fixtures/kicad/high_pass.kicad_sch) · [Connected export](fixtures/kicad/high_pass.pdf) · [Open-pin export](fixtures/kicad/high_pass_open.pdf)

**Monochrome KiCad export.** KiCad 9.0.2 keeps net and component property popups when exporting with `--black-and-white`. The reader matches net popup bounds to drawn wire segments and follows their physical contacts to the component symbols. The monochrome low-pass and high-pass fixtures produce identical graph and Vult output to their color counterparts. The monochrome open-pin fixture is rejected. All 37 Python tests, the example checks and the Chromium/Vult/ngspice suite passed. [Low-pass](fixtures/kicad/rc_mono.pdf) · [High-pass](fixtures/kicad/high_pass_mono.pdf) · [Open-pin example](fixtures/kicad/high_pass_open_mono.pdf)

**Color exports without popups.** KiCad 9.0.2 retains selectable component fields in both RC fixtures with `--exclude-pdf-property-popups`. A rotated resistor field can join its value and reference into one selectable word. The importer separates that numeric value and designator, then uses the visible wire and symbol geometry. Both exports preserve all four pin coordinates, values and Vult output. The source highlight uses the text bounds when popup bounds are unavailable. All 38 Python tests, example checks and the Chromium/Vult/ngspice suite passed. The monochrome path without popups is documented below. [Low-pass](fixtures/kicad/rc_no_popups.pdf) · [High-pass](fixtures/kicad/high_pass_no_popups.pdf)

**Monochrome exports without popups.** For the KiCad 9.0.2 fixtures exported with both `--black-and-white` and `--exclude-pdf-property-popups`, selectable text bounds identify annotation strokes. The remaining orthogonal geometry preserves the verified pin connections and Vult output for both filters. The open-pin fixture is rejected. This path requires selectable component and net labels. All 40 Python tests, example checks and the Chromium/Vult/ngspice suite passed. [Low-pass](fixtures/kicad/rc_mono_no_popups.pdf) · [High-pass](fixtures/kicad/high_pass_mono_no_popups.pdf) · [Open pin](fixtures/kicad/high_pass_open_mono_no_popups.pdf)

**Short wire beside a label.** In the KiCad monochrome high-pass fixture, a 1 mm ground wire falls inside the padded text bounds. Preserving vertical strokes on the net label axis and using its text anchor restores the four verified pin connections and identical Vult output. The existing open-pin fixture still fails. [KiCad schematic](fixtures/kicad/high_pass_short.kicad_sch) · [PDF](fixtures/kicad/high_pass_short.pdf)

**Next experiment.** Audit the pin graph for another passive stage. [Vector evidence](#vector-topology-fixtures) · [Multi-segment path evidence](#multi-segment-vector-paths)

### Phase 6 · Graph-derived linear DSP and response validation

**Delivered for selected topologies.** The generator exports first-order RC low-pass and high-pass filters, including supported two-terminal VR control. Commit `fc0762c` added fixed [two-stage RC ladders](examples/loaded_rc.cir) with an optional output load. Commit `d3c7e88` added [series RLC](examples/series_rlc.cir) and [unity-gain Sallen-Key](examples/sallen_key.cir) low-pass filters. These exports derive coefficients from the parsed graph at 48 kHz. The Sallen-Key topology uses an ideal unity-gain follower with documented pin order. Unsupported wiring is rejected.

| Experiment | Verified outcome |
| --- | --- |
| First-order RC, vector versus text and compiled Vult | Same graph and 4096-sample Studio impulse. Maximum Studio–Vult sample difference was 1.776 × 10⁻¹³. Doubling either R1 or C1 moved the measured digital cutoff from about 159.15 Hz to 79.58 Hz. |
| Loaded two-stage RC | Studio and compiled Vult agreed for 22 kΩ and 44 kΩ loads. Gain and phase agreed with ngspice within 0.01 dB and 0.1° at five frequencies. DC gain changed from 22/47 to 44/69. |
| Series RLC and Sallen-Key | Doubling the RLC inductance or the Sallen-Key feedback capacitance caused more than a 1 dB change at a checked frequency. Studio and Vult impulses agreed. Gain and phase matched ngspice within 0.01 dB and 0.1° at five frequencies. The Sallen-Key comparison used a high-gain dependent source as the reference follower. |
| Isolated Korg branch | The audited graph and its netlist emit identical Vult. For C21 = 3300 pF and 6600 pF, the compiled impulse matches Circuit2DSP within 1e-8 per sample. Against ngspice the maximum errors were 5.95e-9 dB and 6.43e-9° under the prewarped Phase 3 conditions. |

**Remaining.** Extend export beyond the fixed topologies only with validated graphs. Use the verified parallel branch as a baseline for the next annotated multi-element circuit. Compare the existing MNA code in `circuit2vult/vultgen/linear.py` with the verified exporters before choosing a general integration. The full reference generator's MNA path remains unfinished. Preserve real parameter provenance and expose adjustable values where they are supported. For each extension, predeclare acceptance tolerances, compare impulse and gain/phase across Studio, compiled Vult and an analytic or SPICE reference, and verify a predicted change after varying a component. SPICE comparisons should use at least five suitable frequencies and state any prewarping.

### Phase 7 · Korg stage models and hardware fidelity

**Planned beyond the scoped linear check.** The current reference instrument has playable oscillator, modulation, filter, delay and amplifier models. The general pipeline has triage, geometry extraction, component detection, nets, repair, block classification, SPICE and validation modules alongside linear, nonlinear and behavioral Vult generators. Their presence in the repository does not establish full-circuit extraction, SPICE equivalence or hardware fidelity.

1. Annotate circuit blocks and confirm part identities against the schematic. Verify actual PT2399, amplifier and other device identities and pin roles rather than relying on template names. Confirm which parts of the VCF are linear before selecting a stage for graph-derived export.
2. Add explicit models for transistors, diodes and JFETs when required. Keep measured and inferred schematic values, explicit component models, hardware measurements and manually tuned parameters traceable to their respective sources. Validate linear and nonlinear sections separately before integrating them.
3. Rebuild the reference instrument stage by stage using verified models. Measure filter sweep, oscillator tuning, delay time and feedback decay. Compare against documented analog simulations or recordings under known conditions. Publish error bounds and remaining mismatches for each stage.
4. Compare the full instrument against physical hardware before claiming circuit or sound fidelity. Pin agreement, successful compilation and an audible result are separate checks. Preserve the existing playable reference and the current uploads throughout the transition.

**Acceptance.** Each promoted stage has annotated electrical evidence, a reproducible response test, declared uncertainty and a documented source for each meaningful parameter. Hardware fidelity requires physical measurements beyond the current software checks.

### Phase 8 · Offline packaging, native hosts and release

**Planned.** Circuit2DSP HTML works offline for pasted or uploaded netlists. Standalone PDF text extraction currently loads PDF.js over the network. The hosted Python service handles supported drawn PDFs, and the downloadable Korg instrument is already self-contained for playback. The current browser audio path uses ScriptProcessorNode.

1. Package the Python/Node service and browser assets. Verify a clean install from upload through graph, evidence, Vult export and playback. Replace ScriptProcessorNode with AudioWorklet and add appropriate parameter metadata. Evaluate PDF parsing and compilation in a worker for the standalone converter. Repeat the golden RC case offline with matching coefficients and clear handling of unsupported PDFs before offering offline conversion.
2. Compile the same tested Vult circuit for JavaScript and C++. Use a small C/C++ host harness and the existing fixtures to compare impulse responses and parameter behavior. Document allocation, CPU, memory and real-time behavior. A Java exporter, if pursued, is a code target. VST3, AU or CLAP are plugin formats that can host a DSP core.
3. Integrate a single concrete destination once the native comparison passes. Firmware typically needs a C/C++ module behind the target's audio and control interfaces. Games may use a native plugin behind a Unity, Unreal, Wwise or FMOD integration. A DAW plugin may use C++ and a framework such as JUCE or iPlug2. Choose the target by its actual use case. Share the graph, compiler input and checks across outputs.
4. Prepare a versioned example and publish repeatable build and verification instructions. Review the project-wide license choice, Korg material, and third-party notices before distribution. Keep release tags tied to verified deliverables.

**Acceptance.** A clean machine repeats the offline workflow and the native equivalence test. A selected host meets its defined timing and resource constraints. Packaging, hardware claims, exports and publication each have independent evidence.


## Verification evidence

Run from the repository root after the setup in the README.

```sh
.venv/bin/python scripts/check_examples.py
```

The script uses temporary copies of the RC PDF, the locked Vult compiler, and Node to execute the generated filter. For the Korg reference, it runs the extraction and generation pipeline and then varies one extracted value at a time while holding the inferred nets and block assignments fixed.

### Vector RC

The drawing contains two components. The workbench reports both, with R1 between IN and OUT and C1 between OUT and ground. Each run matched the first three samples of the analytical 48 kHz bilinear response to an impulse.

| R1 | C1 | Nominal cutoff | First compiled impulse sample | Vult SHA-256 prefix |
| --- | --- | --- | --- | --- |
| 10 kΩ | 100 nF | 159.1549 Hz | 0.0103092784 | `87af9a59d8ad` |
| 20 kΩ | 100 nF | 79.5775 Hz | 0.0051813472 | `475ca22bb736` |
| 10 kΩ | 200 nF | 79.5775 Hz | 0.0051813472 | `475ca22bb736` |

The fixture variants update only one selectable value. Doubling either component doubles the RC time constant, so both edits produce the same new Vult source. The existing gap test verifies that an open capacitor connection is rejected.

### Korg Monotron Delay

The following baseline observations describe the general extractor at commit `7bb715b`. The dedicated audit results appear in [Circuit2DSP verification at 48 kHz](#circuit2dsp-verification-at-48-khz). [Bundled schematic](examples/monotron_DELAY_sch.pdf), page 1. [Official source](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf).

![Korg schematic crop showing R71 and C21 below R73, with the C18 and R65 junction at left and the R78 path to audio at right](fixtures/monotron/r71-c21.png)

The crop spans `(550, 42, 790, 210)` in PDF points, with the origin at the top left. Approximate terminal positions below use the points where the illustrated device meets its lead. Left and right are local pin names assigned for this annotation.

| Terminal | Page point (x, y) | Expected connection traced on the drawing | Extracted connection |
| --- | --- | --- | --- |
| R71 left | (630.75, 188.82) | Left junction with R73 left and the C18/R65 junction | Missing |
| R71 right | (640.14, 188.82) | The short series wire to C21 left | Missing |
| C21 left | (654.19, 188.82) | The short series wire to R71 right | Missing |
| C21 right | (658.36, 188.82) | Right junction with R73 right and the lower end of R78 | Missing |

The filled junctions at approximately `(624.98, 174.93)` and `(666.70, 174.93)` connect both branches. The four terminals span three electrical nodes, with R71 right and C21 left sharing the middle node. The PDF gives those nodes no net labels. The printed `audio` label is on the other side of R78. The nearby R73 label and its 5.6 kΩ value belong to the parallel branch. The nearby C19 also reads 3300 pF and belongs to a separate branch.

The extractor returned 142 candidates, with value text for 132 and at least one connected pin for 63. A manual spot check confirmed R71 at 4.7 kΩ, C21 at 3300 pF and R73 at 5.6 kΩ. R51 (10 kΩ) and C19 (3300 pF) appear in the drawing and are missing from the candidate inventory. The counts describe that baseline run of the general extractor. A complete page annotation and pin-level accuracy measurement remain open.

For the open-wire experiment, removing only the horizontal segment from x=642.36 to x=649.32 at y=188.82 in the extraction JSON should split the R71-right/C21-left connection into two dangling leads. Rerunning `nets.py` changed the intermediate wire grouping, but all four target terminals were missing in both runs, so the two terminal graphs could not be compared.

Both R71 and C21 appear in the generated source's component comments. Doubling each value independently left the executable Vult statements unchanged. This reference follows behavioral block templates. The later scoped audit recovered the four target terminals and measured the value-dependent response of the isolated branch. The full behavioral generator still follows its templates.

### Circuit2DSP verification at 48 kHz

Run `.venv/bin/python scripts/check_studio.py` from the repository root. This check needs Node with Playwright available, Chromium (set `CHROMIUM_PATH` to override `/usr/bin/chromium`), the locked Vult compiler, and the ngspice shared library (`libngspice.so.0` on Debian). It starts a temporary HTTP server and uses the browser's actual Studio solver.

- Each vector RC PDF and its equivalent text netlist produced the same component graph and the same 4096-sample impulse. The maximum sample difference against compiled Vult was 1.776 × 10⁻¹³. The digital cutoffs were 159.1492 Hz at 10 kΩ / 100 nF and 79.5768 Hz when either value was doubled. Gain was −3.0103 dB at each corresponding cutoff.
- The [annotated fixture](fixtures/monotron/r71-c21.json) supplies terminal coordinates and expected connectivity. The scoped audit follows vector lines and path edges in the crop from those coordinates. It verified the four R71/C21 terminals and both R73 terminals on the intact PDF. The synthetic open-wire case removes exactly one extracted segment, separates the series terminals, and disables branch simulation. Regression tests also cover a missing terminal and an unintended join.
- With an ideal input source and an explicit 10 kΩ test load at OUT, the Studio matched ngspice to within 5.937 × 10⁻⁹ dB and 6.389 × 10⁻⁹° in the observed run. Both C21 values (3300 pF and 6600 pF) were compared at 125, 500, 2000, 6000 and 12000 Hz. The ngspice analog frequencies were prewarped to account for the Studio's bilinear transform. This comparison covers the isolated passive branch under the stated test conditions. The package does not model the surrounding VCF or the full hardware circuit through this audit.


The hosted Studio and RC Vult generator now share a versioned circuit graph. The Chromium check compares PDF and text topology through their actual upload paths, checks terminal coordinates and text line numbers, and confirms that the PDF graph used by the Studio is the one returned by Vult analysis. The Korg audit only passes a graph to the solver when all inspected terminals match.

### Vector topology fixtures

`tests/test_vector_topology.py` builds small vector PDFs with known wiring. The 90°, 180° and 270° page rotations and the 0.45× and 2.5× scale variants retain the original RC graph and byte-identical Vult source. An unmarked crossing keeps OUT and ground separate whether the two wires are continuous or split at the intersection. A filled dot at the same crossing joins the wires, so the converter reports conflicting labels. A T-junction connects when a wire ends in the middle of another segment. These fixtures cover the isolated RC reader. Additional symbol families and broader drawing conventions are listed in the [roadmap](#engineering-roadmap).


A three-bar ground symbol can replace the GND label in the same vector fixtures. Its lead must physically end on the center of the longest bar. The symbol preserves the graph and Vult source under quarter-turn rotation and uniform resizing. A 0.25-point gap leaves the capacitor lead ungrounded and blocks conversion. Grounding the labeled output also blocks conversion because the net assignments disagree.


### PDF overlay and loaded RC ladder

The Chromium check uploads a 270° vector PDF, selects C1, and checks that both overlay markers coincide with the schematic ink at the extracted terminal coordinates. The Studio renders the uploaded page through the Python service and displays points in the same rotated page coordinate system.

The [loaded ladder](examples/loaded_rc.cir) uses two series resistors and a capacitor to ground at each stage. The Vult export includes the effect of the optional output load. At 48 kHz, maximum Studio–Vult impulse differences were 2.051 × 10⁻¹⁴ with a 22 kΩ load and 5.175 × 10⁻¹⁴ with 44 kΩ. Both loads agreed with ngspice within 0.01 dB and 0.1° at the five prewarped frequencies used by the audit. The measured DC gain changed from 22/47 to 44/69, matching the resistive divider. Chromium also verified the Workbench Vult download.


### Series RLC and unity-gain Sallen-Key

Both fixed low-pass topologies now export through the Workbench. The exporter derives the analog denominator from the graph, applies the bilinear transform at 48 kHz, and emits a two-state Vult filter. The Sallen-Key op-amp uses the Studio netlist order `O1 output inverting_input noninverting_input`. It must be wired as an ideal unity-gain follower.

The Chromium check doubles L1 from 100 mH to 200 mH in the [series RLC](examples/series_rlc.cir) and doubles the feedback capacitor from 20 nF to 40 nF in the [Sallen-Key](examples/sallen_key.cir). Each circuit retains unity DC gain and changes by more than 1 dB at one or more checked frequencies. The comparison uses the first 4096 impulse samples and ngspice at five prewarped frequencies. The ngspice Sallen-Key uses a dependent voltage source with gain 10⁹ to approximate the ideal follower.

| Circuit | Largest Studio–Vult sample difference | Largest Vult–ngspice gain difference | Largest phase difference |
| --- | ---: | ---: | ---: |
| Series RLC | 2.186 × 10⁻¹¹ | 3.290 × 10⁻⁸ dB | 6.968 × 10⁻⁸° |
| Unity-gain Sallen-Key | 8.444 × 10⁻¹² | 3.940 × 10⁻⁸ dB | 1.560 × 10⁻⁷° |

The browser check also downloads both Vult files through the Workbench. These results cover the stated topologies and component variants.


### Multi-segment vector paths

The synthetic RC fixture routes the lead to C1 through an orthogonal detour. Encoding the same route as separate line segments or as one stroked PDF path produces identical source coordinates, graph connectivity and Vult code. The comparison covers the original, rotated and rescaled fixtures. A 0.25-point gap leaves the wire unresolved, and a PDF move operation within a painted path does not bridge separate subpaths. Diagonal paths remain outside the supported drawing conventions. The Chromium check also tests the rotated terminal overlay and confirms that the gapped upload returns an error while the last valid schematic remains visible.

## Licensing and credits

### Project source

This repository currently has no project-wide license. The repository does not declare general rights to copy, modify, or redistribute project-owned source. Applicable law and GitHub platform terms still apply. The project maintainers can add a license once they choose the terms. This notice does not change any terms that already apply to third-party material.

The contributor history is recorded in [Git](https://github.com/mdmarinato/circuit-to-vult/graphs/contributors). Circuit2DSP was contributed as a standalone browser prototype and integrated with the project's PDF reader and test suite.

### Korg reference material

Korg is the source of the **Monotron Delay** schematic. The bundled PDF, the audit crops and the copy embedded in the standalone lab are reference material. They retain their own rights and usage terms. Circuit2DSP is independent of Korg. Korg and Monotron are trademarks of their respective owner. Use and redistribute schematics only when you have the necessary rights. [Official Monotron Delay schematic](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf).

### Tooling and dependencies

| Project | Use here | License |
| --- | --- | --- |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. See the license supplied with [the pinned npm package](https://www.npmjs.com/package/vult/v/0.4.15). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| Playwright and Chromium | Browser verification | Playwright is Apache-2.0. Chromium uses a BSD-style license and includes third-party notices. [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Chromium license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE). |
| ngspice | Independent analog response check | BSD-style terms for the core, with notices for contributed components. [Upstream licensing](https://ngspice.sourceforge.io/license.html). |

For distribution, review the license and notice files for the exact installed versions and their transitive dependencies. The Python requirements and npm lockfile identify the direct dependencies used by this repository.
