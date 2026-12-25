# Sprint 12 · Autofocus feedback and portrait assist

Android version `1.0-sprint12` with version code `113`. Target Sony ILCE-7M2 firmware 4.01.

App-controlled half-press focus confirmation requires the matching Android autofocus result. Sony face and focus-area callbacks are scoped to the camera session. Queued focus-area feedback expires on release, capture, or a newer half press. Direct-shutter mode uses the camera's own lock status.

Select **Portrait assist** under Alpha scope and use the camera's existing Face detection setting. A face must be observed in three consistent detections before the panel reports a stable track. Valid recent eye coordinates and sufficient blink confidence allow an eye guide. Otherwise the panel shows the face center. Missing faces, duplicate identifiers, recycled identifiers, and stale reports clear or downgrade the guide.

The indicator is drawn inside a face diagram. A camera profile is needed before coordinates can be mapped onto the live image or used to position an autofocus spot. Camera trials are pending for focus accuracy, the behavior of lens and body combinations, tracking, and eye-target performance.

The release records the host regression and APK checks in [SPRINT12_CHECKPOINT.json](SPRINT12_CHECKPOINT.json). The persistent runner retains the completed development phases and resumes the 4.01 RAW and physical checks when evidence is supplied.
