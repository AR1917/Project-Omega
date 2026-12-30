"""Read capture headers, estimate studio memory, and review aligned inputs."""
import html
from pathlib import Path

import cv2
import numpy as np
import tifffile

if __package__:
    from .real_pair_overlay import compute_pair_confidence
else:
    from real_pair_overlay import compute_pair_confidence


def capture_header(path, *, rgb=True):
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        if path.suffix.lower() == ".arw":
            if rgb and not page.pages:
                raise ValueError(f"Cannot estimate sensor dimensions for {path.name}")
            height, width = max((p.shape[:2] for p in page.pages), key=lambda s: s[0]*s[1])
        else:
            if rgb and (len(tif.pages) != 1 or len(page.shape) != 3 or page.shape[2] != 3):
                raise ValueError(f"Expected a single RGB image in {path.name}")
            height, width = page.shape[:2]
        exif = page.tags.get(34665)
        tags = exif.value if exif is not None and isinstance(exif.value, dict) else {}
        meta = {}
        for key, name in (("ExposureTime","shutter_s"), ("ISOSpeedRatings","iso"),
                          ("FNumber","aperture"), ("FocalLength","focal_mm"), ("SubjectDistance","focus_m")):
            value = tags.get(key)
            if isinstance(value, (list, tuple)) and len(value) == 2:
                value = value[0]/value[1] if value[1] else None
            meta[name] = float(value) if isinstance(value, (int,float)) and np.isfinite(value) and value > 0 else None
    return dict(file=path.name, shape=[height,width], capture=meta)


def check_budget(headers, budget, *, maps=(), preflight=False):
    """Estimate peak job allocations including retained RGB, warp and export scratch."""
    shapes = [row["shape"] for row in headers]
    largest = max(h*w for h,w in shapes)
    count = len(shapes)
    strips = max(min(h,160)*w for h,w in shapes)
    if preflight:
        # Preflight retains one pair, even for a long stack.
        estimate = largest*100 + 256*2**20
    else:
        estimate = largest*(13*count+100) + strips*96*count + 256*2**20
        estimate += sum(h*w*9 for h,w in maps)
    mib = round(estimate/2**20, 2)
    if budget is not None:
        if not np.isfinite(budget) or budget <= 0:
            raise ValueError("Memory budget must be positive and finite")
        if estimate > budget*2**20:
            raise ValueError(f"Estimated job peak {mib} MiB exceeds the {budget:g} MiB budget")
    return mib


def review_pair(ref, src, support, index, folder):
    scale = min(1., 900/max(ref.shape[:2]))
    dims = tuple(max(1, round(k*scale)) for k in ref.shape[:2][::-1])
    white = 1. if ref.dtype.kind == "f" else 65535.
    a,b = [np.rint(np.clip(cv2.resize(image, dims, interpolation=cv2.INTER_AREA)/white,0,1)*65535)
           .astype(np.uint16) for image in (ref,src)]
    valid = cv2.resize(support.astype(np.float32), dims, interpolation=cv2.INTER_AREA) >= .999
    confidence, reliable, _, sharp = compute_pair_confidence(a,b,valid, sigma=max(1,16*scale),
                                                              return_sharpness=True)
    clip = valid & ((a.max(2)>=65535)|(b.max(2)>=65535))
    blur = valid & ~clip & (sharp < .5)
    disagreement = valid & ~clip & ~blur & ~reliable
    categories = [~valid,clip,blur,disagreement]
    names = ["outside_overlap", "possible_clipping", "low_relative_sharpness", "photometric_or_alignment_disagreement"]
    rejection = np.zeros(valid.shape, np.uint8)
    for i, mask in enumerate(categories,1):
        rejection[mask] = i
    palette = np.array([[48,165,117],[65,70,82],[244,166,51],[90,145,250],[231,92,104]],np.uint8)
    for name, image in (("reference",np.rint(np.sqrt(a/65535)*255).astype(np.uint8)),
                        ("source",np.rint(np.sqrt(b/65535)*255).astype(np.uint8)),
                        ("rejection",palette[rejection])):
        if not cv2.imwrite(str(folder/f"{index}-{name}.png"),image[...,::-1]):
            raise OSError("Could not write preflight preview")
    tifffile.imwrite(folder/f"{index}-rejection.tiff",rejection)
    tifffile.imwrite(folder/f"{index}-confidence.tiff",confidence)
    return dict(index=index, preview_shape=list(valid.shape), overlap=float(valid.mean()),
                eligible_fraction=float((rejection==0).mean()),
                rejection_counts={name:int(mask.sum()) for name,mask in zip(names,categories)})


def write_review(folder, report):
    cards = []
    for row in report["pairs"]:
        i = row["index"]
        if "error" in row:
            cards.append(f"<section><h2>Frame {i+1}</h2><p>{html.escape(row['error'])}</p></section>")
            continue
        figures = "".join(
            f'<figure><figcaption>{label}</figcaption><img src="{i}-{key}.png" alt="{label}"></figure>'
            for key,label in (("reference","Reference"),("source","Aligned frame"),("rejection","Rejection map")))
        cards.append(f'<section><h2>Frame {i+1}</h2><p>{row["eligible_fraction"]:.1%} eligible</p><div>{figures}</div></section>')
    advice = report.get("mode_advice", {})
    recommendation = html.escape(advice.get("recommendation", "review").replace("_"," ").capitalize())
    notices = list(dict.fromkeys(report["warnings"]+advice.get("reasons", [])))
    warnings = "".join(f"<li>{html.escape(warning)}</li>" for warning in notices)
    (folder/"index.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Stack preflight</title><style>
body{margin:2rem auto;padding:0 1.5rem;max-width:1300px;background:#11171c;color:#edf2f6;font:16px system-ui}
section{background:#202a33;border-radius:12px;padding:1rem;margin:1rem 0}
section div{display:flex;gap:1rem}figure{flex:1;min-width:0;margin:0}img{display:block;width:100%}
figcaption{margin-bottom:.4rem}li{margin-bottom:.35rem}</style>
<h1>Stack preflight</h1><p>Green eligible · Gray outside overlap · Amber possible clipping · Blue weaker detail · Red brightness or alignment disagreement</p>
<p>Heuristic checks on aligned previews. Exposure brackets and focus stacks intentionally differ.</p>
"""+f"<h2>{recommendation}</h2><p>Estimated stack memory {report['stack_peak_mib']} MiB</p><ul>{warnings}</ul>"+"".join(cards)+"</html>")
