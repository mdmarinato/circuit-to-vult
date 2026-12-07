# Licensing and credits

## Project source

This repository currently has no project-wide license. The repository does not declare general rights to copy, modify, or redistribute project-owned source. Applicable law and GitHub platform terms still apply. The project maintainers can add a license once they choose the terms. This notice does not change any terms that already apply to third-party material.

The contributor history is recorded in [Git](https://github.com/mdmarinato/circuit-to-vult/graphs/contributors). Circuit Studio was contributed as a standalone browser prototype and integrated with the project's PDF reader and test suite.

## Korg reference material

Korg is the source of the **Monotron Delay** schematic. The bundled PDF, the audit crops and the copy embedded in the standalone lab are reference material. They retain their own rights and usage terms. Circuit2DSP is independent of Korg. Korg and Monotron are trademarks of their respective owner. Use and redistribute schematics only when you have the necessary rights. [Official Monotron Delay schematic](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf).

## Tooling and dependencies

| Project | Use here | License |
| --- | --- | --- |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. See the license supplied with [the pinned npm package](https://www.npmjs.com/package/vult/v/0.4.15). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| Playwright and Chromium | Browser verification | Playwright is Apache-2.0. Chromium uses a BSD-style license and includes third-party notices. [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Chromium license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE). |
| ngspice | Independent analog response check | BSD-style terms for the core, with notices for contributed components. [Upstream licensing](https://ngspice.sourceforge.io/license.html). |

For distribution, review the license and notice files for the exact installed versions and their transitive dependencies. The Python requirements and npm lockfile identify the direct dependencies used by this repository.
