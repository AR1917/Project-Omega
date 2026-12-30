"""Deterministic translation, photometric drift and ambiguity checks."""
import json
import time
import numpy as np

from omega_tracking import SubjectTrack


def run():
    rng = np.random.default_rng(490)
    patch = rng.integers(20,230,(36,40),dtype=np.uint8)
    def frame(x,y,gain=1.,distractor=False):
        a = np.full((160,192),75,np.uint8)
        pixels = np.clip(patch.astype(float)*gain,0,255).astype(np.uint8)
        a[y:y+36,x:x+40] = pixels
        if distractor:
            a[y:y+36,x+42:x+82] = pixels
        return a
    track = SubjectTrack(frame(25,90),[25,90,40,36],0,radius=56)
    errors = []
    start = time.perf_counter()
    for n in range(1,21):
        x,y = 25+2*n,90-n
        result = track.update(frame(x,y,gain=1+.004*n),n/25)
        errors.append(None if result["roi"] is None else float(np.linalg.norm(np.array(result["roi"][:2])-[x,y])))
    elapsed = time.perf_counter()-start
    result = track.update(frame(67,69,distractor=True),21/25)
    return dict(synthetic_frames=20, exact_roi_count=errors.count(0.),
                max_tracked_center_error_px=max((e for e in errors if e is not None),default=None),
                host_ms_per_frame=elapsed*1000/20, duplicate_state=result["state"],
                duplicate_reason=result.get("reason"), camera_verified=False)


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
