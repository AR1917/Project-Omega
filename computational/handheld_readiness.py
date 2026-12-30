"""Evidence-based desktop capture advice. Does not control or qualify hardware."""
import numpy as np


def shutter_limit(camera_px_per_second, subject_px_per_second, *, blur_px=.75):
    """Exposure ceiling from measured image-plane speeds, in seconds."""
    speeds = [camera_px_per_second, subject_px_per_second]
    if not np.isfinite([*speeds,blur_px]).all() or min(speeds)<0 or blur_px<=0:
        raise ValueError("Invalid motion measurement")
    speed = sum(speeds)
    return blur_px/speed if speed else None


def screen_row_drift(rows, residual_yx, *, min_gain_px=.15):
    """Compare constant and row-linear residuals using alternating held-out rows.

    A passing result indicates row-dependent error. Its cause may also be
    parallax, so this diagnostic never authorizes an image warp.
    """
    rows, residual = np.asarray(rows,float), np.asarray(residual_yx,float)
    if (rows.ndim!=1 or len(rows)<8 or residual.shape != (len(rows),2)
            or not np.isfinite(rows).all() or not np.isfinite(residual).all()
            or np.any(np.diff(rows)<=0) or not np.isfinite(min_gain_px) or min_gain_px<=0):
        raise ValueError("Need at least eight distinct ascending row measurements")
    design = np.column_stack([np.ones(len(rows)),(rows-rows[0])/(rows[-1]-rows[0])])
    holdout_scores = []
    for offset in (0,1):
        train = np.arange(len(rows))%2==offset
        coefficients = np.linalg.lstsq(design[train],residual[train],rcond=None)[0]
        errors = (residual[~train]-residual[train].mean(0),
                  residual[~train]-design[~train]@coefficients)
        holdout_scores.append([np.mean(np.sum(error**2,axis=1)) for error in errors])
    baseline, fitted = np.sqrt(np.mean(holdout_scores,axis=0))
    return dict(constant_rmse_px=float(baseline), row_linear_rmse_px=float(fitted),
                row_dependence_detected=bool(baseline-fitted>=min_gain_px))


def advise(report, *, min_eligible=.5, min_overlap=.5):
    """Suggest a review path from measured preview support and capture metadata."""
    mode = report["mode"]
    inputs = report["inputs"]
    pairs = report["pairs"]
    usable = [row for row in pairs if "error" not in row and row["overlap"]>=min_overlap]
    stable = [row for row in usable if row["eligible_fraction"]>=min_eligible]
    captures = [item["capture"] for item in inputs]

    def known(key):
        return all(meta.get(key) is not None for meta in captures)

    def matched(key):
        return known(key) and all(np.isclose(meta[key],captures[0][key]) for meta in captures)

    reasons = []
    recommendation = "reference_only"
    if len(usable) != len(pairs):
        reasons.append("One or more frames lack usable geometric overlap")
    if len(stable) != len(pairs):
        reasons.append("Preview support is insufficient for matched-frame fusion")
    if not all(matched(key) for key in ("aperture","focal_mm","iso","shutter_s")):
        reasons.append("Matched capture settings are missing or differ")
    if mode == "overlay":
        recommendation = "overlay_review" if usable else recommendation
    elif mode == "hdr":
        if len(usable)==len(pairs) and matched("aperture") and matched("focal_mm"):
            recommendation = "hdr_review"
            reasons.append("Confirm radiometric calibration and motion handling")
    elif mode == "focus":
        if len(usable)==len(pairs) and all(matched(key) for key in ("aperture","focal_mm","iso","shutter_s")):
            recommendation = "focus_review"
            if not known("focus_m"):
                reasons.append("Focus distance is unavailable. Confirm frame order manually")
    elif mode in ("nd","clean","trails") and not reasons:
        recommendation = "matched_stack_review"
    return dict(recommendation=recommendation, reference_index=0, eligible_auxiliary_frames=len(stable),
                reasons=reasons)


def focus_plane_map(frames, exposure, support, *, noise_dn, white):
    """Rank aligned monochrome patches across two scales with a noise floor.

    Returns -1 for indeterminate regions. Labels indicate frame index, not
    scene distance. Reference selection and fusion are separate operations.
    """
    import cv2
    images = np.asarray(frames)
    exposure = np.asarray(exposure,float)
    support = np.asarray(support)
    if (images.ndim!=3 or len(images)<2 or min(images.shape[1:])<9
            or exposure.shape!=(len(images),) or not np.isfinite(exposure).all()
            or np.any(exposure<=0) or support.shape!=images.shape or support.dtype!=bool
            or not np.isfinite(images).all() or not 0<noise_dn<white<=65535):
        raise ValueError("Invalid focus observations")
    ranked = []
    for image, ratio, mask in zip(images,exposure,support):
        valid = cv2.erode((mask & (image>=0) & (image<white)).astype(np.uint8),
                          np.ones((25,25),np.uint8)) != 0
        layer = image.astype(np.float32)/np.float32(ratio)
        score = np.zeros_like(layer)
        for scale in (1.,2.):
            response = cv2.Laplacian(cv2.GaussianBlur(layer,(0,0),scale),cv2.CV_32F)
            score += cv2.boxFilter(response**2,-1,(7,7))*scale**2
        score = np.maximum(0,score-(noise_dn/ratio)**2)
        ranked.append(np.where(valid,score,0))
    scores = np.stack(ranked)
    best = np.argmax(scores,axis=0)
    second, first = np.partition(scores,-2,axis=0)[-2:]
    margin = np.divide(first-second,first,out=np.zeros_like(first),where=first>0)
    return np.where((first>0)&(margin>=.15),best,-1),margin
