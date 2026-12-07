# Monotron R71/C21 topology fixture

The fixture uses page 1 of the bundled schematic. Coordinates are PDF points measured from the top-left corner. Open the [source schematic](../examples/monotron_DELAY_sch.pdf) and locate R73 immediately above R71/C21. The [fixture](../tests/corpus/monotron/r71_c21.json) records the source digest, crop, terminal anchors and expected net membership. The anchors and graph were transcribed from the drawing. A second reviewer has yet to verify the transcription.

| Local node | Terminals | Visible evidence |
| --- | --- | --- |
| Left junction | R71 left and R73 left | Dot on the R73 lead. A branch bends down to R71. The upper wire continues out of the crop toward R65. |
| Series node | R71 right and C21 left | A continuous horizontal lead connects the resistor to the first capacitor plate. |
| Right junction | C21 right and R73 right | Dot on the R73 lead. A branch bends down to C21. The upper wire continues out of the crop toward R78. |

R71 is 4.7 kΩ, C21 is 3300 pF, and R73 is 5.6 kΩ. Left and right identify locations on the PDF. The fixture leaves global names and off-crop membership open.

The local tracer takes the annotated terminal anchors and extracts wires and junctions directly from the PDF. It handles orthogonal paths, endpoint-to-segment junctions and filled junction marks in this crop. It reports unresolved terminals when membership is absent or ambiguous. Symbol recognition and association of values with designators still require the annotation. The legacy reference pipeline did not emit these three components as attached pins in its `nets.json` during the audit, so the local tracer currently runs as a separate regression. Reference upload and standalone generation continue through the existing pipeline.

The tests remove the middle section of the R71–C21 lead and expect the series node to split. They also place an independent vertical stroke across that lead and check connectivity with and without a junction dot. These mutations operate on geometry extracted from the same PDF.

```sh
python -m unittest discover -s tests -p test_monotron_crop.py -v
```

The [qualification record](ROADMAP.md) tracks independent review and integration into the full-page reader.
