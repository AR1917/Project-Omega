# Experimental offline work through Sprint 30

From the repository root with computational requirements installed, run

    python computational/omega_studio.py overlay review DSC00626.ARW DSC00627.ARW
    python computational/omega_studio.py clean street a.tif b.tif c.tif
    python computational/omega_studio.py hdr bracket normal.tif short.tif --exposures 1 0.25

Each destination must be new. Open review/index.html locally for opacity and difference controls. The PNG previews approximate display gamma. Inspect aligned.tiff and support.tiff for full-size geometry. The first frame sets the canvas. Global feature alignment can fail with parallax or subject motion. Use --aligned only for images already in register.

Use matching linear RGB `uint16` or finite `float32` TIFFs with consistent color balance (`omega_studio.read()` accepts both `uint16` and `float32` TIFFs so `result.tiff` outputs round-trip cleanly). ARW processing uses each file's camera white balance. For quantitative HDR prepare identically developed TIFFs with known exposure ratios. HDR estimates reference-exposure float RGB codes using a 65000 clipping threshold and a local disagreement check. Inspect moving highlights manually. All-clipped pixels retain the reference. Stacks hold decoded frames in memory, then process strips.

Other modes are focus for local sharpness blending, clean for temporal median with at least three observations, nd for temporal averaging, and trails for the brightest whole RGB sample. Use fixed exposure for these. Moving occluders must clear each clean-plate region in a majority of frames.

Run python computational/benchmark_tiles.py for Sprint 24 seam checks. Sprint 25–26 use global model selection and an offline viewer. Sprint 27 interleave_rgb accepts four exact half-pixel sample positions in reference xy coordinates. Its synthetic test checks indexing and phase diversity only. Handheld resolution gains remain unmeasured.

For Sprint 29 use at least three independent covered exposures and three evenly illuminated unclipped flat fields with identical settings and processing. Repeat for each lens, zoom, aperture, focus and ISO. Use linear RGB TIFFs. `omega_calibrate.py` checks clipping at `--white 16383` by default (14-bit sensor saturation) and writes `.npz` profiles atomically.

    python computational/omega_calibrate.py profile.npz --dark d1.tif d2.tif d3.tif --flat f1.tif f2.tif f3.tif --settings "record actual settings here"

Load with numpy.load and pass dark and flat to sensor.calibrate. Verify on a separate flat field. Keep source hashes and settings with the profile. Real calibration and camera operation remain pending.

## Stack preflight

    omega-studio nd review DSC00626.ARW DSC00627.ARW --preflight --memory-budget-mib 4096

Open index.html in the output directory. The report shows capture differences and side-by-side aligned previews, with possible clipping, weak sharpness, disagreement and missing overlap marked on the rejection map. TIFF diagnostics use preview coordinates. The disagreements can come from motion, parallax or lighting. Inspect the full-resolution images before approving a stack. This review does not publish a fused image or automatically change the stack weights.

Use the memory budget option on a normal stack command to reject oversized jobs before decoding input pixels. The estimate includes retained RGB frames, alignment and export scratch, and strip operations. It is a planning estimate on the desktop Studio path. Codec and OS allocation behavior can vary.
