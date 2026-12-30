"""AlphaReferenceSelector — Python reference implementation for Project Omega M001
(actions OMG-HH-0001 .. OMG-HH-0010).

Complements OM-Kamera-A7II/.../AlphaReferenceSelector.java.
Host-level Python only. No camera hardware claim (physical_verified=False).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Optional, Sequence

import numpy as np


@dataclass(frozen=True)
class Frame:
    """A single burst frame in linear normalized CFA-mosaic proxy form."""
    index: int
    data: np.ndarray          # float32, shape (H, W); normalized linear proxy
    sha256: str = ""
    exposure_ev: float = 0.0
    timestamp: float = 0.0


@dataclass
class ReasonCode:
    code: str
    detail: str


@dataclass
class AnchorScore:
    index: int
    total: float
    components: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)
    eligible: bool = True


@dataclass
class SelectionResult:
    ranked: list
    chosen_index: Optional[int]
    manifest: dict


class AlphaReferenceSelector:
    """Noise-normalized, multi-frequency, saturation-aware anchor selector (M001)."""

    def __init__(
        self,
        noise_sigma: float = 1.0,
        freq_weights: Sequence[float] = (1.0, 1.0, 1.0),
        saturation_level: float = 0.98,
        min_support_coverage: float = 0.60,
        border_fraction: float = 0.05,
        tie_epsilon: float = 0.02,
        max_anisotropy_ratio: float = 0.85,
    ):
        self.noise_sigma = max(float(noise_sigma), 1e-6)
        self.freq_weights = tuple(float(w) for w in freq_weights)
        self.saturation_level = float(saturation_level)
        self.min_support_coverage = float(min_support_coverage)
        self.border_fraction = float(border_fraction)
        self.tie_epsilon = float(tie_epsilon)
        self.max_anisotropy_ratio = float(max_anisotropy_ratio)

    # -- 0001: normalize sharpness by local signal noise ------------------
    def _noise_normalized_sharpness(self, frame: Frame) -> float:
        d = np.asarray(frame.data, dtype=np.float32)
        if d.ndim != 2 or min(d.shape) < 2 or not np.isfinite(d).all():
            return 0.0
        gx = np.gradient(d, axis=1)
        gy = np.gradient(d, axis=0)
        grad_mag = np.sqrt(gx * gx + gy * gy)
        return float(np.mean(grad_mag) / self.noise_sigma)

    # -- 0002: rank tiles by edge contrast across spatial frequencies -----
    def _multi_frequency_contrast(self, frame: Frame) -> float:
        d = np.asarray(frame.data, dtype=np.float32)
        if d.ndim != 2 or min(d.shape) < 2 or not np.isfinite(d).all():
            return 0.0
        scores = []
        for level, w in enumerate(self.freq_weights):
            if level == 0:
                band = d
            else:
                k = 2 ** level
                h, wd = (d.shape[0] // k) * k, (d.shape[1] // k) * k
                if h < 2 * k or wd < 2 * k:
                    continue
                band = d[:h, :wd].reshape(h // k, k, wd // k, k).mean(axis=(1, 3))
            gx = np.gradient(band, axis=1)
            gy = np.gradient(band, axis=0)
            scores.append(w * float(np.mean(np.sqrt(gx * gx + gy * gy))))
        return float(np.mean(scores)) if scores else 0.0

    # -- 0003: directional shake vs defocus via edge orientation ----------
    def _orientation_response(self, frame: Frame) -> tuple[float, float]:
        d = np.asarray(frame.data, dtype=np.float32)
        if d.ndim != 2 or min(d.shape) < 2 or not np.isfinite(d).all():
            return 0.0, 0.0
        gx = np.gradient(d, axis=1)
        gy = np.gradient(d, axis=0)
        mag = np.sqrt(gx * gx + gy * gy) + 1e-9
        dominant = float(max(np.mean(np.abs(gx)), np.mean(np.abs(gy))))
        combined = float(np.mean(mag))
        return dominant, combined

    # -- 0004: exclude saturated / clipped patches ------------------------
    def _saturated_fraction(self, frame: Frame) -> float:
        d = np.asarray(frame.data, dtype=np.float32)
        hi = d >= self.saturation_level
        lo = d <= 1e-4
        return float(np.mean(hi | lo))

    # -- 0005: reject severe partial occlusion via support coverage ------
    def _support_coverage(self, frame: Frame) -> float:
        d = np.asarray(frame.data, dtype=np.float32)
        return float(np.mean(np.isfinite(d) & (d > 1e-4)))

    # -- 0006: prioritize selected subject ROI ----------------------------
    def _roi_priority(self, frame: Frame, roi: Optional[tuple]) -> float:
        if roi is None:
            return 1.0
        y0, y1, x0, x1 = roi
        d = np.asarray(frame.data[y0:y1, x0:x1], dtype=np.float32)
        if d.size == 0 or min(d.shape) < 2 or not np.isfinite(d).all():
            return 1.0
        gx = np.gradient(d, axis=1)
        gy = np.gradient(d, axis=0)
        return float(np.mean(np.sqrt(gx * gx + gy * gy)) + 0.5)

    # -- 0007: score border retention against intended framing -----------
    def _border_retention(self, frame: Frame) -> float:
        d = np.asarray(frame.data, dtype=np.float32)
        h, w = d.shape
        bh = max(int(h * self.border_fraction), 1)
        bw = max(int(w * self.border_fraction), 1)
        border = np.concatenate([
            d[:bh, :].ravel(), d[-bh:, :].ravel(),
            d[:, :bw].ravel(), d[:, -bw:].ravel(),
        ])
        return float(np.mean(np.isfinite(border) & (border > 1e-4)))

    # -- 0008: resolve close scores with motion consistency / exposure ----
    def _tie_break_consistency(self, frames: Sequence[Frame], pos: int) -> float:
        if len(frames) < 2:
            return 1.0
        ref = frames[pos]
        scores = []
        for j, other in enumerate(frames):
            if j == pos:
                continue
            exp_pen = abs(other.exposure_ev - ref.exposure_ev)
            time_pen = abs(other.timestamp - ref.timestamp)
            scores.append(1.0 / (1.0 + exp_pen + time_pen))
        return float(np.mean(scores))

    # -- 0009: detect duplicate captures by hash --------------------------
    def _is_duplicate(self, frame: Frame, seen_hashes: set) -> bool:
        h = frame.sha256 or hashlib.sha256(np.ascontiguousarray(frame.data).tobytes()).hexdigest()
        if h in seen_hashes:
            return True
        seen_hashes.add(h)
        return False

    # -- 0010: return ranked anchors with reason codes -------------------
    def score_frame(
        self,
        frame: Frame,
        roi: Optional[tuple],
        frames: Sequence[Frame],
        *,
        position: Optional[int] = None,
    ) -> AnchorScore:
        reasons = []
        eligible = True

        if not np.isfinite(frame.data).all():
            eligible = False
            reasons.append(ReasonCode("NON_FINITE_DATA", "frame contains NaN or Inf"))

        sat = self._saturated_fraction(frame) if eligible else 1.0
        if sat > 0.25:
            eligible = False
            reasons.append(ReasonCode("EXCLUDED_SATURATION", f"saturated={sat:.3f}"))

        cov = self._support_coverage(frame)
        if cov < self.min_support_coverage:
            eligible = False
            reasons.append(ReasonCode("EXCLUDED_OCCLUSION", f"coverage={cov:.3f}"))

        sharp = self._noise_normalized_sharpness(frame)
        mfreq = self._multi_frequency_contrast(frame)
        dom, comb = self._orientation_response(frame)
        aniso = (dom / comb) if comb > 0 else 0.0
        # Penalize strong directional shake instead of rewarding anisotropy
        isotropy = max(0.0, 1.0 - max(0.0, aniso - 0.5))
        if aniso > self.max_anisotropy_ratio:
            reasons.append(ReasonCode("DIRECTIONAL_SHAKE", f"anisotropy={aniso:.3f}"))

        roi_p = self._roi_priority(frame, roi)
        border = self._border_retention(frame)
        if position is None:
            position = next((k for k, f in enumerate(frames) if f.index == frame.index), 0)
        tie = self._tie_break_consistency(frames, position)

        total = (
            0.30 * sharp
            + 0.25 * mfreq
            + 0.10 * isotropy
            + 0.15 * roi_p
            + 0.10 * border
            + 0.10 * tie
        )
        if not eligible:
            total *= 0.25

        return AnchorScore(
            index=frame.index,
            total=float(total),
            components={
                "noise_normalized_sharpness": sharp,
                "multi_frequency_contrast": mfreq,
                "orientation_anisotropy": aniso,
                "isotropy_score": isotropy,
                "roi_priority": roi_p,
                "border_retention": border,
                "tie_break_consistency": tie,
                "saturation_fraction": sat,
                "support_coverage": cov,
            },
            reasons=reasons,
            eligible=eligible,
        )

    def select(
        self,
        frames: Sequence[Frame],
        roi: Optional[tuple] = None,
        manual_override: Optional[int] = None,
    ) -> SelectionResult:
        if not frames:
            raise ValueError("At least one frame is required")
        seen_hashes: set = set()
        seen_indices: set = set()
        scored = []
        for pos, f in enumerate(frames):
            dup_hash = self._is_duplicate(f, seen_hashes)
            dup_idx = f.index in seen_indices
            seen_indices.add(f.index)
            s = self.score_frame(f, roi, frames, position=pos)
            if dup_hash:
                s.reasons.append(ReasonCode("DUPLICATE_CAPTURE", "hash match"))
                s.eligible = False
                s.total *= 0.1
            elif dup_idx:
                s.reasons.append(ReasonCode("DUPLICATE_SEQUENCE", "sequence index match"))
                s.eligible = False
                s.total *= 0.1
            scored.append(s)

        # Eligible frames always outrank ineligible ones
        ranked = sorted(scored, key=lambda s: (s.eligible, s.total), reverse=True)

        chosen = None
        if manual_override is not None:
            for s in ranked:
                if s.index == manual_override and s.eligible:
                    chosen = manual_override
                    break
        if chosen is None and ranked:
            chosen = ranked[0].index

        manifest = {
            "chosen_index": chosen,
            "ranking": [
                {
                    "index": s.index,
                    "total": s.total,
                    "eligible": s.eligible,
                    "reasons": [r.code for r in s.reasons],
                }
                for s in ranked
            ],
            "policy": "M001 host contract; not camera-verified",
            "physical_verified": False,
        }
        return SelectionResult(ranked=ranked, chosen_index=chosen, manifest=manifest)


def _make_burst(n=8, h=96, w=128, seed=0):
    rng = np.random.default_rng(seed)
    y, x = np.indices((h, w), dtype=np.float32)
    # Structured sharp scene (checkerboard + slanted edge)
    scene = 0.5 + 0.25 * np.tanh((x - 0.25 * y - w * 0.4) / 2.0)
    scene += 0.12 * np.sin(0.35 * x) * np.cos(0.35 * y)
    scene = np.clip(scene, 0.05, 0.90).astype(np.float32)
    frames = []
    for i in range(n):
        d = scene.copy()
        if i == 3:
            # Frame 3 is the true sharp frame; others are slightly softened
            pass
        elif i == 5:
            d = np.clip(d * 3.0, 0.0, 1.0)
        elif i == 6:
            pass
        else:
            # Edge-padded box blur proxy to degrade sharpness without wrap-around edges
            p = np.pad(d, 1, mode="edge")
            d = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        d = np.clip(d + rng.normal(0, 0.004, size=(h, w)).astype(np.float32), 0.0, 1.0)
        if i == 6:
            d[: h // 2, :] = 0.0
        frames.append(Frame(
            index=i,
            data=d,
            sha256=hashlib.sha256(f"f{i}".encode()).hexdigest(),
            exposure_ev=0.0,
            timestamp=float(i),
        ))
    return frames


def run_m001_acceptance():
    frames = _make_burst()
    sel = AlphaReferenceSelector(noise_sigma=0.01)
    result = sel.select(frames, roi=(16, 80, 32, 96))
    return result.chosen_index == 3


if __name__ == "__main__":
    raise SystemExit(0 if run_m001_acceptance() else 1)
