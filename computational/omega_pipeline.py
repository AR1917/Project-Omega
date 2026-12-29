"""End-to-end non-destructive burst pipeline with provenance manifest (#64, #66, #71)."""
import hashlib
import json
from pathlib import Path

import numpy as np
import tifffile

from cfa_inverse import reconstruct
from cfa_registration import estimate_translation_pyramid


def _array_sha256(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def run_mosaic_pipeline(frames, output_dir, *, white=16383, noise_dn=6.0,
                        robust="huber", write_report=True):
    """Register, reconstruct, and export a 16-bit lossless TIFF + provenance JSON (#64, #66).

    Preserves input arrays untouched and writes outputs to a new directory.
    """
    frames = tuple(frames)
    if len(frames) < 2:
        raise ValueError("Need >= 2 uint16 Bayer frames")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)

    ref = frames[0]
    shifts = [(0.0, 0.0)]
    accepted_frames = [ref]
    rejected = []
    for idx, src in enumerate(frames[1:], start=1):
        est = estimate_translation_pyramid(ref, src, white=white, noise_dn=noise_dn)
        if est is None:
            rejected.append({"index": idx, "reason": "registration_failed"})
            continue
        shifts.append(est)
        accepted_frames.append(src)

    if len(accepted_frames) >= 2:
        fused = reconstruct(accepted_frames, shifts, white=white, noise_dn=noise_dn, robust=robust)
        result_u16 = np.rint(np.clip(fused, 0.0, white - 1.0)).astype(np.uint16)
        method = f"cfa_inverse_{robust}"
    else:
        result_u16 = ref.copy()
        method = "single_frame_fallback"

    tiff_path = output_dir / "fused_linear.tiff"
    tifffile.imwrite(tiff_path, result_u16, compression="zlib")

    provenance = {
        "schema": 1,
        "method": method,
        "input_frame_count": len(frames),
        "accepted_frame_count": len(accepted_frames),
        "rejected_frames": rejected,
        "shifts_yx": [list(s) for s in shifts],
        "white_level": white,
        "noise_dn": noise_dn,
        "input_sha256": [_array_sha256(f) for f in frames],
        "output_tiff": tiff_path.name,
        "output_sha256": _array_sha256(result_u16),
        "validation_status": "host_processed_non_destructive",
    }
    (output_dir / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")

    if write_report:
        md = (
            "# Project Omega Pipeline Report\n\n"
            f"- **Method:** `{method}`\n"
            f"- **Frames:** {len(accepted_frames)} accepted / {len(frames)} total\n"
            f"- **Output:** `{tiff_path.name}`\n"
            f"- **Output SHA-256:** `{provenance['output_sha256']}`\n"
        )
        (output_dir / "REPORT.md").write_text(md)
    return provenance
