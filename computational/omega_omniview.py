"""M101-M111, M114-M117, M119 (OMG-HH-1001..1190): Conservative OmniView
multi-view correspondence, pose validation, visibility/occlusion, radiometry,
atlas coverage, explicit opt-in virtual-view guard, dynamic-subject protection,
and reprojection benchmark helpers.

Host-testable; never invents unseen scene content or claims physical verification.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M101: Wide-baseline correspondence
# ---------------------------------------------------------------------------

def filter_ratio_matches(dist_best, dist_second, *, ratio=0.75):
    """Lowe ratio test mask keeping unambiguous wide-baseline matches."""
    d1 = np.asarray(dist_best, dtype=np.float64)
    d2 = np.asarray(dist_second, dtype=np.float64)
    if d1.shape != d2.shape or not (0.0 < ratio < 1.0):
        raise ValueError("Expected matching distance arrays and ratio in (0, 1)")
    return np.isfinite(d1) & np.isfinite(d2) & (d1 >= 0.0) & (d2 > 0.0) & (d1 < ratio * d2)


def wide_baseline_inlier_ratio(inlier_mask):
    """Return fraction of inlier matches in [0, 1]."""
    m = np.asarray(inlier_mask, dtype=bool)
    return float(m.mean()) if m.size else 0.0


# ---------------------------------------------------------------------------
# M102: Camera pose recovery
# ---------------------------------------------------------------------------

def validate_rotation_matrix(R, *, tol=1e-4):
    """Verify R is a proper orthonormal 3x3 rotation matrix (det == +1)."""
    mat = np.asarray(R, dtype=np.float64)
    if mat.shape != (3, 3) or not np.isfinite(mat).all():
        return False
    ortho_err = float(np.max(np.abs(mat.T @ mat - np.eye(3))))
    det = float(np.linalg.det(mat))
    return ortho_err <= tol and abs(det - 1.0) <= tol


def sampson_error_ok(errors_px, *, max_p95_px=2.0):
    """Check epipolar Sampson residual p95 stays within max_p95_px."""
    e = np.asarray(errors_px, dtype=np.float64)
    if e.size == 0 or not np.isfinite(e).all():
        return False
    return float(np.percentile(np.abs(e), 95)) <= float(max_p95_px)


# ---------------------------------------------------------------------------
# M103: Object-centric geometry
# ---------------------------------------------------------------------------

def triangulation_angle_deg(ray_a, ray_b):
    """Angle in degrees between two 3D unit-normalized camera rays."""
    a = np.asarray(ray_a, dtype=np.float64)
    b = np.asarray(ray_b, dtype=np.float64)
    if a.shape != (3,) or b.shape != (3,):
        raise ValueError("Expected 3D ray vectors")
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    cos_t = float(np.clip(np.dot(a, b) / (na * nb), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_t)))


def depth_positive_fraction(depths):
    """Fraction of triangulated points passing cheirality (finite Z > 0)."""
    z = np.asarray(depths, dtype=np.float64)
    if z.size == 0:
        return 0.0
    return float(np.mean(np.isfinite(z) & (z > 0.0)))


# ---------------------------------------------------------------------------
# M104: Visibility and occlusion
# ---------------------------------------------------------------------------

def z_buffer_visibility_mask(rendered_depth, surface_depth, *, rel_tol=0.02):
    """Return True where surface_depth is visible (not occluded by closer geometry)."""
    r = np.asarray(rendered_depth, dtype=np.float64)
    s = np.asarray(surface_depth, dtype=np.float64)
    if r.shape != s.shape:
        raise ValueError("Depth map shape mismatch")
    valid = np.isfinite(r) & np.isfinite(s) & (r > 0.0) & (s > 0.0)
    return valid & (s <= r * (1.0 + max(0.0, float(rel_tol))))


# ---------------------------------------------------------------------------
# M105: Cross-distance detail
# ---------------------------------------------------------------------------

def cross_distance_scale_ratio_ok(dist_a, dist_b, *, max_ratio=2.5):
    """Reject cross-distance merges whose sampling-scale ratio exceeds max_ratio."""
    if not (np.isfinite(dist_a) and np.isfinite(dist_b) and dist_a > 0.0 and dist_b > 0.0):
        return False
    ratio = max(float(dist_a) / float(dist_b), float(dist_b) / float(dist_a))
    return ratio <= float(max_ratio)


# ---------------------------------------------------------------------------
# M106-M108: Surface RAW confidence, view-dependent appearance, radiometry
# ---------------------------------------------------------------------------

def surface_observation_confidence(n_views, mean_cos_incidence, *, min_views=2):
    """Combine view count and grazing-angle cosine into [0, 1] confidence."""
    if not np.isfinite(mean_cos_incidence) or n_views < min_views or mean_cos_incidence <= 0.0:
        return 0.0
    v_term = np.clip(float(n_views) / 4.0, 0.0, 1.0)
    c_term = np.clip(float(mean_cos_incidence), 0.0, 1.0)
    return float(v_term * c_term)


def specular_outlier_mask(view_values, *, z_thresh=3.0):
    """Flag view-dependent specular highlights deviating strongly from median."""
    arr = np.asarray(view_values, dtype=np.float64)
    if arr.size < 3 or not np.isfinite(arr).all():
        return np.zeros(arr.shape, dtype=bool)
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    scale = max(1.4826 * mad, 1e-6)
    return np.abs(arr - med) > float(z_thresh) * scale


def normalize_multiview_exposure(values, exposures_s):
    """Convert multi-view linear signals into common radiance (DN / second)."""
    vals = np.asarray(values, dtype=np.float64)
    exps = np.asarray(exposures_s, dtype=np.float64)
    if vals.shape != exps.shape or np.any(~np.isfinite(exps)) or np.any(exps <= 0.0):
        raise ValueError("Expected matching arrays with positive finite exposures")
    return vals / exps


# ---------------------------------------------------------------------------
# M109-M111: Texture atlas, virtual viewpoint opt-in, 360 coverage
# ---------------------------------------------------------------------------

def atlas_texel_utilization(occupied_mask):
    """Fraction of texture atlas texels actually filled by observed views."""
    m = np.asarray(occupied_mask, dtype=bool)
    return float(m.mean()) if m.size else 0.0


def virtual_view_export_allowed(*, opt_in=False, pose_valid=False, support_fraction=0.0, min_support=0.5):
    """Require explicit user opt-in, valid pose, and adequate real support."""
    return bool(opt_in and pose_valid and np.isfinite(support_fraction) and float(support_fraction) >= float(min_support))


def azimuth_coverage_fraction(angles_deg, *, bins=12):
    """Fraction of 360-degree azimuth bins covered by captured views."""
    if bins < 4:
        raise ValueError("bins must be >= 4")
    occ = np.zeros(bins, dtype=bool)
    for ang in angles_deg:
        if np.isfinite(ang):
            b = int(((float(ang) % 360.0) / 360.0) * bins) % bins
            occ[b] = True
    return float(occ.mean())


# ---------------------------------------------------------------------------
# M114-M117, M119: Provenance, architecture alignment, dynamic protection, stats
# ---------------------------------------------------------------------------

def multiview_layer_provenance(source_hashes, *, mode="omniview", virtual_view=False):
    """Build deterministic provenance metadata dict for a multi-view layer."""
    hashes = [str(h) for h in source_hashes]
    if not hashes or any(len(h) != 64 for h in hashes):
        raise ValueError("Expected non-empty list of 64-char SHA-256 hashes")
    return {
        "schema": 1,
        "mode": str(mode),
        "virtual_view": bool(virtual_view),
        "source_sha256": hashes,
        "physical_verified": False,
    }


def combine_view_confidence(confidences):
    """Conservative product-of-factors confidence clamped to [0, 1]."""
    arr = np.asarray(confidences, dtype=np.float64)
    if arr.size == 0 or not np.isfinite(arr).all():
        return 0.0
    return float(np.clip(np.prod(np.clip(arr, 0.0, 1.0)), 0.0, 1.0))


def manhattan_axis_alignment_error_deg(angle_deg):
    """Minimum angular error to the nearest 90-degree Manhattan axis."""
    if not np.isfinite(angle_deg):
        return 90.0
    rem = abs(float(angle_deg)) % 90.0
    return float(min(rem, 90.0 - rem))


def protect_dynamic_subjects(fused, anchor, dynamic_mask):
    """Replace dynamic regions strictly with anchor observation."""
    return np.where(np.asarray(dynamic_mask, dtype=bool), anchor, fused)


def multiview_reprojection_stats(errors_px):
    """Summarize reprojection residual median, p95, and max in pixels."""
    e = np.abs(np.asarray(errors_px, dtype=np.float64))
    if e.size == 0 or not np.isfinite(e).all():
        return {"median_px": float("inf"), "p95_px": float("inf"), "max_px": float("inf")}
    return {
        "median_px": float(np.median(e)),
        "p95_px": float(np.percentile(e, 95)),
        "max_px": float(np.max(e)),
    }
