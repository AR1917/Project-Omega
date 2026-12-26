"""Export lossless full-resolution diagnostics for two user-provided ARWs."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import rawpy
import tifffile

from handheld_overlay import estimate_similarity


def decode(path):
    with rawpy.imread(str(path)) as raw:
        image = raw.postprocess(output_bps=16, no_auto_bright=True,
                                use_camera_wb=True, gamma=(1, 1), user_flip=0)
        orientation = raw.sizes.flip
    if orientation == 5:
        return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if orientation == 6:
        return cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    if orientation == 3:
        return cv2.rotate(image, cv2.ROTATE_180)
    if orientation != 0:
        raise ValueError(f"Unsupported orientation {orientation}")
    return image


def analyze(reference_path, source_path, output_dir):
    reference, source = decode(reference_path), decode(source_path)
    scale = 1200 / max(*reference.shape[:2], *source.shape[:2])
    small = [cv2.resize(image, None, fx=scale, fy=scale,
                        interpolation=cv2.INTER_AREA) for image in (reference, source)]
    matrix = estimate_similarity(*[(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)/256).astype(np.uint8)
                                   for image in small])
    matrix[:, 2] /= scale
    size = reference.shape[1], reference.shape[0]
    aligned = cv2.warpAffine(source, matrix, size)
    overlap = cv2.warpAffine(np.ones(source.shape[:2], np.uint8), matrix,
                             size, flags=cv2.INTER_NEAREST).astype(bool)
    overlay = cv2.addWeighted(reference, .5, aligned, .5, 0)
    checker_y, checker_x = np.indices(reference.shape[:2])
    checker = np.where(((checker_x//128+checker_y//128) % 2)[..., None], aligned, reference)
    difference = cv2.absdiff(reference, aligned)
    ref_gray = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY)
    src_gray = cv2.cvtColor(aligned, cv2.COLOR_RGB2GRAY)
    edges = np.stack((cv2.Canny((ref_gray/256).astype(np.uint8), 40, 120),
                      cv2.Canny((src_gray/256).astype(np.uint8), 40, 120),
                      np.zeros(reference.shape[:2], np.uint8)), axis=-1)
    sharpness = np.clip(32768 + np.abs(cv2.Laplacian(ref_gray.astype(np.float32), cv2.CV_32F))
                        - np.abs(cv2.Laplacian(src_gray.astype(np.float32), cv2.CV_32F)),
                        0, 65535).astype(np.uint16)
    products = dict(reference=reference, aligned=aligned, overlay=overlay,
                    checker=checker, difference=difference, edges=edges,
                    overlap=overlap.astype(np.uint8)*255,
                    sharpness_difference=sharpness,
                    disagreement=np.mean(difference, axis=2).astype(np.uint16))
    output_dir.mkdir(parents=True, exist_ok=False)
    for name, image in products.items():
        tifffile.imwrite(output_dir / f"{name}.tiff", image, compression="zlib")
    report = dict(source_to_reference_affine=matrix.tolist(),
                  overlap_fraction=float(overlap.mean()),
                  median_rgb_difference_dn=float(np.median(difference[overlap])),
                  reference_shape=list(reference.shape), source_shape=list(source.shape))
    (output_dir / "report.json").write_text(json.dumps(report, indent=2)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "source", "output_dir"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.reference, args.source, args.output_dir), indent=2))
