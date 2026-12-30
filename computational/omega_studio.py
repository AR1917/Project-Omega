"""Offline experimental stacking of scene-linear RGB data on the reference canvas."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import warnings

import cv2
import numpy as np
import tifffile

if __package__:
    from .focus_stack import align_breathing, fuse
    from .handheld_overlay import compare_transforms
    from .real_pair_overlay import decode
else:
    from focus_stack import align_breathing, fuse
    from handheld_overlay import compare_transforms
    from real_pair_overlay import decode


if __package__:
    from .atomic_output import publish_directory
    from .studio_preflight import capture_header, check_budget, review_pair, write_review
    from .handheld_readiness import advise
else:
    from atomic_output import publish_directory
    from studio_preflight import capture_header, check_budget, review_pair, write_review
    from handheld_readiness import advise


def read(path):
    a = decode(path) if path.suffix.lower() == ".arw" else tifffile.imread(path)
    if a.ndim != 3 or a.shape[2] != 3:
        raise ValueError("Supply linear RGB uint16 or float32 TIFFs, or ARWs")
    if a.dtype == np.uint16:
        return a
    if np.issubdtype(a.dtype, np.floating):
        if not np.isfinite(a).all():
            raise ValueError("Floating-point input contains non-finite values")
        return a.astype(np.float32, copy=False)
    raise ValueError("Supply linear RGB uint16 or float32 TIFFs, or ARWs")


def _validate_transform(transform, src_shape, dst_shape, *, max_cond=1e4):
    if not np.isfinite(transform).all():
        raise ValueError("Degenerate full-resolution transform")
    lin = transform[:2, :2]
    det = float(np.linalg.det(lin))
    if det <= 1e-8:
        raise ValueError("Mirror flip or degenerate transform")
    cond = float(np.linalg.cond(lin))
    if not np.isfinite(cond) or cond > max_cond:
        raise ValueError("Ill-conditioned transform")
    sh, sw = src_shape[:2]
    src_corners = np.array([[0.0, 0.0, 1.0], [sw - 1.0, 0.0, 1.0], [0.0, sh - 1.0, 1.0], [sw - 1.0, sh - 1.0, 1.0]])
    w_src = src_corners @ transform[2, :]
    if np.any(w_src <= 1e-6):
        raise ValueError("Perspective denominator crosses zero")
    dh, dw = dst_shape[:2]
    try:
        inv_t = np.linalg.inv(transform)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Singular transform") from exc
    dst_corners = np.array([[0.0, 0.0, 1.0], [dw - 1.0, 0.0, 1.0], [0.0, dh - 1.0, 1.0], [dw - 1.0, dh - 1.0, 1.0]])
    w_dst = dst_corners @ inv_t[2, :]
    if np.any(w_dst <= 1e-6):
        raise ValueError("Inverse perspective denominator crosses zero")


def register(ref, src, *, min_overlap=0.05, max_cond=1e4):
    def preview(a):
        h, w = a.shape[:2]
        s = min(1, 1500/max(w, h))
        small = cv2.resize(a, (round(w*s), round(h*s)), interpolation=cv2.INTER_AREA)
        sy, sx = small.shape[0]/h, small.shape[1]/w
        matrix = np.array([[sx, 0, (sx-1)/2], [0, sy, (sy-1)/2], [0, 0, 1]])
        gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
        return np.sqrt(np.maximum(gray.astype(float), 0.0)).clip(0, 255).astype(np.uint8), matrix
    a, ra = preview(ref)
    b, sb = preview(src)
    stats = compare_transforms(a, b, grid=(4, 4, 80), cross_check=True)
    model = stats["best_model"]
    if model is None:
        raise ValueError("No reliable global transform")
    m = np.array(stats["models"][model]["matrix"])
    if m.shape not in ((2, 3), (3, 3)) or not np.isfinite(m).all():
        raise ValueError("Degenerate global transform")
    if m.shape == (2, 3):
        m = np.vstack((m, [0, 0, 1]))
    elif abs(m[2, 2]) > 1e-12:
        m = m / m[2, 2]
    else:
        raise ValueError("Degenerate homography")
    transform = np.linalg.solve(ra, m @ sb)
    _validate_transform(transform, src.shape, ref.shape, max_cond=max_cond)
    size = ref.shape[1], ref.shape[0]
    valid = cv2.warpPerspective(np.ones(src.shape[:2], np.float32), transform, size) >= 1
    overlap = float(valid.mean())
    if not valid.any() or overlap < min_overlap:
        raise ValueError("Insufficient overlap")
    return cv2.warpPerspective(src, transform, size), valid, dict(
        model=model, transform=transform.tolist(), overlap=overlap)


def _saturation_ceiling(image):
    """Infer the integer clipping ceiling from dtype and observed full-scale pixels."""
    if not np.issubdtype(image.dtype, np.integer):
        return 65000.0
    if image.dtype == np.uint8:
        return 255.0
    info = np.iinfo(image.dtype)
    if info.max <= 0:
        return 65000.0
    # RAW frames are frequently 10/12/14-bit samples stored in uint16. Treat the
    # largest full-scale value actually present as the clipping ceiling so 14-bit
    # highlights are not mistaken for unclipped data below the 16-bit maximum.
    for ceiling in (65535, 16383, 4095, 1023):
        if ceiling <= info.max and np.any(image == ceiling):
            return float(ceiling)
    return float(min(info.max, 65535))


def combine(images, masks, mode, exposures=None, *, confidence=None,
            defect_masks=None, return_confidence=False, smooth_depth=False, durations=None):
    """Process aligned strips including a halo for focus scoring.

    Unsupported samples are excluded from scoring and fusion. Regions with no
    valid observation in any frame retain the reference frame instead of NaN.
    """
    if not images or len(images) != len(masks):
        raise ValueError("Provide at least one image and one mask per image")
    ref = images[0]
    if (ref.ndim != 3 or ref.shape[2] != 3 or not np.issubdtype(ref.dtype, np.number)
            or any(a.shape != ref.shape or a.dtype != ref.dtype for a in images)
            or any(m.shape != ref.shape[:2] or m.dtype != bool for m in masks)):
        raise ValueError("Expected matched RGB images and boolean support masks")
    if mode == 'hdr' and (exposures is None or len(exposures) != len(images)
                          or not np.isfinite(exposures).all() or min(exposures) <= 0):
        raise ValueError("HDR needs one positive relative exposure per frame")
    if exposures is not None and (np.shape(exposures) != (len(images),)
                                  or not np.isfinite(exposures).all() or min(exposures) <= 0):
        raise ValueError("Expected positive finite exposure ratios")
    for maps, is_defect in ((confidence, False), (defect_masks, True)):
        if maps is not None and (len(maps) != len(images) or any(
                a.shape != ref.shape[:2] or
                (a.dtype != bool if is_defect else
                 (not np.isfinite(a).all() or a.min() < 0 or a.max() > 1))
                for a in maps)):
            raise ValueError("Invalid confidence or defect map")
    if mode == 'clean' and len(images) < 3:
        raise ValueError("Clean plate needs three or more frames")
    time_weights = None
    if durations is not None:
        duration = np.asarray(durations, float)
        if (mode != "nd" or duration.shape != (len(images),)
                or not np.isfinite(duration).all() or np.any(duration <= 0)):
            raise ValueError("ND integration needs a positive duration per frame")
        time_weights = (duration / duration.max()).astype(np.float32)
        if np.any(time_weights == 0):
            raise ValueError("Duration ratios exceed supported precision")
    out = np.empty_like(ref, dtype=np.float32)
    confidence_out = np.zeros(ref.shape[:2], np.float32) if return_confidence else None
    ratios = (np.asarray(exposures, np.float64) / exposures[0]).astype(np.float32) if exposures is not None else None
    if ratios is not None and (not np.isfinite(ratios).all() or np.any(ratios <= 0)):
        raise ValueError("Exposure ratio outside float32 range")
    ceilings = np.asarray([_saturation_ceiling(image) for image in images], dtype=np.float32)
    for start in range(0, len(ref), 128):
        top = max(0, start-16)
        roi = slice(top, start+144)
        stack = np.stack([a[roi] for a in images]).astype(np.float32)
        valid = np.stack([m[roi] for m in masks])[..., None]
        if defect_masks is not None:
            valid &= ~np.stack([m[roi] for m in defect_masks])[..., None]
        weight = valid.astype(np.float32)
        if confidence is not None:
            weight *= np.stack([m[roi] for m in confidence])[..., None]
            valid &= weight > 0
        if ratios is not None and mode in ("nd", "clean", "focus"):
            stack /= ratios[:, None, None, None]
        valid &= np.isfinite(stack).all(axis=-1, keepdims=True)
        weight = np.where(valid, weight, 0)
        if time_weights is not None:
            weight *= time_weights[:, None, None, None]
        support = valid.sum(axis=0)
        safe_stack = np.where(valid, stack, 0.0)
        denominator = weight.sum(0)
        mean_valid = np.divide((safe_stack*weight).sum(0), denominator, out=stack[0].copy(),
                               where=denominator > 0)
        fallback = np.where(valid[0], stack[0], np.where(support > 0, mean_valid, stack[0]))
        nan_stack = np.where(valid, stack, np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            if mode == 'focus':
                scored = [np.where(valid[i], stack[i], fallback)
                          for i in range(len(stack))]
                patch = fuse(scored, confidence=weight[...,0], smooth_depth=smooth_depth)
                interior = cv2.erode(valid.all(0).squeeze(-1).astype(np.uint8), np.ones((13,13), np.uint8))
                patch[interior == 0] = fallback[interior == 0]
            elif mode == 'clean':
                if confidence is None:
                    median = np.nanmedian(nan_stack, axis=0)
                else:
                    safe = np.where(valid, stack, np.inf)
                    order = np.argsort(safe, axis=0)
                    sorted_values = np.take_along_axis(safe, order, axis=0)
                    ranked_weight = np.take_along_axis(np.broadcast_to(weight, stack.shape), order, axis=0)
                    midway = (np.cumsum(ranked_weight, axis=0) >= .5*denominator).argmax(0)
                    median = np.take_along_axis(sorted_values, midway[None], axis=0)[0]
                patch = np.where(support >= 3, median, fallback)
            elif mode == 'nd':
                patch = np.where(support > 0, mean_valid, fallback)
            elif mode == 'trails':
                channel_support = valid.sum(axis=-1)
                brightness = np.divide(safe_stack.sum(-1), np.maximum(channel_support, 1))
                brightness[channel_support == 0] = -1
                ranked = np.where(valid, stack, fallback)
                patch = np.take_along_axis(ranked, brightness.argmax(0)[None,...,None], axis=0)[0]
            elif mode == 'hdr':
                radiometric = ratios[:, None, None, None]
                linear = nan_stack/radiometric
                usable = valid & (stack < ceilings[:, None, None, None]).all(-1, keepdims=True)
                agreement = (abs(linear-stack[0]) <= 128+.08*stack[0]).all(-1, keepdims=True)
                weights = np.where(usable & (agreement | ~usable[0]), radiometric, 0)
                patch = np.divide(np.nansum(linear*weights, axis=0), weights.sum(0),
                                  out=fallback.copy(), where=weights.sum(0)>0)
            else:
                raise ValueError("Unknown mode")
        out[start:start+128] = patch[start-top:start-top+128]
        if confidence_out is not None:
            total_weight = len(images) if time_weights is None else time_weights.sum()
            confidence_out[start:start+128] = (denominator[..., 0]/total_weight)[start-top:start-top+128]
        if not np.isfinite(out[start:start+128]).all():
            raise ValueError("Stack produced nonfinite output")
    return (out, confidence_out) if return_confidence else out


def diversity(shifts):
    """Fractional x/y offset diversity, an upper bound on sampling opportunities."""
    phases = np.mod(np.asarray(shifts, float), 1)
    if phases.ndim != 2 or phases.shape[1] != 2 or not np.isfinite(phases).all():
        raise ValueError("Expected finite xy offsets")
    basis = np.exp(2j*np.pi*phases @ np.array([[0,1,0,1],[0,0,1,1]]))
    rank = int(np.linalg.matrix_rank(basis))
    return dict(rank=rank, condition=float(np.linalg.cond(basis)) if rank == 4 else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["overlay","focus","clean","nd","trails","hdr"])
    parser.add_argument("target", type=Path)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--focus-breathing", action="store_true")
    parser.add_argument("--smooth-depth", action="store_true")
    parser.add_argument("--aligned", action="store_true", help="Inputs already share pixel coordinates")
    parser.add_argument("--exposures", nargs="+", type=float)
    parser.add_argument("--durations", nargs="+", type=float,
                        help="Observed integration durations in seconds for ND averaging")
    parser.add_argument("--min-overlap", type=float, default=.05)
    parser.add_argument("--max-cond", type=float, default=1e4)
    parser.add_argument("--confidence", type=Path, nargs="+", help="Aligned float maps in [0,1]")
    parser.add_argument("--defects", type=Path, nargs="+", help="Aligned binary defect maps")
    parser.add_argument("--preflight", action="store_true", help="Review proposed inputs without fusing")
    parser.add_argument("--memory-budget-mib", type=float, help="Reject jobs above the estimated memory budget")
    args = parser.parse_args()
    if len(args.files)<2 or args.target.exists() or args.target.is_symlink():
        parser.error("Use at least two frames and a new output folder")
    if args.mode == "overlay" and len(args.files)!=2:
        parser.error("Overlay compares exactly two frames")
    if (args.focus_breathing and (args.mode != "focus" or args.aligned)) or (args.smooth_depth and args.mode != "focus"):
        parser.error("Focus options require a compatible focus stack")
    if args.mode == "hdr" and (args.exposures is None or len(args.exposures) != len(args.files)
                               or not np.isfinite(args.exposures).all() or min(args.exposures) <= 0):
        parser.error("HDR needs a positive exposure for each frame")
    if args.mode == "clean" and len(args.files) < 3:
        parser.error("Clean plate needs three or more frames")
    if args.durations is not None and (args.mode != "nd" or len(args.durations) != len(args.files)
                                       or not np.isfinite(args.durations).all() or min(args.durations) <= 0):
        parser.error("ND integration needs one positive observed duration per frame")
    headers = [capture_header(p) for p in args.files]
    maps = [capture_header(p,rgb=False)["shape"] for p in (args.confidence or []) + (args.defects or [])]
    stack_peak = check_budget(headers, None, maps=maps)
    try:
        check_budget(headers, args.memory_budget_mib, maps=maps, preflight=args.preflight)
    except ValueError as exc:
        parser.error(str(exc))

    def file_hashes():
        hashes = []
        for path in args.files:
            with path.open("rb") as stream:
                hashes.append(hashlib.file_digest(stream, "sha256").hexdigest())
        return hashes

    hashes = file_hashes()
    if len(set(hashes)) != len(hashes):
        parser.error("Duplicate input frames")
    def align(ref, path):
        image = read(path)
        if args.aligned:
            if image.shape != ref.shape:
                raise ValueError("Aligned inputs require equal shapes")
            return image, np.ones(ref.shape[:2],bool), dict(model="user_aligned")
        if args.focus_breathing:
            image, valid, scale = align_breathing(ref, image)
            if valid.mean() < args.min_overlap:
                raise ValueError("Insufficient focus-stack overlap")
            return image, valid, dict(model="focus_breathing", scale=scale, overlap=float(valid.mean()))
        return register(ref, image, min_overlap=args.min_overlap, max_cond=args.max_cond)

    if args.preflight:
        args.target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.target.parent) as stage:
            folder = Path(stage)/"review"
            folder.mkdir()
            ref = read(args.files[0])
            pairs = []
            for i,path in enumerate(args.files[1:],1):
                try:
                    image, valid, geometry = align(ref,path)
                except (ValueError,cv2.error) as exc:
                    pairs.append(dict(index=i,error=str(exc)))
                    continue
                pair = review_pair(ref,image,valid,i,folder)
                pair["registration"] = geometry
                pairs.append(pair)
                del image, valid
            warnings = []
            for key in headers[0]["capture"]:
                values = [row["capture"][key] for row in headers]
                if None in values:
                    warnings.append(f"{key} unavailable for some inputs")
                if len(set(v for v in values if v is not None)) > 1:
                    warnings.append(f"{key} differs between inputs")
            if any("error" in row or row["eligible_fraction"] < .5 for row in pairs):
                warnings.append("Low preview agreement. Inspect rejected regions before stacking.")
            report = dict(mode=args.mode, stack_peak_mib=stack_peak, inputs=headers,
                          source_sha256=hashes, warnings=warnings, pairs=pairs)
            if hashes != file_hashes():
                raise ValueError("Input changed")
            report["mode_advice"] = advise(report)
            write_review(folder,report)
            (folder/"report.json").write_text(json.dumps(report,indent=2)+"\n")
            publish_directory(folder,args.target)
        return

    images = [read(args.files[0])]
    masks = [np.ones(images[0].shape[:2], bool)]
    transforms = []
    for path in args.files[1:]:
        image, valid, info = align(images[0],path)
        images.append(image)
        masks.append(valid)
        transforms.append(info)
    args.target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.target.parent) as stage:
        folder = Path(stage)/"result"
        folder.mkdir()
        if args.mode == "overlay":
            for name, a in zip(("reference", "aligned"), images):
                tifffile.imwrite(folder/(name+".tiff"), a)
            result = np.where(masks[1][...,None], cv2.addWeighted(images[0], .5, images[1], .5, 0), images[0])
            viewer(images, masks[1], folder)
        else:
            weight_maps = None if args.confidence is None else list(map(tifffile.imread, args.confidence))
            defect_maps = None if args.defects is None else [tifffile.imread(p) != 0 for p in args.defects]
            result, confidence = combine(images, masks, args.mode, args.exposures,
                                         confidence=weight_maps, defect_masks=defect_maps,
                                         return_confidence=True, smooth_depth=args.smooth_depth, durations=args.durations)
            tifffile.imwrite(folder/"confidence.tiff", confidence)
        from xml.sax.saxutils import escape

        provenance = escape(json.dumps(dict(mode=args.mode, source_sha256=hashes)))
        xmp = ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF '
               'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
               'xmlns:omega="urn:project-omega:provenance:1" rdf:about="">'
               f'<omega:source>{provenance}</omega:source></rdf:Description></rdf:RDF></x:xmpmeta>').encode()
        tifffile.imwrite(folder/"result.tiff", result, photometric="rgb", software="Project Omega 0.1.0",
                         extratags=[(700, "B", len(xmp), xmp, False)])
        tifffile.imwrite(folder/"support.tiff", np.sum(masks, axis=0, dtype=np.uint16))
        if hashes != file_hashes():
            raise ValueError("Input changed")
        (folder/"report.json").write_text(json.dumps(dict(mode=args.mode, source_sha256=hashes,
            exposures=args.exposures, durations_s=args.durations, transforms=transforms, estimated_peak_mib=stack_peak, units="linear RGB codes"), indent=2))
        publish_directory(folder, args.target)


def viewer(images, valid, folder):
    for name, image in zip(("a","b"), (images[0], np.where(valid[...,None], images[1], images[0]))):
        scale = min(1, 1600/max(image.shape))
        preview = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        (folder/(name+".png")).write_bytes(cv2.imencode(".png", np.sqrt(preview[...,::-1]).clip(0,255).astype(np.uint8))[1].tobytes())
    (folder/"index.html").write_text("""<!doctype html><meta charset=utf-8><title>Omega overlay</title>
