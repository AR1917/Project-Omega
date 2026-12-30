"""M061-M063, M065-M075 (OMG-HH-0601..0750): Panorama graph & DP seams,
non-destructive linear photo layer graph (schema/masks/compositing/undo-redo),
color calibration, WB consistency, highlight ratio recovery, monotonic tone
mapping, moire energy metric, and float64 shadow accumulation check.
"""
from __future__ import annotations

from collections import deque
import numpy as np


# ---------------------------------------------------------------------------
# M061-M063: Panorama graph, DP seamline, and cylindrical projection
# ---------------------------------------------------------------------------

def build_panorama_graph(node_count, edges, *, min_overlap=0.05):
    """Build undirected adjacency graph keeping only valid edges >= min_overlap."""
    if node_count < 1:
        raise ValueError("node_count must be >= 1")
    adj = {i: [] for i in range(int(node_count))}
    for src, dst, overlap in edges:
        if 0 <= src < node_count and 0 <= dst < node_count and src != dst:
            if np.isfinite(overlap) and float(overlap) >= float(min_overlap):
                adj[src].append((dst, float(overlap)))
                adj[dst].append((src, float(overlap)))
    return adj


def graph_connected(adj, start=0):
    """Return True if all nodes in adjacency dict are reachable from start."""
    if not adj or start not in adj:
        return False
    seen = {start}
    q = deque([start])
    while q:
        node = q.popleft()
        for nbr, _ in adj[node]:
            if nbr not in seen:
                seen.add(nbr)
                q.append(nbr)
    return len(seen) == len(adj)


def min_error_seam_path(cost_map):
    """Find minimum-cost vertical seam path (length H of column indices)."""
    cost = np.asarray(cost_map, dtype=np.float64)
    if cost.ndim != 2 or min(cost.shape) < 2 or not np.isfinite(cost).all():
        raise ValueError("Expected finite 2D cost map >= 2x2")
    h, w = cost.shape
    dp = cost.copy()
    back = np.zeros((h, w), dtype=np.int32)
    for y in range(1, h):
        for x in range(w):
            lo = max(0, x - 1)
            hi = min(w, x + 2)
            rel = int(np.argmin(dp[y - 1, lo:hi]))
            dp[y, x] += dp[y - 1, lo + rel]
            back[y, x] = lo + rel
    path = np.zeros(h, dtype=np.int32)
    path[-1] = int(np.argmin(dp[-1]))
    for y in range(h - 2, -1, -1):
        path[y] = back[y + 1, path[y + 1]]
    return path


def cylindrical_warp_coords(shape, focal_px):
    """Compute inverse-mapped (y_src, x_src) cylindrical coordinates."""
    h, w = int(shape[0]), int(shape[1])
    if not (np.isfinite(focal_px) and focal_px > 0):
        raise ValueError("focal_px must be positive finite")
    cy, cx = (h - 1.0) / 2.0, (w - 1.0) / 2.0
    yy, xx = np.indices((h, w), dtype=np.float64)
    theta = (xx - cx) / float(focal_px)
    x_src = cx + float(focal_px) * np.tan(theta)
    y_src = cy + (yy - cy) / np.maximum(np.cos(theta), 1e-6)
    return y_src, x_src


# ---------------------------------------------------------------------------
# M065-M069: Non-destructive linear photo layer graph
# ---------------------------------------------------------------------------

class LayerProject:
    """Non-destructive layer project with immutable source ref and undo/redo history."""

    def __init__(self, source_sha256, *, schema=1):
        if not source_sha256 or not isinstance(source_sha256, str):
            raise ValueError("source_sha256 required")
        self.schema = int(schema)
        self.source_sha256 = source_sha256
        self._layers = []
        self._redo_stack = []

    @property
    def layers(self):
        return list(self._layers)

    def add_layer(self, layer_type, params=None, *, mask_name=None, label="science"):
        if label not in ("science", "creative_derivative"):
            raise ValueError("label must be 'science' or 'creative_derivative'")
        node = {
            "type": str(layer_type),
            "params": dict(params or {}),
            "mask": mask_name,
            "label": label,
        }
        self._layers.append(node)
        self._redo_stack.clear()
        return node

    def undo(self):
        if not self._layers:
            return None
        node = self._layers.pop()
        self._redo_stack.append(node)
        return node

    def redo(self):
        if not self._redo_stack:
            return None
        node = self._redo_stack.pop()
        self._layers.append(node)
        return node

    def to_dict(self):
        return {
            "schema": self.schema,
            "source_sha256": self.source_sha256,
            "layers": self.layers,
        }


