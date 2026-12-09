# BMC011 · Wave Animator

Barton's master list records **BMC011 — WAVE ANIMATOR** under *Analog projects*. The module page calls it **BMC11 Waveform Animator**. Three LFOs modulate the audio input, and the circuit sums the three cells to one output. [Master list](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Category](https://www.bartonmusicalcircuits.com/synthstuff.html#analog) · [Project](https://www.bartonmusicalcircuits.com/saw/index.html)

## Files and references

- Board and circuit references. [Original photo](https://www.bartonmusicalcircuits.com/saw/pic.jpg) · [Manual and schematic](https://www.bartonmusicalcircuits.com/saw/documentation.pdf)
- Manufacturer recordings with control and frequency changes during playback. [Sawtooth](https://www.bartonmusicalcircuits.com/mp3s/waveansaw.wav) · [Triangle](https://www.bartonmusicalcircuits.com/mp3s/waveantri.mp3) · [Sine](https://www.bartonmusicalcircuits.com/mp3s/waveansin.mp3)
- Nominal three-cell model with a ±12 V supply. [Pin-level netlist](../../../fixtures/barton/bmc011-pins.cir) · [Vult](../../../web/references/bmc011_wave_animator.vult) · [Circuit record and checksums](record.json)

## Pin audit

The audited PDF matches Barton's April 8, 2013 manual byte for byte. The Studio identifies that revision by SHA-256 and returns the checked SPICE netlist, Vult, and four seconds of WAV rendered from the compiled model. Compatible scans follow the process below. [Checked SPICE netlist](../../../fixtures/barton/bmc011-pins.cir)

| Component | PDF verification |
| --- | --- |
| TL072, page 3 | Pins 1–3 are inverted output `negin`, the inverting node with 100 kΩ from IN and 47 kΩ feedback, and GND. Pins 5–7 are GND, the sum of the three cells with 220 kΩ feedback, and output before the 1 kΩ resistor. |
| TL074, page 3, one per cell | Pins 1–3 are comparator, triangle, and IN. Pins 5–7 are GND, local sum, and mixer output. Pins 8–10 are triangle, integrator node, and GND. Pins 12–14 are Schmitt threshold, GND, and Schmitt output. |
| Cell, pages 3 and 5 | The comparator output feeds the 120 kΩ resistor and 1N4148 anode. The cathode, triangle, inverted signal, −12 V offset, and feedback reach the local summing point. Each output passes through 330 kΩ before the final sum. The integrator uses 100 nF. The 1 MΩ pot has terminals 1 and 2 joined in the 10 kΩ/220 Ω divider. |
| Supply, pages 4 and 5 | TL072 pin 8 is positive and pin 4 negative. TL074 pin 4 is positive and pin 11 negative. J1 pin 1 is positive, pins 2–3 GND, and pin 4 negative. X1 pins 9–10 are positive, pins 3–8 GND, and pins 1–2 negative. R32/R33 are 10 Ω, with two 10 µF and eight 10 nF capacitors. |

The exported netlist includes a test stimulus and load. The behavioral Vult render uses three nominal resistance settings. Paired physical audio validation is pending.

Repeat the Chromium upload check with:

```sh
BMC011_PDF=/path/to/documentation.pdf python scripts/check_studio.py
```

## Scan conversion

Upload all of page 3 in color as a one-page PDF, PNG, or JPEG. The reader locates six symbols, identifies input polarity, and follows the colored segments and junctions. The profile verifies nominal labels and compares observed connections with the audited netlist. The Vult model is accepted when the graphs agree. Supply pins and the three copies of the cell come from the supplementary pages. The compiled Vult renders four seconds of WAV using a 110 Hz sine at 3 V peak.

| Verification | Result |
| --- | --- |
| Six amplifier symbols | 18/18 terminals in 12 location variants at 72 and 96 DPI |
| Nominal color scan | 18/18 PNG, JPEG, and raster PDF cases at 72 and 96 DPI, with −1°, 0°, and +1° rotations |
| Negative controls | Open pin, short, missing polarity marker, and missing value return to review |
| Simulated behavior | 0.0044 V RMS mixer error and less than 0.04% difference in the frequency of each LFO |
| Paired hardware audio | Pending. Manufacturer demos provide listening context. |

The catalog lists the module as a test reference scoped to the audited revision. Board photos, other layouts, and full grayscale recognition need separate verification.

```sh
python scripts/check_bmc011_scan_conversion.py documentation.pdf --studio-fixture /tmp/bmc011-scan.pdf
BMC011_PDF=documentation.pdf BMC011_SCAN_PDF=/tmp/bmc011-scan.pdf python scripts/check_studio.py
python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local
```
