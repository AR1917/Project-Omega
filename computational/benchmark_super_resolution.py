"""Sprint 5: Genuine super-resolution benchmark against optical ground truth.

Simulates lens PSF, 2x2 pixel-area integration, subpixel displacements, and
sensor noise; recovers shifts directly from LR pixels; reconstructs 2x HR
via shift-and-add + iterative back-projection; and compares against single-frame
bicubic and conventional 1x stacking + bicubic.
"""
from __future__ import annotations

import json
import cv2
import numpy as np

try:
    from .omega_geometry import estimate_translation_from_pixels
except ImportError:
    from omega_geometry import estimate_translation_from_pixels


def _make_hr_ground_truth(h=256, w=256, seed=505):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # High-frequency chirp + slanted edge + fine texture
    r = np.hypot(xx - w * 0.5, yy - h * 0.5)
    chirp = 0.35 * np.sin(0.015 * r * r)
    slanted = 0.45 * (np.tanh((xx - 0.25 * yy - 0.3 * w) * 0.8) * 0.5 + 0.5)
    fine = 0.20 * np.sin(xx * 0.45) * np.cos(yy * 0.42)
    hr = np.clip(0.35 + 0.45 * chirp + slanted + fine + rng.normal(0.0, 0.005, size=(h, w)), 0.0, 1.0)
    return hr.astype(np.float32)


def _simulate_lr_observations(hr, shifts_lr_yx, *, psf_sigma_hr=0.9, noise_std=0.008, seed=505):
    rng = np.random.default_rng(seed)
    h, w = hr.shape
    obs = []
    for dy_lr, dx_lr in shifts_lr_yx:
        dy_hr, dx_hr = dy_lr * 2.0, dx_lr * 2.0
        M = np.array([[1.0, 0.0, dx_hr], [0.0, 1.0, dy_hr]], dtype=np.float32)
        shifted = cv2.warpAffine(hr, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        blurred = cv2.GaussianBlur(shifted, (0, 0), psf_sigma_hr)
        # 2x2 pixel-area integration
        lr = blurred.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))
        lr_noisy = np.clip(lr + rng.normal(0.0, noise_std, size=lr.shape), 0.0, 1.0).astype(np.float32)
        obs.append(lr_noisy)
    return obs


def _psnr(gt, est):
    mse = float(np.mean((gt - est) ** 2))
    return float(10.0 * np.log10(1.0 / max(mse, 1e-12)))


def _high_freq_energy_ratio(gt, est):
    g_lap = cv2.Laplacian(gt, cv2.CV_32F)
    e_lap = cv2.Laplacian(est, cv2.CV_32F)
    return float(np.std(e_lap) / max(float(np.std(g_lap)), 1e-6))


def reconstruct_2x_sr(obs, shifts_lr_yx, *, iters=6, step=0.35):
    """2x shift-and-add + iterative back-projection using recovered LR shifts."""
    lh, lw = obs[0].shape
    hh, hw = lh * 2, lw * 2
    acc = np.zeros((hh, hw), dtype=np.float32)
    wsum = np.zeros((hh, hw), dtype=np.float32)
    for img, (dy_lr, dx_lr) in zip(obs, shifts_lr_yx):
        up = np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)
        M = np.array([[1.0, 0.0, dx_lr * 2.0], [0.0, 1.0, dy_lr * 2.0]], dtype=np.float32)
        aligned = cv2.warpAffine(up, M, (hw, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        acc += aligned
        wsum += 1.0
    sr = acc / np.maximum(wsum, 1.0)

    for _ in range(iters):
        grad = np.zeros_like(sr)
        for img, (dy_lr, dx_lr) in zip(obs, shifts_lr_yx):
            M_fwd = np.array([[1.0, 0.0, -dx_lr * 2.0], [0.0, 1.0, -dy_lr * 2.0]], dtype=np.float32)
            sim_hr = cv2.warpAffine(sr, M_fwd, (hw, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            sim_hr = cv2.GaussianBlur(sim_hr, (0, 0), 0.9)
            sim_lr = sim_hr.reshape(lh, 2, lw, 2).mean(axis=(1, 3))
            err_lr = img - sim_lr
            err_up = np.repeat(np.repeat(err_lr, 2, axis=0), 2, axis=1)
            err_up = cv2.GaussianBlur(err_up, (0, 0), 0.9)
            M_bwd = np.array([[1.0, 0.0, dx_lr * 2.0], [0.0, 1.0, dy_lr * 2.0]], dtype=np.float32)
            grad += cv2.warpAffine(err_up, M_bwd, (hw, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        sr = np.clip(sr + (step / len(obs)) * grad, 0.0, 1.0)
    return sr


def run_super_resolution_benchmark(seed=505):
    hr_gt = _make_hr_ground_truth(256, 256, seed=seed)
    gt_shifts_lr = [(0.0, 0.0), (0.0, 0.5), (0.5, 0.0), (0.5, 0.5)]
    obs = _simulate_lr_observations(hr_gt, gt_shifts_lr, seed=seed)

    # Recover shifts directly from LR pixels (never pass gt_shifts_lr)
    rec_shifts = [(0.0, 0.0)]
    for i in range(1, len(obs)):
        est = estimate_translation_from_pixels(obs[0], obs[i])
        rec_shifts.append(est["shift_yx"] if est is not None else (0.0, 0.0))

    # 1. Single-frame bicubic
    single_bicubic = cv2.resize(obs[0], (256, 256), interpolation=cv2.INTER_CUBIC)
    # 2. Conventional 1x stacking + bicubic
    stack_1x = np.mean(obs, axis=0)
    conv_stack_bicubic = cv2.resize(stack_1x, (256, 256), interpolation=cv2.INTER_CUBIC)
    # 3. 2x Super-resolution with recovered shifts
    sr_2x = reconstruct_2x_sr(obs, rec_shifts)

    # Evaluate interior (avoid 16px border)
    c = slice(16, -16)
    return {
        "seed": seed,
        "physical_verified": False,
        "recovered_shifts_lr": rec_shifts,
        "single_bicubic_psnr_db": _psnr(hr_gt[c, c], single_bicubic[c, c]),
        "conv_stack_psnr_db": _psnr(hr_gt[c, c], conv_stack_bicubic[c, c]),
        "sr_2x_psnr_db": _psnr(hr_gt[c, c], sr_2x[c, c]),
        "single_hf_ratio": _high_freq_energy_ratio(hr_gt[c, c], single_bicubic[c, c]),
        "sr_2x_hf_ratio": _high_freq_energy_ratio(hr_gt[c, c], sr_2x[c, c]),
    }


if __name__ == "__main__":
    print(json.dumps(run_super_resolution_benchmark(), indent=2))
