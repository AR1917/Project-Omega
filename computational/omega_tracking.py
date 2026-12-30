"""Offline, fixed-size region tracking for an explicitly selected subject."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


class SubjectTrack:
    """Bounded image-space tracking with a fixed appearance reference."""

    def __init__(self, image, roi, timestamp, *, radius=24, max_interval=.25):
        if (image.ndim!=2 or image.dtype!=np.uint8 or len(roi)!=4
                or any(type(v) is not int for v in roi)
                or type(radius) is not int or not 4<=radius<=128
                or not np.isfinite(timestamp) or not np.isfinite(max_interval)
                or max_interval<=0):
            raise ValueError("Expected an 8-bit grayscale preview and integer ROI")
        x,y,w,h = roi
        height,width = image.shape
        if not (12<=w<=256 and 12<=h<=256 and 0<=x<=width-w and 0<=y<=height-h):
            raise ValueError("ROI must fit within the preview")
        self.template = image[y:y+h,x:x+w].copy()
        if self.template.std()<10:
            raise ValueError("ROI has insufficient texture")
        self.template.setflags(write=False)
        self.shape = image.shape
        self.roi = list(roi)
        self.timestamp = timestamp
        self.radius = radius
        self.max_interval = max_interval
        self.velocity = None
        self.state = "tracking"

    def stop(self):
        self.state = "off"

    def _lose(self, reason):
        self.state = "lost"
        return dict(state="lost",reason=reason,roi=None)

    def update(self, image, timestamp):
        if self.state!="tracking":
            return dict(state=self.state,roi=None)
        if image.shape != self.shape or image.dtype!=np.uint8 or not np.isfinite(timestamp):
            raise ValueError("Expected unchanged preview geometry and finite timestamp")
        dt = timestamp-self.timestamp
        if not 0<dt<=self.max_interval:
            return self._lose("preview_timing")
        x,y,w,h = self.roi
        # Search stays bounded around the preceding confirmed observation.
        r = self.radius
        x0,y0 = max(0,x-r),max(0,y-r)
        x1,y1 = min(self.shape[1],x+w+r),min(self.shape[0],y+h+r)
        search = image[y0:y1,x0:x1]
        scores = cv2.matchTemplate(search,self.template,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(px,py) = cv2.minMaxLoc(scores)
        if peak<.86:
            return self._lose("appearance_changed")
        # Exclude neighboring samples of the same peak, not separate subjects.
        suppress = max(2,min(w,h)//5)
        scores[max(0,py-suppress):py+suppress+1,max(0,px-suppress):px+suppress+1] = -1
        margin = peak-float(scores.max())
        if margin<.08:
            return self._lose("ambiguous_match")
        crop = search[py:py+h,px:px+w].astype(np.float32)
        if crop.std()<.6*self.template.std() or abs(crop-self.template).mean()>28:
            return self._lose("appearance_changed")
        position = np.array([x0+px,y0+py],float)
        delta = position-[x,y]
        if np.max(abs(delta)) >= r:
            return self._lose("search_limit")
        residual = None
        if self.velocity is not None:
            residual = float(np.linalg.norm(delta-self.velocity*dt))
            if residual>max(4,r*.4):
                return self._lose("motion_disagreement")
        self.velocity = delta/dt
        self.timestamp = timestamp
        self.roi = [int(position[0]),int(position[1]),w,h]
        return dict(state="tracking",roi=self.roi.copy(),correlation=peak,margin=margin,
                    velocity_xy_px_s=self.velocity.tolist(),prediction_residual_px=residual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roi",nargs=4,type=int,required=True,metavar=("X","Y","W","H"))
    parser.add_argument("--fps",type=float,required=True,help="Known cadence for this offline sequence")
    parser.add_argument("--radius",type=int,default=24)
    parser.add_argument("frames",nargs="+",type=Path,help="Ordered grayscale preview images")
    args = parser.parse_args()
    if not np.isfinite(args.fps) or args.fps<=0 or len(args.frames)<2:
        parser.error("Supply a positive cadence and two or more frames")

    def read(path):
        frame = cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        if frame is None:
            parser.error(f"Cannot read preview {path}")
        return frame

    tracker = SubjectTrack(read(args.frames[0]),args.roi,0.,radius=args.radius)
    result = [dict(state="initialized",roi=args.roi)]
    for i,path in enumerate(args.frames[1:],1):
        result.append(tracker.update(read(path),i/args.fps))
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
