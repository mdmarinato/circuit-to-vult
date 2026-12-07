"""Measure a coherent PCM tone locally, with an optional Genalyzer comparison."""

import argparse
from importlib.metadata import version
import json
import math
from pathlib import Path
import wave

import numpy as np


def read_pcm(path, channel, start, frames):
    with wave.open(str(path), "rb") as wav:
        width, channels, rate = wav.getsampwidth(), wav.getnchannels(), wav.getframerate()
        if width not in (2, 3, 4):
            raise ValueError("Use 16-, 24- or 32-bit integer PCM WAV.")
        if not 0 <= channel < channels or start < 0 or start + frames > wav.getnframes():
            raise ValueError("Requested channel or analysis window is outside the WAV file.")
        wav.setpos(start)
        raw = wav.readframes(frames)
    if width == 3:
        octets = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        codes = octets[:, 0] | (octets[:, 1] << 8) | (octets[:, 2] << 16)
        codes = (codes ^ (1 << 23)) - (1 << 23)
    else:
        codes = np.frombuffer(raw, dtype="<i2" if width == 2 else "<i4")
    codes = codes.reshape(frames, channels)[:, channel]
    full_scale = 1 << (8 * width - 1)
    rail_hits = np.count_nonzero((codes == -full_scale) | (codes == full_scale - 1))
    return codes.astype(np.float64) / full_scale, rate, int(rail_hits)


def tone_bin(samples, rate, tone):
    if len(samples) < 2 or not math.isfinite(tone) or not 0 < tone < rate / 10:
        raise ValueError("Use a coherent tone below one tenth of the sample rate.")
    index = tone * len(samples) / rate
    if round(index) < 1 or not math.isclose(index, round(index), abs_tol=1e-8, rel_tol=0):
        raise ValueError("Use a coherent tone below one tenth of the sample rate.")
    return round(index)


def decibels(power_ratio):
    return 10 * math.log10(power_ratio) if power_ratio > 0 else None


def local_metrics(samples, index):
    """Measure tone and residuals from a one-sided rectangular FFT."""
    amplitude = np.abs(np.fft.rfft(samples)) * (2 / len(samples))
    power = amplitude**2
    # The real Nyquist bin has no negative-frequency partner.
    if len(samples) % 2 == 0:
        power[-1] /= 2
    fundamental = power[index]
    if not math.isfinite(fundamental) or fundamental <= 0:
        raise ValueError("The selected window contains no measurable tone.")
    power[0] = power[index] = 0
    max_spur = float(np.max(power))
    distortion = float(sum(power[order * index] for order in range(2, 6)))
    for order in range(2, 6):
        power[order * index] = 0
    noise = float(np.sum(power))
    return {
        "tone_dbfs": decibels(fundamental),
        "thd_dbc": decibels(distortion / fundamental),
        "snr_db": decibels(fundamental / noise) if noise else None,
        "sinad_db": decibels(fundamental / (noise + distortion)) if noise + distortion else None,
        "sfdr_db": decibels(fundamental / max_spur) if max_spur else None,
    }


def genalyzer_metrics(samples, rate, tone):
    import genalyzer as gn

    key = "circuit2vult_capture"
    gn.fa_create(key)
    try:
        gn.fa_fsample(key, rate)
        gn.fa_fixed_tone(key, "tone", gn.FaCompTag.SIGNAL, tone, 0)
        gn.fa_hd(key, 5)
        fft = gn.rfft(samples, 1, len(samples), gn.Window.NO_WINDOW, gn.RfftScale.DBFS_SIN)
        stats = gn.fft_analysis(key, fft, len(samples))
        tone_magnitude = stats["tone:mag"]
        if not math.isfinite(tone_magnitude) or tone_magnitude <= 0:
            raise ValueError("The selected window contains no measurable tone.")
        thd_ratio = stats["thd_rss"] / tone_magnitude
        metrics = {
            "thd_dbc": 20 * math.log10(thd_ratio) if thd_ratio > 0 else None,
            "tone_dbfs": stats["tone:mag_dbfs"], "snr_db": stats["snr"],
            "sinad_db": stats["sinad"], "sfdr_db": stats["sfdr"],
        }
        return {key: value if value is not None and math.isfinite(value) else None
                for key, value in metrics.items()}
    finally:
        gn.mgr_remove(key)


def measure(samples, rate, tone, backend="local"):
    index = tone_bin(samples, rate, tone)
    report = (local_metrics(samples, index) if backend == "local"
              else genalyzer_metrics(samples, rate, tone))
    return {**report, "peak_full_scale": float(np.max(np.abs(samples))),
            "dc_full_scale": float(np.mean(samples))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--tone", type=float, default=1000)
    parser.add_argument("--frames", type=int, default=48000)
    parser.add_argument("--channel", type=int, default=0, help="Zero-based WAV channel.")
    parser.add_argument("--start", type=int, default=0, help="First frame of the stable tone window.")
    parser.add_argument("--backend", choices=("local", "genalyzer"), default="local")
    args = parser.parse_args()
    if args.frames < 2:
        parser.error("Use at least two frames.")
    try:
        samples, rate, rail_hits = read_pcm(args.capture, args.channel, args.start, args.frames)
        report = measure(samples, rate, args.tone, args.backend)
    except (ValueError, OSError, EOFError, wave.Error, ImportError) as error:
        parser.exit(2, f"{error}\n")
    tool = {"backend": args.backend}
    if args.backend == "genalyzer":
        tool["genalyzer"] = version("genalyzer")
    print(json.dumps({"capture": str(args.capture), **tool,
                      "sample_rate_hz": rate, "tone_hz": args.tone, "frames": args.frames,
                      "start_frame": args.start, "channel": args.channel,
                      "pcm_rail_hits": rail_hits, **report}, indent=2, allow_nan=False))