def intersect_validity_mask(user_mask, valid_mask):
    """Ensure user masks never introduce invalid/occluded pixels."""
    u = np.clip(np.asarray(user_mask, dtype=np.float64), 0.0, 1.0)
    v = np.asarray(valid_mask, dtype=bool)
    if u.shape != v.shape:
        raise ValueError("Mask shape mismatch")
    return np.where(v, u, 0.0)


def composite_linear_layer(base, layer, mask, *, mode="normal"):
    """Composite linear layer over base using [0, 1] mask."""
    b = np.asarray(base, dtype=np.float64)
    l = np.asarray(layer, dtype=np.float64)
    m = np.clip(np.asarray(mask, dtype=np.float64), 0.0, 1.0)
    if b.shape != l.shape:
        raise ValueError("base and layer shapes must match")
    if m.ndim == b.ndim - 1:
        m = m[..., None]
    if mode == "normal":
        blended = l
    elif mode == "multiply":
        blended = b * l
    elif mode == "screen":
        blended = 1.0 - (1.0 - b) * (1.0 - l)
    elif mode == "add":
        blended = b + l
    else:
        raise ValueError(f"Unsupported blend mode: {mode}")
    return (1.0 - m) * b + m * blended


def apply_exposure_adjustment(linear_rgb, ev):
    """Apply linear-light exposure gain 2**ev."""
    if not np.isfinite(ev):
        raise ValueError("ev must be finite")
    return np.maximum(np.asarray(linear_rgb, dtype=np.float64) * (2.0 ** float(ev)), 0.0)


# ---------------------------------------------------------------------------
# M070-M075: Color, WB, highlight recovery, tone, moire, precision
# ---------------------------------------------------------------------------

def apply_color_matrix_3x3(rgb, matrix):
    """Apply finite 3x3 color transform to linear RGB array."""
    arr = np.asarray(rgb, dtype=np.float64)
    m = np.asarray(matrix, dtype=np.float64)
    if arr.ndim != 3 or arr.shape[2] != 3 or m.shape != (3, 3) or not np.isfinite(m).all():
        raise ValueError("Expected (H, W, 3) RGB and finite 3x3 matrix")
    return np.einsum("ij,...j->...i", m, arr)


def normalize_wb_gains(gains_rgb):
    """Normalize RGB WB multipliers so green == 1.0."""
    g = np.asarray(gains_rgb, dtype=np.float64)
    if g.shape != (3,) or not np.isfinite(g).all() or np.any(g <= 0.0):
        raise ValueError("Expected 3 positive finite WB gains")
    return g / g[1]


def reconstruct_clipped_highlights_ratio(rgb, *, clip_level=16383.0):
    """Propagate unclipped channel energy into clipped R/B using green anchor when safe."""
    arr = np.asarray(rgb, dtype=np.float64).copy()
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("Expected (H, W, 3) RGB")
    g = arr[..., 1]
    g_ok = g < clip_level
    for ch in (0, 2):
        clipped = arr[..., ch] >= clip_level
        mask = clipped & g_ok
        if np.any(mask):
            arr[..., ch] = np.where(mask, np.maximum(arr[..., ch], g), arr[..., ch])
    return arr


def filmic_rolloff_monotonic(x, *, shoulder=1.0):
    """Strictly monotonic x / (1 + x / shoulder) tone rolloff for x >= 0."""
    if not (np.isfinite(shoulder) and shoulder > 0.0):
        raise ValueError("shoulder must be positive finite")
    v = np.maximum(np.asarray(x, dtype=np.float64), 0.0)
    return v / (1.0 + v / float(shoulder))


def chroma_moire_energy(rgb):
    """Measure high-frequency chroma difference RMS energy."""
    arr = np.asarray(rgb, dtype=np.float64)
    if arr.ndim != 3 or arr.shape[2] != 3 or min(arr.shape[:2]) < 4:
        raise ValueError("Expected (H, W, 3) RGB >= 4x4")
    rg = arr[..., 0] - arr[..., 1]
    bg = arr[..., 2] - arr[..., 1]
    drg = np.diff(rg, axis=1)
    dbg = np.diff(bg, axis=1)
    return float(np.sqrt(0.5 * (np.mean(drg ** 2) + np.mean(dbg ** 2))))


def float64_shadow_accumulation_error(values):
    """Compare float32 vs float64 summation error on shadow DN values."""
    arr = np.asarray(values, dtype=np.float64)
    exact = float(np.sum(arr))
    f32 = float(np.sum(arr.astype(np.float32)))
    return abs(f32 - exact)
