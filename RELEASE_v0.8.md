# v0.8 — standalone focus assistance prototype
Adds nine-zone noise-thresholded preview texture assessment, with a low-detail warning and strongest texture zone in the existing warnings panel. Runs on the existing live-view worker when analysis is enabled; no network or desktop connection needed by this algorithm. Existing optional desktop stack engine retained unchanged.

Texture is not focus accuracy, face recognition, eye detection or AF confirmation. No native focus commands added. Existing Settings.java exposes Sony face-detection mode getters/setters, but supported modes and focus-coordinate control require physical verification. Next: benchmark preview processing, test existing face mode, investigate face coordinates and eye detection with opt-in controls. No firmware flashing.

43 Java assertions/checks and 7 Python tests passed on host. Android build and physical camera validation not performed. Existing video tools retained but not expanded. New feature uses existing warnings panel rather than a new menu.
