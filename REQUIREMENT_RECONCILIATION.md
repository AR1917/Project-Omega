# Requirement reconciliation

The trace ledger assigns a unique OMEGA ID to every actionable line in all 73 master sections. It includes source line numbers, repository evidence pointers, tests and a conservative status. A section-level evidence pointer means partial coverage only. It does not imply that every feature in that section works. Unassessed entries require a file-level audit. The generator is deterministic and can be rerun after master edits.

## Duplicates

- Original RAW preservation appears in sections 10, 11, 28, 47, 54 and 72. One policy in AGENTS.md governs every workflow.
- Alignment appears in sections 15–19, 22–24, 32–33, 44 and 52–54. Sprint 24 starts a shared registration component for RAW Mean, with later adapters for other formats.
- Non-destructive editing, sidecars, versioning and recovery recur in sections 27, 45–48 and 51. They share the original-preservation and staged-export requirements.
- Noise, detail and motion metrics recur in sections 14, 22, 26, 50 and 52–54. The benchmark framework should define common metrics.

## Conflicts resolved

- The earlier runner's 30-second Codex cycle conflicts with section 64's prohibition on repeated AI calls. Keep the existing runner for inspection but do not activate repetitive Codex polling. Deterministic local checks remain available.
- The Sprint 23 host checkpoint and the master specification's physical validation rule have different scopes. Label the checkpoint host verified and retain camera validation as pending.
- Earlier small, even-pixel RAW translations are a narrower implementation than the master universal registration requirement. Keep the proven path while adding broader transforms behind explicit confidence checks.
- The master calls for DSC00627 and DSC00628. The supplied files are DSC00628 and DSC00634. Use the actual uploads and mark DSC00627 missing.

## Missing evidence and definitions

- Neither uploaded photograph is a controlled matched burst. Odd-pixel, subpixel and parallax quality need controlled captures or synthetic ground truth.
- No uncompressed firmware 4.01 ARW was supplied.
- Physical camera runtime, firmware compatibility, installation and rollback have no observed evidence in this workspace.
- Official source URLs and verification dates for a full manufacturer and software feature audit remain open.
- Color charts, lens calibration captures, dark frames and flat frames are absent. Measured sensor and lens calibration values cannot be inferred from the supplied photos.
- Acceptance thresholds for universal registration under large parallax, occlusion and scene change need scenario-specific definitions. The provisional 0.25-pixel target applies to suitable controlled subpixel scenes.
