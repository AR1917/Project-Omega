"""End-to-end non-destructive burst pipeline with provenance manifest (#64, #66, #71)."""
import hashlib
import io
import tempfile
import shutil
import json
from pathlib import Path

import numpy as np
import tifffile

if __package__:
    from .cfa_inverse import reconstruct, reconstruct_tiled
    from .cfa_registration import estimate_translation, estimate_translation_pyramid
    from .raw_wave2 import estimate_posterior_variance
else:
    from cfa_inverse import reconstruct, reconstruct_tiled
    from cfa_registration import estimate_translation, estimate_translation_pyramid
    from raw_wave2 import estimate_posterior_variance

PIPELINE_PRESETS = {
    "balanced": {"robust": "huber", "iterations": 16},
    "low_noise": {"robust": "huber", "iterations": 20},
    "detail_preserve": {"robust": "tukey", "iterations": 12},
    "night_stack": {"robust": "hard", "iterations": 24},
}


if __package__:
    from .atomic_output import publish_directory
else:
    from atomic_output import publish_directory


def _array_sha256(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def validate_mosaics(frames, *, white, noise_dn):
    """Reject incompatible or silently converted sensor observations."""
    if len(frames) < 2:
        raise ValueError("Need at least two Bayer frames")
    if not isinstance(frames[0], np.ndarray):
        raise ValueError("Expected mosaic arrays")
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
    if (type(manifest.get("schema")) is not int or manifest["schema"] != 1
            or not isinstance(records, list) or len(records) < 2 or len(records) != len(paths)):
        raise ValueError("Manifest schema or frame count mismatch")
    frames = []
    calibration = None
    for path, record in zip(paths, records):
        path = Path(path)
        if record.get("file") != path.name:
            raise ValueError(f"Manifest frame order differs at {path.name}")
        if path.stat().st_size > 128 * 1024**2:
            raise ValueError("TIFF exceeds camera input budget")
        payload = path.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != record.get("sha256"):
            raise ValueError(f"TIFF SHA-256 mismatch for {path.name}")
        required = ("cfa_pattern", "origin_yx", "black_levels", "white_level",
                    "exposure_s", "iso", "aperture")
        if any(record.get(key) is None for key in required):
            raise ValueError(f"Incomplete CFA or exposure metadata for {path.name}")
        calibration_keys = required + ("model", "orientation", "sensor_origin_yx", "original_black",
                                       "original_white", "lens", "focal_mm")
        current = tuple(record.get(key) for key in calibration_keys)
        if calibration is None:
            calibration = current
        elif current != calibration:
            raise ValueError("Frames have incompatible CFA, crop, or capture settings")
        if record["cfa_pattern"] not in ("RGGB", "BGGR", "GRBG", "GBRG"):
            raise ValueError("Unsupported Bayer pattern")
        origin = record["origin_yx"]
        if not isinstance(origin, list) or len(origin) != 2 or any(type(x) is not int for x in origin):
            raise ValueError("Expected two integer crop coordinates")
        if record["black_levels"] != [0, 0, 0, 0]:
            raise ValueError("Current pipeline requires black-corrected sensor codes")
        if any(not np.isfinite(float(record[key])) or float(record[key]) <= 0
               for key in ("exposure_s", "iso", "aperture")):
            raise ValueError("Invalid capture settings")
        if type(record["white_level"]) is not int or any(
                type(record[k]) not in (int, float) for k in ("iso", "aperture", "exposure_s")):
            raise ValueError("Expected numeric capture settings and integer white level")
        with tifffile.TiffFile(io.BytesIO(payload)) as tif:
            page = tif.pages[0]
            if (len(tif.pages) != 1 or len(page.shape) != 2 or page.dtype != np.uint16
                    or max(page.shape) > 8192 or page.size > 32_000_000
                    or page.photometric not in (1, 32803)):
                raise ValueError("Expected one bounded uint16 grayscale or CFA page")
            image = page.asarray()
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("TIFF changed during decoding")
        frames.append(image)
    white = records[0]["white_level"]
    validate_mosaics(frames, white=white, noise_dn=1)
    return frames, manifest


def run_mosaic_pipeline(frames, output_dir, *, source_records=None, manifest_hash=None, **options):
    frames = tuple(frames)
    validate_mosaics(frames, white=options.get("white", 16383), noise_dn=options.get("noise_dn", 6))
    target = Path(output_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if shutil.disk_usage(target.parent).free < frames[0].size * 12 + 1048576:
        raise OSError("Insufficient free space for mosaic and diagnostics")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".omega-") as stage:
        folder = Path(stage) / "products"
        if source_records:
            options.setdefault("cfa_pattern", source_records[0]["cfa_pattern"])
        report = _process(frames, folder, **options)
        if source_records:
            report["input_manifest_sha256"] = manifest_hash
            report["input_file_sha256"] = [r["sha256"] for r in source_records]
            report["capture_records"] = source_records
        report["artifact_sha256"] = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob("*.tiff")}
        (folder / "provenance.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        publish_directory(folder, target)
        return report


def _process(frames, output_dir, *, white=16383, noise_dn=6.0,
                        robust=None, preset="balanced", write_report=True,
                        export_variance=True, auto_noise=False, tile_size=None,
                        memory_budget_mib=None, cfa_pattern="RGGB", solver_diagnostics=False):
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
        if __package__:
            from .raw_wave2 import estimate_in_frame_noise
        else:
            from raw_wave2 import estimate_in_frame_noise
        eff_noise = float(np.clip(estimate_in_frame_noise(frames[0], white=white), 0.5, white * 0.25))
    else:
        eff_noise = float(noise_dn)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)

    if __package__:
        from .cfa_inverse import _observation_with_footprint
    else:
        from cfa_inverse import _observation_with_footprint

    if cfa_pattern not in ("RGGB", "BGGR", "GRBG", "GBRG"):
        raise ValueError("Unsupported Bayer pattern")
    green_origin = (0, int(cfa_pattern[0] == "G"))

    ref = frames[0]
    shifts = [(0.0, 0.0)]
    accepted_frames = [ref]
    rejected = []
    for idx, src in enumerate(frames[1:], start=1):
        # Equal Bayer phases may have a different green parity from RGGB.
        if green_origin == (0, 0):
            reg = estimate_translation(ref, src, white=white, noise_dn=eff_noise)
        else:
            reg = None
        est = reg.shift if reg is not None else estimate_translation_pyramid(
            ref, src, white=white, noise_dn=eff_noise,
            reference_origin=green_origin, source_origin=green_origin)
        if est is None:
            rejected.append({"index": idx, "reason": "registration_failed"})
            continue
        shifts.append(est)
        accepted_frames.append(src)

    convergence = None
    if memory_budget_mib is not None:
        if tile_size is not None or not np.isfinite(memory_budget_mib) or memory_budget_mib <= 0:
            raise ValueError("Provide a positive solver memory budget or an explicit tile size")
        # Budget only the inverse workspace, independently of retained inputs and variance.
        halo = 2*int(np.ceil(np.max(np.abs(shifts))/2)) + 6*(eff_iters+1)
        bytes_per_pixel = 160*max(1, len(accepted_frames)-1)+192
        working_width = int(np.sqrt(memory_budget_mib*2**20/bytes_per_pixel))
        tile_size = min(1024, (working_width-2*halo)//2*2)
        if tile_size < 32:
            raise ValueError("Solver memory budget cannot accommodate the required halo")
    if len(accepted_frames) >= 2:
        solver = reconstruct if tile_size is None else reconstruct_tiled
        extra = {} if tile_size is None else {"tile_size": tile_size}
        fused = solver(accepted_frames, shifts, white=white, noise_dn=eff_noise,
                       robust=eff_robust, iterations=eff_iters,
                       return_diagnostics=solver_diagnostics, **extra)
        if solver_diagnostics:
            fused, convergence = fused
        result_u16 = np.rint(fused).astype(np.uint16)
        result_u16[ref >= white] = ref[ref >= white]
        method = f"cfa_inverse_{eff_robust}"
    else:
        result_u16 = ref.copy()
        method = "single_frame_fallback"

    tiff_path = output_dir / "fused_linear.tiff"
    tifffile.imwrite(tiff_path, result_u16, compression="zlib")
    if __package__:
        from .detail_review import write_cfa_crop_grid
    else:
        from detail_review import write_cfa_crop_grid
    write_cfa_crop_grid(output_dir/"crop-review.html", ref, result_u16, white=white, pattern=cfa_pattern)

    variance_name = None
    snr_name = None
    if export_variance and len(accepted_frames) >= 2:
        aligned_for_var = [ref.astype(np.float64)]
        for src, shift in zip(accepted_frames[1:], shifts[1:]):
            if tuple(shift) == (0.0, 0.0):
                aligned_for_var.append(src.astype(np.float64))
                continue
            aligned_src = np.full(ref.shape, float(white), dtype=np.float64)
            for ry in range(2):
                for rx in range(2):
                    sub_s = src[ry::2, rx::2].astype(np.float64)
                    fwd_v, _, valid_v, indices_v, _ = _observation_with_footprint(
                        sub_s.shape, -np.asarray(shift, dtype=float) / 2.0, kernel="bilinear")
                    if np.any(valid_v):
                        ok_v = np.all((sub_s < white).ravel()[indices_v], axis=0)
                        sampled_v = fwd_v(sub_s)
                        plane_v = aligned_for_var[0][ry::2, rx::2].copy()
                        plane_v[:] = float(white)
                        plane_v[valid_v] = np.where(ok_v, sampled_v, float(white))
                        aligned_src[ry::2, rx::2] = plane_v
            aligned_for_var.append(aligned_src)
        var_map = estimate_posterior_variance(aligned_for_var, white=white, noise_dn=eff_noise)
        var_path = output_dir / "variance.tiff"
        tifffile.imwrite(var_path, var_map, compression="zlib")
        variance_name = var_path.name
        snr_map = (np.maximum(result_u16.astype(np.float32), 0.0) / np.sqrt(np.maximum(var_map, 1e-6))).astype(np.float32)
        snr_path = output_dir / "snr.tiff"
        tifffile.imwrite(snr_path, snr_map, compression="zlib")
        snr_name = snr_path.name

    if __package__:
        from .omega_sampling import aliasing_risk_score, qualify_resolution_mode
        from .omega_dispatch_qualify import dispatch_imaging_mode
    else:
        from omega_sampling import aliasing_risk_score, qualify_resolution_mode
        from omega_dispatch_qualify import dispatch_imaging_mode

    sampling_mode = qualify_resolution_mode(shifts)
    aliasing_risk = aliasing_risk_score(shifts)
    dispatched_mode = dispatch_imaging_mode(
        frame_count=len(accepted_frames),
        registration_ok=len(accepted_frames) >= 2,
        radiometry_ok=True,
        sampling_qualified_48mp=(sampling_mode in ("48mp_candidate", "96mp_candidate")),
    )

    provenance = {
        "schema": 1,
        "preset": preset,
        "tile_size": tile_size,
        "cfa_pattern": cfa_pattern,
        "solver_convergence": convergence,
        "auto_noise": bool(auto_noise),
        "method": method,
        "dispatched_mode": dispatched_mode,
        "sampling_mode_qualification": sampling_mode,
        "aliasing_risk": aliasing_risk,
        "input_frame_count": len(frames),
        "accepted_frame_count": len(accepted_frames),
        "rejected_frames": rejected,
        "shifts_yx": [list(s) for s in shifts],
        "white_level": white,
        "noise_dn": eff_noise,
        "input_sha256": [_array_sha256(f) for f in frames],
        "output_tiff": tiff_path.name,
        "crop_review": "crop-review.html",
        "variance_tiff": variance_name,
        "snr_tiff": snr_name,
        "output_sha256": _array_sha256(result_u16),
        "physical_verified": False,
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
    parser.add_argument("--tile-size", type=int, help="Experimental even tile width in sensor pixels")
    parser.add_argument("--memory-budget-mib", type=float, help="Estimated inverse workspace budget")
    parser.add_argument("--solver-diagnostics", action="store_true")
    parser.add_argument("--auto-noise", action="store_true")
    parser.add_argument("--preset", choices=tuple(PIPELINE_PRESETS.keys()), default="balanced")
    parser.add_argument("--no-variance", action="store_true")
    parser.add_argument("--input-manifest", type=Path, required=True,
                        help="JSON schema 1 with ordered frames, TIFF SHA-256 and matching CFA/capture metadata")
    args = parser.parse_args()
    manifest_hash = hashlib.sha256(args.input_manifest.read_bytes()).hexdigest()
    loaded, input_manifest = load_verified_mosaics(args.frames, args.input_manifest)
    if hashlib.sha256(args.input_manifest.read_bytes()).hexdigest() != manifest_hash:
        parser.error("Manifest changed during import")
    if args.white != input_manifest["frames"][0]["white_level"]:
        parser.error("--white must match input manifest white_level")
    prov = run_mosaic_pipeline(
        loaded, args.output_dir, source_records=input_manifest["frames"], manifest_hash=manifest_hash,
        white=args.white, noise_dn=args.noise_dn,
        preset=args.preset, export_variance=not args.no_variance,
        auto_noise=args.auto_noise, tile_size=args.tile_size,
        memory_budget_mib=args.memory_budget_mib, solver_diagnostics=args.solver_diagnostics,
    )
    print(json.dumps(prov, indent=2))


if __name__ == "__main__":
    main()
