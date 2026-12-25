# ALPHA UNLOCKED 2.0 DEV13 — Composition Studio

Development build, not production-certified. Extends DEV12 without modifying camera application source. Local macOS desktop companion; no mandatory cloud, account or subscription. Existing computational modules retained. No firmware modification.

## Install and run on Mac
Use a Python installation with Tk (e.g. python.org Python 3.12); from the extracted project:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r computational/requirements.txt
python computational/composition_gui.py
```

Select photographs, set format, crop strength and minimum megapixels, Analyze, select alternatives or type crop coordinates, review side-by-side, approve/export to a new TIFF. Next skips/rejects the current photo. Approved ranked styles increment a local bounded preference counter. Reset reloads original. Straighten uses line consensus and refuses if protected regions are detected. Perspective accepts manually supplied normalized quadrilateral and refuses protected regions; automatic perspective estimation is not implemented. No generative fill or upscaling. TIFF export is uncompressed and uses original decoded pixels for crop-only operations; geometric operations resample. ARW uses LibRaw/rawpy with camera white balance, 16-bit sRGB, no automatic brightness. This is a developed image, not untouched sensor samples. TIFF ICC profile retained where available; other metadata not preserved. JPEG/PNG color profile and orientation handling are not comprehensive. Do not use those inputs for color-critical workflows yet.

Batch proposal generation (does not export unapproved edits):

```sh
python computational/composition.py /path/to/input /path/to/proposals --format instagram --aggression .8 --min-pixels 8000000
```

Note: `--min-pixels` is pixels, not megapixels; use `8000000` for 8 MP. Add `--watch` for continuous polling; stop with Ctrl-C. Watch waits for two identical size/mtime observations. Proposal JSON is published without overwrite. GUI review currently reanalyzes selected files rather than importing batch JSON. Output folder must differ from input. Watch not a background service. Batch processes directory nonrecursively.

## Coverage and limits
- Haar face detector and pretrained HOG pedestrian detector bundled with OpenCV; saliency/line heuristics for other subjects. No broad semantic detector or learned aesthetic model. Detection may miss important subjects; review mandatory.
- Rule of thirds, golden ratio, symmetry, balance, retained line length, boundary saliency, area and preference heuristics. Leading-line score does not infer convergence on a subject. Alternative ranks are heuristics, not objectively measured aesthetics. Structural protection is long vertical edges, not semantic architecture recognition. Strict protection may return no candidates. Boundary flags are contrast regions, not object classifications.
- Original, landscape, portrait, Instagram 4:5, square, wallpaper 16:9; strict area constraints. Cropping never upscales. Minimum fraction = 1 - 0.65 * aggression. Default 8 MP. Output TIFF published atomically without overwriting via same-directory hard link (requires supporting filesystem, e.g. APFS).
- Geometry is explicit review-only; rotation uses Lanczos interpolation and rejects empty border. Perspective manual only. No content synthesis. User must review missed subjects and interpolation artifacts.
- `verified_stack.fuse` accepts 2–8 same-exposure linear RGB frames, chooses sharpest by Laplacian variance, reuses phase-correlation translation, rejects low-confidence or high-disagreement frames, erodes motion mask and reports support. Does not validate exposure metadata; noise can bias sharpness metric. Full-frame desktop memory, not camera-side. Existing `reconstruction.reconstruct` 2x experimental method retained; no new genuine-resolution claims. No native multi-frame capture/stack integration in this release.
- 75 Python tests passed (66 inherited + 9 new); existing Java desktop tests passed. No rawpy installed in test environment, no actual Sony ARW fixture, no macOS GUI execution, no human aesthetic validation, no full Android build. Production release blocked by those items, general semantic subject detection, automatic perspective estimation, batch review integration, performance and color/metadata validation.

## Release gates
1. Real ILCE-7M2 ARW fixtures, camera WB/color and orientation validation; 16-bit TIFF comparison, original hashes, metadata and ICC checks.
2. Mac M2 installation and UI acceptance; profile memory/time with 24 MP files, corrupt input and folder watch stress tests.
3. Local semantic detector with licensed pinned weights and confidence calibration; compare protection recall on portraits, architecture, street, landscapes. Test aesthetic ranking with human approvals and rejection feedback.
4. Automatic perspective with confidence and transformed protected regions, geometry distortion limits; batch review and persistent decisions; no unattended destructive edits.
5. Multi-frame exposure metadata checks, actual handheld registration, noise and resolution benchmarking; camera-side implementation remains separate.
