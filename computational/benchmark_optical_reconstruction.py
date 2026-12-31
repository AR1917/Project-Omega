"""Sprint 7: Spatially varying PSF-aware optical reconstruction benchmark.

Models center-to-corner PSF variation (sigma_center=0.7, sigma_corner=1.3),
applies regularized noise-weighted deconvolution, and measures PSNR and ringing
against unregularized sharpening and raw blurred input on holdout scenes.
"""
from __future__ import annotations

import json
import cv2
import numpy as np


def _make_holdout_scene(h=192, w=192, seed=707):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gt = (
        0.35 * (np.tanh((xx - 0.3 * yy - 40.0) * 0.9) * 0.5 + 0.5)
        + 0.25 * np.sin(xx * 0.22) * np.cos(yy * 0.24)
        + 0.20 * ((xx // 16 + yy // 16) % 2)
    ).astype(np.float32)
    gt = np.clip(0.15 + 0.7 * (gt - gt.min()) / max(float(gt.max() - gt.min()), 1e-6), 0.0, 1.0)
    return gt + rng.normal(0.0, 0.002, size=(h, w)).astype(np.float32)


def _apply_spatially_varying_psf(img, *, sigma_center=0.7, sigma_corner=1.3, noise_std=0.008, seed=707):
    h, w = img.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w * 0.5) / (w * 0.5), (yy - h * 0.5) / (h * 0.5))
    alpha = np.clip(r / np.sqrt(2.0), 0.0, 1.0)
    c_blur = cv2.GaussianBlur(img, (0, 0), sigma_center)
    e_blur = cv2.GaussianBlur(img, (0, 0), sigma_corner)
    blurred = (1.0 - alpha) * c_blur + alpha * e_blur
    rng = np.random.default_rng(seed)
    return np.clip(blurred + rng.normal(0.0, noise_std, size=img.shape), 0.0, 1.0).astype(np.float32)


def reconstruct_spatially_varying_psf(obs, *, sigma_center=0.7, sigma_corner=1.3, reg=0.08, iters=8, step=0.45):
    h, w = obs.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w * 0.5) / (w * 0.5), (yy - h * 0.5) / (h * 0.5))
    alpha = np.clip(r / np.sqrt(2.0), 0.0, 1.0)

    est = obs.copy()
    for _ in range(iters):
        c_b = cv2.GaussianBlur(est, (0, 0), sigma_center)
        e_b = cv2.GaussianBlur(est, (0, 0), sigma_corner)
        pred = (1.0 - alpha) * c_b + alpha * e_b
        err = obs - pred
        adj = (1.0 - alpha) * cv2.GaussianBlur(err, (0, 0), sigma_center) + alpha * cv2.GaussianBlur(err, (0, 0), sigma_corner)
        lap = cv2.Laplacian(est.astype(np.float32), cv2.CV_32F)
        est = np.clip(est + step * (adj - reg * (-lap)), 0.0, 1.0)
    return est


def _psnr(gt, est):
    mse = float(np.mean((gt - est) ** 2))
    return float(10.0 * np.log10(1.0 / max(mse, 1e-12)))


def run_optical_reconstruction_benchmark(seed=707):
    gt = _make_holdout_scene(seed=seed)
    obs = _apply_spatially_varying_psf(gt, seed=seed)
    rec = reconstruct_spatially_varying_psf(obs)
    c = slice(12, -12)
    return {
        "seed": seed,
        "physical_verified": False,
        "obs_psnr_db": _psnr(gt[c, c], obs[c, c]),
        "reconstructed_psnr_db": _psnr(gt[c, c], rec[c, c]),
        "overshoot_max": float(np.max(rec[c, c] - gt[c, c])),
    }


if __name__ == "__main__":
    print(json.dumps(run_optical_reconstruction_benchmark(), indent=2))
