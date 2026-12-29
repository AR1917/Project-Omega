# Verified CFA pipeline input

The desktop pipeline accepts black-corrected, single-channel uint16 RGGB TIFF mosaics with an even shared shape and origin `[0, 0]`. It does not decode a general RGB TIFF as RAW. Prepare each TIFF from an original ARW using a verified decoder, preserve the ARW separately, and hash the exact TIFF bytes. Use the same exposure, ISO, aperture, crop, and calibration across frames.

Create a JSON input manifest with ordered records. Each `file` must match the TIFF basename.

```json
{
  "schema": 1,
  "frames": [
    {"file": "frame0.tiff", "sha256": "64 lowercase hex digits", "cfa_pattern": "RGGB", "origin_yx": [0, 0], "black_levels": [0, 0, 0, 0], "white_level": 15360, "exposure_s": 0.01, "iso": 100, "aperture": 2.8},
    {"file": "frame1.tiff", "sha256": "64 lowercase hex digits", "cfa_pattern": "RGGB", "origin_yx": [0, 0], "black_levels": [0, 0, 0, 0], "white_level": 15360, "exposure_s": 0.01, "iso": 100, "aperture": 2.8}
  ]
}
```

Run `python computational/omega_pipeline.py output_dir frame0.tiff frame1.tiff --input-manifest input.json --white 15360 --auto-noise`. The program verifies file hashes and matching metadata before processing. The manifest records caller supplied capture facts. A passed check does not independently establish that the TIFF pixels are genuine sensor samples or that the pair is a valid burst. The CLI writes source hashes and the manifest hash to `provenance.json`.

The separate holdout benchmark uses an analytic scene, four subpixel integration samples, and Poisson plus read noise. It measures synthetic reconstruction error with known truth. It does not establish camera-specific optical blur, noise, or color behavior.

## Import from Sony ARW

Run `python computational/verified_arw.py imported A.ARW B.ARW` with distinct originals. The import preserves unrotated visible sensor order, records orientation and margins, subtracts per-phase black and clips all channels at the lowest corrected white. For the four uploaded fixtures the corrected ceiling is 14848. For a confirmed matching pair use `python computational/omega_pipeline.py products imported/frame0.tiff imported/frame1.tiff --input-manifest imported/input.json --white 14848 --auto-noise`. Use the actual manifest ceiling for other captures. Keep the original files for verification. Large fractional-shift solves can exhaust memory. Start with patches until tiled reconstruction is validated.

Use `--tile-size 512` to limit the inverse operator footprint. The patch solver has a fractional translation regression test. Input arrays and variance estimation still scale with burst length. See computational/benchmark_aligned_scaling.py for the separate 32-frame aligned synthetic experiment.
