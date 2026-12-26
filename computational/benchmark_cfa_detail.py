"""Deterministic, scene-sampled RAW detail gate; no camera claims.

All frames sample the same continuous scene at their own sensor locations.
The color test intentionally uses a fixed RGGB spectral proxy; it is not a
measured ILCE-7M2 color response.
"""
import json
import time
import tracemalloc

import cv2
import numpy as np

from cfa_registration import fuse_automatic
from cfa_translation import fuse
from cfa_multiscale import fuse_low_band


SHAPE = (320, 416)
SHIFT = (1.25, -0.5)
WHITE = 16383
NOISE = 6


def scene(y, x):
    """Continuous RGB scene with slanted edge, texture and color boundaries."""
    edge = .5 + .5 * np.tanh((x - .19*y - 147.3) / 1.25)
    fabric = np.sin(.61*x + .07*y) * np.sin(.17*x - .43*y)
    brick = np.sin(.23*x) * np.sin(.31*y)
    fine = np.sin(1.8*x + .36*y)
    base = 2600 + 1500*edge + 130*fabric + 110*brick + 45*fine
    red = base + 400*(.5+.5*np.tanh((x-300.2)/1.6))
    green = base
    blue = base + 420*(.5+.5*np.tanh((y-248.4)/1.6))
    return np.stack((red, green, blue))


def capture(shift=(0., 0.), origin=(0, 0), seed=None):
    y, x = np.indices(SHAPE, dtype=np.float64)
    y += origin[0] - shift[0]
    x += origin[1] - shift[1]
    rgb = scene(y, x)
    phase_y = (np.arange(SHAPE[0])[:, None] + origin[0]) % 2
    phase_x = (np.arange(SHAPE[1])[None, :] + origin[1]) % 2
    channel = np.where(phase_y == 0, np.where(phase_x == 0, 0, 1),
                       np.where(phase_x == 0, 1, 2))
    clean = np.take_along_axis(rgb, channel[None], axis=0)[0]
    if seed is not None:
        clean = clean + np.random.default_rng(seed).normal(0, NOISE, SHAPE)
    return np.rint(np.clip(clean, 0, WHITE-1)).astype(np.uint16)


def edge_mtf(image):
    """Slanted-edge MTF50/MTF10 in cycles per sensor pixel.

    Uses green sites only in a clean rectangular ROI, with 8x projected
    oversampling, finite differences and a Hann window on the LSF.
    """
    y, x = np.indices(SHAPE)
    roi = (y >= 24) & (y < 285) & (x >= 98) & (x < 210)
    green = (y+x) % 2 == 1
    distance = (x - .19*y - 147.3) / np.sqrt(1+.19**2)
    bins = np.floor((distance + 12)*8).astype(int)
    selected = roi & green & (bins >= 0) & (bins < 192)
    sums = np.bincount(bins[selected], weights=image[selected], minlength=192)
    counts = np.bincount(bins[selected], minlength=192)
    good = np.flatnonzero(counts > 0)
    esf = np.interp(np.arange(192), good, sums[good]/counts[good])
    lsf = np.diff(esf)
    lsf *= np.hanning(len(lsf))
    spectrum = np.abs(np.fft.rfft(lsf, n=4096))
    spectrum /= spectrum[0]
    frequency = np.fft.rfftfreq(4096, d=1/8)
    def crossing(level):
        indices = np.flatnonzero((frequency > 0) & (spectrum <= level))
        if not len(indices):
            return None
        k = indices[0]
        return float(np.interp(level, spectrum[k-1:k+1][::-1], frequency[k-1:k+1][::-1]))
    return {"mtf50": crossing(.5), "mtf10": crossing(.1),
            "esf_dn": [float(v) for v in esf[::8]],
            "lsf_dn": [float(v) for v in lsf[::8]]}


def metrics(image, truth):
    error = image.astype(float)-truth.astype(float)
    phases = {}
    for name, offset in (("R", (0, 0)), ("G1", (0, 1)),
                         ("G2", (1, 0)), ("B", (1, 1))):
        e = error[offset[0]::2, offset[1]::2]
        phases[name] = float(np.sqrt(np.mean(e*e)))
    # Chroma error on neutral texture, excluding actual red/blue boundaries.
    rgb = cv2.cvtColor(image, cv2.COLOR_BAYER_RG2RGB).astype(float)
    clean_rgb = cv2.cvtColor(truth, cv2.COLOR_BAYER_RG2RGB).astype(float)
    neutral = np.s_[30:220, 25:280]
    chroma = rgb[neutral][:,:,0]-rgb[neutral][:,:,2]
    true_chroma = clean_rgb[neutral][:,:,0]-clean_rgb[neutral][:,:,2]
    return {"phase_rms_dn": phases,
            "false_chroma_rms_dn": float(np.sqrt(np.mean((chroma-true_chroma)**2))),
            "edge": edge_mtf(image.astype(float))}


def run():
    truth = capture()
    reference = capture(seed=71)
    source = capture(shift=SHIFT, seed=72)
    results = {"single": metrics(reference, truth)}
    for name in ("supplied", "automatic", "low_band"):
        tracemalloc.start()
        start = time.perf_counter()
        if name == "supplied":
            output, mask, diagnostics = fuse(reference, source, SHIFT, noise_dn=NOISE,
                                             white=WHITE, return_diagnostics=True)
            registration = None
        elif name == "automatic":
            output, mask, registration = fuse_automatic(reference, source, noise_dn=NOISE, white=WHITE)
        else:
            output, confidence = fuse_low_band(reference, source, SHIFT, noise_dn=NOISE, white=WHITE)
            mask = confidence > 0
            registration = None
        elapsed = time.perf_counter()-start
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result = metrics(output, truth)
        result.update(coverage=float(mask.mean()), seconds=elapsed, peak_traced_bytes=peak,
                      estimated_shift=registration.shift if registration else None)
        if name == "low_band":
            result["mean_source_weight"] = float(confidence.mean())
            result["confidence_map_20x26"] = confidence.reshape(20, 16, 26, 16).mean(axis=(1, 3)).round(3).tolist()
        if name == "supplied":
            result["exclusive_rejections"] = diagnostics["exclusive_counts"]
            result["overlapping_rejections"] = diagnostics["overlapping_counts"]
            result["rejection_maps_20x26"] = {
                key: value.reshape(20, 16, 26, 16).mean(axis=(1, 3)).round(3).tolist()
                for key, value in diagnostics["reason_masks"].items()}
        results[name] = result
    return {"scene": "analytic RGGB synthetic, slanted edge and fine texture",
            "shift_yx": SHIFT, "truth": metrics(truth, truth), "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
