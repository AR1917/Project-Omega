"""Expanded deterministic multi-scene CFA benchmark suite (#11).

Covers Siemens star, fine fabric, high-contrast sky/foliage proxy, low-light
ISO 6400 noise proxy, and injected motion occlusion. No physical camera claims.
"""
import json

import numpy as np

from cfa_inverse import reconstruct
from cfa_multiscale import fuse_low_band_burst

SHAPE = (128, 160)
WHITE = 16383


def _sample_mosaic(rgb_fn, shift=(0.0, 0.0), noise_dn=0.0, seed=None, motion_box=False):
    y, x = np.indices(SHAPE, dtype=np.float64)
    y -= shift[0]
    x -= shift[1]
    rgb = rgb_fn(y, x)
    if motion_box:
        box = (y >= 48) & (y < 80) & (x >= 60) & (x < 100)
        rgb = np.where(box[None], rgb + 900.0, rgb)
    py = np.arange(SHAPE[0])[:, None] % 2
    px = np.arange(SHAPE[1])[None, :] % 2
    ch = np.where(py == 0, np.where(px == 0, 0, 1), np.where(px == 0, 1, 2))
    mosaic = np.take_along_axis(rgb, ch[None], axis=0)[0]
    if seed is not None and noise_dn > 0:
        mosaic = mosaic + np.random.default_rng(seed).normal(0.0, noise_dn, SHAPE)
    return np.rint(np.clip(mosaic, 0, WHITE - 1)).astype(np.uint16)


def _siemens_star(y, x):
    cy, cx = SHAPE[0] / 2.0, SHAPE[1] / 2.0
    ang = np.arctan2(y - cy, x - cx)
    val = 3000.0 + 1800.0 * np.sin(12.0 * ang)
    return np.stack((val, val, val))


def _fine_fabric(y, x):
    base = 2800.0 + 400.0 * np.sin(0.55 * x + 0.12 * y) * np.sin(0.18 * x - 0.48 * y)
    return np.stack((base * 1.05, base, base * 0.95))


def _sky_foliage(y, x):
    horizon = 0.5 + 0.5 * np.tanh((y - 64.0) / 1.5)
    foliage = 1600.0 + 500.0 * np.sin(0.45 * x) * np.cos(0.45 * y)
    sky = 9000.0 + 300.0 * (1.0 - y / SHAPE[0])
    r = (1.0 - horizon) * (sky * 0.85) + horizon * (foliage * 0.9)
    g = (1.0 - horizon) * (sky * 0.95) + horizon * (foliage * 1.2)
    b = (1.0 - horizon) * (sky * 1.15) + horizon * (foliage * 0.7)
    return np.stack((r, g, b))


SCENES = (
    ("siemens_star", _siemens_star, (0.0, 0.0), 6.0, False),
    ("fine_fabric", _fine_fabric, (1.25, -0.5), 6.0, False),
    ("sky_foliage", _sky_foliage, (1.25, -0.5), 6.0, False),
    ("low_light_iso6400", _fine_fabric, (0.0, 0.0), 28.0, False),
    ("motion_occlusion", _fine_fabric, (0.0, 0.0), 6.0, True),
    ("motion_parallax_fractional", _sky_foliage, (1.25, -0.5), 6.0, True),
)


def run():
    report = {}
    for name, fn, shift, noise_dn, motion in SCENES:
        truth = _sample_mosaic(fn)
        ref = _sample_mosaic(fn, (0.0, 0.0), noise_dn, seed=101)
        src1 = _sample_mosaic(fn, shift, noise_dn, seed=102, motion_box=motion)
        src2 = _sample_mosaic(fn, (0.0, 0.0), noise_dn, seed=103, motion_box=motion)
        inv = reconstruct((ref, src1), ((0.0, 0.0), shift), white=WHITE, noise_dn=noise_dn, robust="huber")
        burst, _ = fuse_low_band_burst((ref, src1, src2), ((0.0, 0.0), shift, (0.0, 0.0)),
                                       noise_dn=noise_dn, white=WHITE, feather_sigma=1.0)
        report[name] = {
            "single_rms_dn": float(np.sqrt(np.mean((ref.astype(float) - truth)**2))),
            "inverse_rms_dn": float(np.sqrt(np.mean((inv - truth)**2))),
            "burst_rms_dn": float(np.sqrt(np.mean((burst.astype(float) - truth)**2))),
        }
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
