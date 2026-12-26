"""Desktop overlay for planar or distant scenes with modest perspective change."""
import argparse
from pathlib import Path

import cv2
import numpy as np


def estimate_similarity(reference, source):
    """Estimate a source-to-reference similarity matrix from BGR images."""
    detector = cv2.SIFT_create(nfeatures=4000)
    ref_points, ref_desc = detector.detectAndCompute(reference, None)
    src_points, src_desc = detector.detectAndCompute(source, None)
    if ref_desc is None or src_desc is None or len(ref_desc) < 2:
        raise ValueError("Insufficient image features")
    pairs = cv2.BFMatcher().knnMatch(src_desc, ref_desc, k=2)
    matches = [pair[0] for pair in pairs
               if len(pair) == 2 and pair[0].distance < .75*pair[1].distance]
    if len(matches) < 12:
        raise ValueError("Insufficient matching features")
    src = np.float32([src_points[m.queryIdx].pt for m in matches])
    ref = np.float32([ref_points[m.trainIdx].pt for m in matches])
    matrix, mask = cv2.estimateAffinePartial2D(src, ref, ransacReprojThreshold=2)
    if matrix is None or mask.sum() < 12 or mask.mean() < .5:
        raise ValueError("Matching features do not support a global similarity")
    keep = mask.ravel().astype(bool)
    if any(cv2.contourArea(cv2.convexHull(points[keep])) < .015*np.prod(image.shape[:2])
           for points, image in ((src, source), (ref, reference))):
        raise ValueError("Matching features cover too little of the image")
    return matrix


def overlay(reference, source, matrix, *, opacity=.5, mode="blend"):
    """Return comparison and valid overlap on the reference canvas."""
    if not 0 <= opacity <= 1 or mode not in ("blend", "difference", "checker"):
        raise ValueError("Invalid overlay settings")
    size = reference.shape[1], reference.shape[0]
    aligned = cv2.warpAffine(source, matrix, size)
    valid = cv2.warpAffine(np.ones(source.shape[:2], np.float32), matrix, size) >= 1
    if mode == "difference":
        comparison = cv2.absdiff(reference, aligned)
    elif mode == "checker":
        y, x = np.ogrid[:size[1], :size[0]]
        comparison = np.where(((x//64+y//64) % 2)[..., None], aligned, reference)
    else:
        comparison = cv2.addWeighted(reference, 1-opacity, aligned, opacity, 0)
    return np.where(valid[..., None], comparison, reference), valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("blend", "difference", "checker"), default="blend")
    parser.add_argument("--opacity", type=float, default=.5)
    parser.add_argument("--overlap", type=Path)
    parser.add_argument("--manual", type=float, nargs=4, metavar=("DX", "DY", "DEGREES", "SCALE"),
                        help="Map source to reference by rotating/scaling around the source center, then translating")
    args = parser.parse_args()
    try:
        reference, source = (cv2.imread(str(path)) for path in (args.reference, args.source))
        if reference is None or source is None:
            raise ValueError("Could not decode both input images")
        if args.manual:
            dx, dy, angle, scale = args.manual
            if not np.isfinite(args.manual).all() or scale <= 0:
                raise ValueError("Invalid manual transform")
            matrix = cv2.getRotationMatrix2D((source.shape[1]/2, source.shape[0]/2), angle, scale)
            matrix[:, 2] += (dx, dy)
        else:
            matrix = estimate_similarity(reference, source)
        result, valid = overlay(reference, source, matrix,
                                opacity=args.opacity, mode=args.mode)
        outputs = [(args.output, result)]
        if args.overlap:
            outputs.append((args.overlap, valid.astype(np.uint8)*255))
        if len({path.resolve() for path, _ in outputs}) != len(outputs):
            raise ValueError("Output paths must be distinct")
        encoded = []
        for path, image in outputs:
            ok, data = cv2.imencode(path.suffix, image)
            if not ok:
                raise ValueError(f"Could not encode {path}")
            encoded.append((path, data))
        for path, data in encoded:
            with path.open("xb") as stream:
                stream.write(data.tobytes())
    except (ValueError, OSError, cv2.error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
