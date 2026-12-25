# DEV5 — bounded-memory processing groundwork

Cumulative DEV4 source plus `AlphaCfaRows.java` and `computational/refinement.py`.
- Java 8 portable row correction with supplied dark/column/row residuals and bounded output; directional green interpolation at interior red/blue sites. Not a complete demosaicer, not wired to RawFile or native JNI.
- Desktop halo-aware strip runner; caller may provide separate float memmap destination. Local bilateral filter demonstrated equivalent to whole-image result on synthetic input. Does not bound memory of arbitrary operations or full-image inputs.
- Desktop measured dark/banding correction, bilateral denoise, radial inverse mapping and vignetting gain, partial highlight estimation with explicit mask, focus winner selection with median label smoothing. Focus labels are ordinal frame indices; halo reduction is not demonstrated. Highlight estimates are not recovered measurements. Lens coefficients and noise calibration must be measured. Fully clipped RGB is not reconstructed.
- 148 Java checks and 61 Python tests passed (209 total). No Android build, physical camera or real RAW/lens validation. No changes to factory firmware, JNI, capture hooks or factory protection. Java correction is opt-in source only, not enabled.
- Next: integrate a bounded row-processing path into existing RawTools with explicit calibration identity, separate output and failure cleanup; complete CFA interpolation and test on real ARW; Android build and hardware validation before activation.
