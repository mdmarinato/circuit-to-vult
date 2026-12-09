"""Exact-document intake for the audited Barton BMC011 manual."""
import base64
from functools import lru_cache
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PDF_SHA256 = "b28df70e9a4a30c0a59aa4bf2ac4c25da1956ca74bc7d3fda2439e84a0226060"
MODEL = ROOT / "web/references/bmc011_wave_animator.vult"
NETLIST = ROOT / "fixtures/barton/bmc011-pins.cir"


@lru_cache(maxsize=1)
def audio_preview():
    compiler = ROOT / "node_modules/.bin/vultc"
    kernel = subprocess.check_output(
        [compiler, "-jscode", "-samplerate", "48000", MODEL], timeout=15
    )
    wav = subprocess.check_output(
        ["node", ROOT / "scripts/render_bmc011.cjs"], input=kernel, timeout=15
    )
    return base64.b64encode(wav).decode("ascii")


def conversion(include_audio=False):
    result = {
        "kind": "verified_reference",
        "title": "Barton BMC011 Wave Animator",
        "pdf_sha256": PDF_SHA256,
        "filename": MODEL.name,
        "netlist": NETLIST.read_text(),
        "source": MODEL.read_text(),
    }
    if include_audio:
        result["wav"] = audio_preview()
    return result
