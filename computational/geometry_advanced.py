"""Advanced universal registration, optical flow, and geometry helpers (Group B, #18-#30).

Reuses OpenCV primitives cleanly with deterministic host-testable contracts.
"""
import cv2
import numpy as np


def dense_flow_fallback(reference_gray, source_gray, *, max_flow_px=16.0):
    """Coarse-to-fine dense optical flow fallback returning (warped_source, flow, valid_mask) (#18)."""
    ref_u8 = reference_gray.astype(np.uint8) if reference_gray.dtype == np.uint8 else np.clip(
        reference_gray / 256.0, 0, 255).astype(np.uint8)
    src_u8 = source_gray.astype(np.uint8) if source_gray.dtype == np.uint8 else np.clip(
        source_gray / 256.0, 0, 255).astype(np.uint8)
    flow = cv2.calcOpticalFlowFarneback(
        ref_u8, src_u8, None,
        pyr_scale=0.5, levels=3, winsize=15,
        iterations=3, poly_n=5, poly_sigma=1.2, flags=0,
    )
    h, w = ref_u8.shape
    grid_x, grid_y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    map_x = grid_x + flow[..., 0]
    map_y = grid_y + flow[..., 1]
    mag = np.hypot(flow[..., 0], flow[..., 1])
    valid = (map_x >= 0) & (map_x <= w - 1) & (map_y >= 0) & (map_y <= h - 1) & (mag <= max_flow_px)
    warped = cv2.remap(source_gray, map_x, map_y, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return warped, flow, valid


def piecewise_affine_mesh_warp(source, src_pts, dst_pts, output_shape):
    """Delaunay-triangulated piecewise-affine warp with per-triangle validity mask (#20)."""
    h, w = output_shape[:2]
    src_pts = np.asarray(src_pts, dtype=np.float32)
    dst_pts = np.asarray(dst_pts, dtype=np.float32)
    if len(src_pts) < 4 or src_pts.shape != dst_pts.shape:
        raise ValueError("Need >= 4 matching (src_pts, dst_pts) pairs")
    subdiv = cv2.Subdiv2D((0, 0, w, h))
    pt_to_idx = {}
    for i, (x, y) in enumerate(dst_pts):
        if 0.0 <= x < w and 0.0 <= y < h:
            subdiv.insert((float(x), float(y)))
            pt_to_idx[(round(float(x), 2), round(float(y), 2))] = i
    warped = np.zeros((h, w) + source.shape[2:], dtype=source.dtype)
    mask = np.zeros((h, w), dtype=bool)
    for tri in subdiv.getTriangleList():
        coords = [(round(float(tri[2 * k]), 2), round(float(tri[2 * k + 1]), 2)) for k in range(3)]
        if any(c not in pt_to_idx for c in coords):
            continue
        idxs = [pt_to_idx[c] for c in coords]
        t_src = src_pts[idxs]
        t_dst = dst_pts[idxs]
        area_src = triangle_signed_area(t_src)
        area_dst = triangle_signed_area(t_dst)
        if abs(area_src) < 1.0 or abs(area_dst) < 1.0 or (area_src * area_dst <= 0.0):
            continue
        r_dst = cv2.boundingRect(t_dst)
        x0, y0, rw, rh = r_dst
        if rw <= 0 or rh <= 0 or x0 < 0 or y0 < 0 or x0 + rw > w or y0 + rh > h:
            continue
        r_src = cv2.boundingRect(t_src)
        sx0, sy0, srw, srh = r_src
        if srw <= 0 or srh <= 0 or sx0 < 0 or sy0 < 0 or sx0 + srw > source.shape[1] or sy0 + srh > source.shape[0]:
            continue
        t_src_rel = t_src - np.array([sx0, sy0], dtype=np.float32)
        t_dst_rel = t_dst - np.array([x0, y0], dtype=np.float32)
        m = cv2.getAffineTransform(t_src_rel, t_dst_rel)
        patch = cv2.warpAffine(source[sy0:sy0 + srh, sx0:sx0 + srw], m, (rw, rh),
                               flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        tri_mask = np.zeros((rh, rw), dtype=np.uint8)
        cv2.fillConvexPoly(tri_mask, np.int32(np.rint(t_dst_rel)), 1)
        keep = tri_mask.astype(bool)
        warped[y0:y0 + rh, x0:x0 + rw][keep] = patch[keep]
        mask[y0:y0 + rh, x0:x0 + rw][keep] = True
    return warped, mask


def fit_radial_distortion(src_pts, dst_pts, image_shape):
    """Fit a single-term radial distortion coefficient k1 from correspondences (#22)."""
    h, w = image_shape[:2]
    cx, cy = w * 0.5, h * 0.5
    norm = max(w, h) * 0.5
    s = (np.asarray(src_pts, dtype=np.float64) - [cx, cy]) / norm
    d = (np.asarray(dst_pts, dtype=np.float64) - [cx, cy]) / norm
    r2 = np.sum(s * s, axis=1)
    # Solve d - s = k1 * (r2[:, None] * s) in least squares
    basis = (r2[:, None] * s).ravel()
    target = (d - s).ravel()
    denom = float(np.dot(basis, basis))
    if denom <= 1e-12:
        return 0.0
    return float(np.dot(basis, target) / denom)


def psf_width_ratio(reference_gray, aligned_gray):
    """Estimate relative local sharpness/PSF ratio using Sobel/Laplacian ratio (#24)."""
    rg = reference_gray.astype(np.float32)
    sg = aligned_gray.astype(np.float32)
    r_grad = float(np.mean(np.abs(cv2.Sobel(rg, cv2.CV_32F, 1, 0))) + np.mean(np.abs(cv2.Sobel(rg, cv2.CV_32F, 0, 1))))
    s_grad = float(np.mean(np.abs(cv2.Sobel(sg, cv2.CV_32F, 1, 0))) + np.mean(np.abs(cv2.Sobel(sg, cv2.CV_32F, 0, 1))))
    r_lap = float(np.mean(np.abs(cv2.Laplacian(rg, cv2.CV_32F))))
    s_lap = float(np.mean(np.abs(cv2.Laplacian(sg, cv2.CV_32F))))
    # Width ~ grad / laplacian (larger = softer/wider PSF)
    r_w = r_grad / max(r_lap, 1e-6)
    s_w = s_grad / max(s_lap, 1e-6)
    return float(s_w / max(r_w, 1e-6))


def mutual_information_score(a, b, *, bins=32):
    """Compute exposure-invariant mutual information between two arrays (#27)."""
    x = np.asarray(a, dtype=np.float64).ravel()
    y = np.asarray(b, dtype=np.float64).ravel()
    hist, _, _ = np.histogram2d(x, y, bins=bins)
    total = float(hist.sum())
    if total <= 0.0:
        return 0.0
    pxy = hist / total
    px = pxy.sum(axis=1, keepdims=True)
    py = pxy.sum(axis=0, keepdims=True)
    nz = pxy > 0.0
    denom = px * py
    return float(np.sum(pxy[nz] * np.log(pxy[nz] / np.maximum(denom[nz], 1e-18))))


def refine_keypoints_subpixel(gray_u8, points, *, win_size=(5, 5)):
    """Refine feature coordinates to sub-pixel precision via cornerSubPix (#28)."""
    pts = np.asarray(points, dtype=np.float32).reshape(-1, 1, 2)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.01)
    refined = cv2.cornerSubPix(gray_u8, pts.copy(), win_size, (-1, -1), criteria)
    return refined.reshape(-1, 2)


def find_seamline_mask(img_a, img_b, overlap):
    """Dynamic-programming minimum-error vertical seamline inside overlap (#29).

    Returns boolean mask selecting img_a on the left of the seam and img_b on the right.
    """
    diff = np.mean(np.abs(img_a.astype(np.float32) - img_b.astype(np.float32)), axis=-1) \
        if img_a.ndim == 3 else np.abs(img_a.astype(np.float32) - img_b.astype(np.float32))
    h, w = diff.shape
    penalty = np.where(overlap.astype(bool), diff, 1e9)
    cost = np.zeros_like(penalty, dtype=np.float64)
    back = np.zeros((h, w), dtype=np.int32)
    cost[0] = penalty[0]
    for y in range(1, h):
        prev = cost[y - 1]
        for x in range(w):
            lo = max(0, x - 1)
            hi = min(w, x + 2)
            idx = lo + int(np.argmin(prev[lo:hi]))
            cost[y, x] = penalty[y, x] + prev[idx]
            back[y, x] = idx
    seam_x = np.zeros(h, dtype=np.int32)
    seam_x[-1] = int(np.argmin(cost[-1]))
    for y in range(h - 2, -1, -1):
        seam_x[y] = back[y + 1, seam_x[y + 1]]
    xs = np.arange(w)[None, :]
    return xs <= seam_x[:, None]


def triangle_signed_area(tri):
    """Compute signed area of a 2D triangle to guard against mesh fold-over (#19)."""
    (x0, y0), (x1, y1), (x2, y2) = tri
    return 0.5 * float((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0))


def estimate_edge_angle_deg(patch):
    """Estimate dominant edge angle (degrees) via gradient structure tensor (#29)."""
    g = patch.astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    jxx = float(np.mean(gx * gx))
    jyy = float(np.mean(gy * gy))
    jxy = float(np.mean(gx * gy))
    # Dominant gradient direction
    theta_grad = 0.5 * np.arctan2(2.0 * jxy, jxx - jyy)
    # Edge tangent is perpendicular to gradient
    return float(np.degrees(theta_grad + np.pi * 0.5))


def multiband_blend(first, second, alpha, levels=4):
    """Blend Laplacian image bands with a Gaussian seam mask."""
    a, b, mask = np.asarray(first, np.float32), np.asarray(second, np.float32), np.asarray(alpha, np.float32)
    if (a.shape != b.shape or a.shape[:2] != mask.shape or not 1 <= levels <= 8
            or not np.isfinite(a).all() or not np.isfinite(b).all()
            or not np.isfinite(mask).all() or mask.min() < 0 or mask.max() > 1):
        raise ValueError("Invalid multiband inputs")
    bands = []
    for _ in range(levels):
        if min(a.shape[:2]) <= 4:
            break
        small_a, small_b = cv2.pyrDown(a), cv2.pyrDown(b)
        size = a.shape[1], a.shape[0]
        weight = mask[..., None] if a.ndim == 3 else mask
        bands.append(weight*(a-cv2.pyrUp(small_a, dstsize=size))
                     +(1-weight)*(b-cv2.pyrUp(small_b, dstsize=size)))
        a, b, mask = small_a, small_b, cv2.pyrDown(mask)
    weight = mask[..., None] if a.ndim == 3 else mask
    out = weight*a+(1-weight)*b
    for band in reversed(bands):
        out = cv2.pyrUp(out, dstsize=(band.shape[1], band.shape[0]))+band
    return out