<style>body{background:#16181a;color:white;font:16px system-ui}div{position:relative;width:fit-content}
img{display:block;max-height:85vh;max-width:95vw}#second{position:absolute;inset:0;opacity:.5}</style>
<label>Aligned frame opacity <input type=range value=50 oninput="second.style.opacity=value/100"></label>
<label><input type=checkbox onchange="second.style.mixBlendMode=checked?'difference':'normal'"> Difference</label>
<div><img src=a.png alt=Reference><img id=second src=b.png alt=Aligned></div>""")


if __name__ == "__main__":
    main()


def interleave_rgb(images, offsets):
    """Experimental 2x sampling for exact xy pixel-center offsets on a static scene."""
    if len(images) != 4 or len(offsets) != 4 or diversity(offsets)["rank"] != 4:
        raise ValueError("Four distinct half-pixel phases required")
    h, w, channels = images[0].shape
    out = np.empty((2*h, 2*w, channels), images[0].dtype)
    for image, (x, y) in zip(images, offsets):
        if (x not in (0, .5) or y not in (0, .5) or image.shape != images[0].shape
                or image.dtype != out.dtype or channels != 3):
            raise ValueError("Expected matched RGB observations at exact half-pixel offsets")
        out[int(2*y)::2, int(2*x)::2] = image
    return out
