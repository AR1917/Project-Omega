"""End-to-end non-destructive burst pipeline with provenance manifest (#64, #66, #71)."""
import hashlib
import json
from pathlib import Path

import numpy as np
import tifffile

from cfa_inverse import reconstruct
from cfa_registration import estimate_translation_pyramid
from raw_wave2 import estimate_posterior_variance

PIPELINE_PRESETS = {
    "balanced": {"robust": "huber", "iterations": 16},
    "low_noise": {"robust": "huber", "iterations": 20},
    "detail_preserve": {"robust": "tukey", "iterations": 12},
    "night_stack": {"robust": "hard", "iterations": 24},
}


def _array_sha256(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def validate_mosaics(frames, *, white, noise_dn):
    """Reject incompatible or silently converted sensor observations."""
    if len(frames) < 2:
        raise ValueError("Need at least two Bayer frames")
    shape = frames[0].shape
    if (len(shape) != 2 or min(shape) < 48 or shape[0] % 2 or shape[1] % 2
            or any(not isinstance(frame, np.ndarray) or frame.ndim != 2
                   or frame.dtype != np.uint16 or frame.shape != shape for frame in frames)):
        raise ValueError("Frames must be equal-sized, even-dimension uint16 CFA mosaics")
    if not (np.isfinite(noise_dn) and np.isfinite(white)
            and 0 < noise_dn < white <= 65535):
        raise ValueError("Invalid noise or white-level calibration")


def load_verified_mosaics(paths, manifest_path):
    """Load TIFF mosaics only after byte hashes and capture metadata agree."""
    manifest = json.loads(Path(manifest_path).read_text())
    records = manifest.get("frames", [])
    if manifest.get("schema") != 1 or len(records) != len(paths):
        raise ValueError("Manifest schema or frame count mismatch")
    frames = []
    calibration = None
    for path, record in zip(paths, records):
        path = Path(path)
        if record.get("file") != path.name:
            raise ValueError(f"Manifest frame order differs at {path.name}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record.get("sha256"):
            raise ValueError(f"TIFF SHA-256 mismatch for {path.name}")
        required = ("cfa_pattern", "origin_yx", "black_levels", "white_level",
                    "exposure_s", "iso", "aperture")
        if any(record.get(key) is None for key in required):
            raise ValueError(f"Incomplete CFA or exposure metadata for {path.name}")
        current = tuple(json.dumps(record[key], sort_keys=True) for key in required)
        if calibration is None:
            calibration = current
        elif current != calibration:
            raise ValueError("Frames have incompatible CFA, crop, or capture settings")
        if record["cfa_pattern"] != "RGGB" or record["origin_yx"] != [0, 0]:
            raise ValueError("Current pipeline requires RGGB and origin [0, 0]")
        if record["black_levels"] != [0, 0, 0, 0]:
            raise ValueError("Current pipeline requires black-corrected sensor codes")
        if any(not np.isfinite(float(record[key])) or float(record[key]) <= 0
               for key in ("exposure_s", "iso", "aperture")):
            raise ValueError("Invalid capture settings")
        image = tifffile.imread(path)
        frames.append(image)
    white = records[0]["white_level"]
    validate_mosaics(frames, white=white, noise_dn=1)
    return frames, manifest


def run_mosaic_pipeline(frames, output_dir, *, white=16383, noise_dn=6.0,
                        robust=None, preset="balanced", write_report=True,
                        export_variance=True, auto_noise=False):
    """Register, reconstruct, and export a 16-bit lossless TIFF + provenance JSON (#64, #66, #70, #15).

    Preserves input arrays untouched and writes outputs to a new directory.
    """
    frames = tuple(frames)
    validate_mosaics(frames, white=white, noise_dn=noise_dn)
    if preset not in PIPELINE_PRESETS:
        raise ValueError(f"Unknown preset: {preset}")
    cfg = PIPELINE_PRESETS[preset]
    eff_robust = cfg["robust"] if robust is None else robust
    eff_iters = cfg["iterations"]
    if auto_noise:
        from raw_wave2 import estimate_in_frame_noise
        eff_noise = float(np.clip(estimate_in_frame_noise(frames[0], white=white), 0.5, white * 0.25))
    else:
        eff_noise = float(noise_dn)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)

    ref = frames[0]
    shifts = [(0.0, 0.0)]
    accepted_frames = [ref]
    rejected = []
    for idx, src in enumerate(frames[1:], start=1):
        est = estimate_translation_pyramid(ref, src, white=white, noise_dn=eff_noise)
        if est is None:
            rejected.append({"index": idx, "reason": "registration_failed"})
            continue
        shifts.append(est)
        accepted_frames.append(src)

    if len(accepted_frames) >= 2:
        fused = reconstruct(accepted_frames, shifts, white=white, noise_dn=eff_noise,
                            robust=eff_robust, iterations=eff_iters)
        result_u16 = np.rint(np.clip(fused, 0.0, white - 1.0)).astype(np.uint16)
        method = f"cfa_inverse_{eff_robust}"
    else:
        result_u16 = ref.copy()
        method = "single_frame_fallback"

    tiff_path = output_dir / "fused_linear.tiff"
    tifffile.imwrite(tiff_path, result_u16, compression="zlib")

    variance_name = None
    snr_name = None
    if export_variance and len(accepted_frames) >= 2:
        var_map = estimate_posterior_variance(accepted_frames, white=white, noise_dn=eff_noise)
        var_path = output_dir / "variance.tiff"
        tifffile.imwrite(var_path, var_map, compression="zlib")
        variance_name = var_path.name
        snr_map = (np.maximum(result_u16.astype(np.float32), 0.0) / np.sqrt(np.maximum(var_map, 1e-6))).astype(np.float32)
        snr_path = output_dir / "snr.tiff"
        tifffile.imwrite(snr_path, snr_map, compression="zlib")
        snr_name = snr_path.name

    provenance = {
        "schema": 1,
        "preset": preset,
        "auto_noise": bool(auto_noise),
        "method": method,
        "input_frame_count": len(frames),
        "accepted_frame_count": len(accepted_frames),
        "rejected_frames": rejected,
        "shifts_yx": [list(s) for s in shifts],
        "white_level": white,
        "noise_dn": eff_noise,
        "input_sha256": [_array_sha256(f) for f in frames],
        "output_tiff": tiff_path.name,
        "variance_tiff": variance_name,
        "snr_tiff": snr_name,
        "output_sha256": _array_sha256(result_u16),
        "validation_status": "host_processed_non_destructive",
    }
    (output_dir / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")

    if write_report:
        md = (
            "# Project Omega Pipeline Report\n\n"
            f"- **Preset:** `{preset}`\n"
            f"- **Method:** `{method}`\n"
            f"- **Noise DN:** `{eff_noise:.3f}` (`auto_noise={bool(auto_noise)}`)\n"
            f"- **Frames:** {len(accepted_frames)} accepted / {len(frames)} total\n"
            f"- **Output:** `{tiff_path.name}`\n"
            f"- **Output SHA-256:** `{provenance['output_sha256']}`\n"
        )
        (output_dir / "REPORT.md").write_text(md)
    return provenance


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("frames", nargs="+", type=Path)
    parser.add_argument("--white", type=int, default=16383)
    parser.add_argument("--noise-dn", type=float, default=6.0)
    parser.add_argument("--auto-noise", action="store_true")
    parser.add_argument("--preset", choices=tuple(PIPELINE_PRESETS.keys()), default="balanced")
    parser.add_argument("--no-variance", action="store_true")
    parser.add_argument("--input-manifest", type=Path, required=True,
                        help="JSON schema 1 with ordered frames, TIFF SHA-256 and matching CFA/capture metadata")
    args = parser.parse_args()
    loaded, input_manifest = load_verified_mosaics(args.frames, args.input_manifest)
    if args.white != input_manifest["frames"][0]["white_level"]:
        parser.error("--white must match input manifest white_level")
    prov = run_mosaic_pipeline(
        loaded, args.output_dir,
        white=args.white, noise_dn=args.noise_dn,
        preset=args.preset, export_variance=not args.no_variance,
        auto_noise=args.auto_noise,
    )
    prov["input_manifest_sha256"] = hashlib.sha256(args.input_manifest.read_bytes()).hexdigest()
    prov["input_file_sha256"] = [record["sha256"] for record in input_manifest["frames"]]
    provenance_path = args.output_dir / "provenance.json"
    provenance_path.write_text(json.dumps(prov, indent=2) + "\n")
    print(json.dumps(prov, indent=2))


if __name__ == "__main__":
    main()
