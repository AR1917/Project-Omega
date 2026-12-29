"""Native-pixel comparison for RGB16 sRGB. Metrics are diagnostics, not proof of fidelity."""
import numpy as np
import cv2
if __package__:
    from .editorial import validate, srgb_to_linear
else:
    from editorial import validate, srgb_to_linear


def region(a, x, y, width=384, height=384):
    validate(a)
    if any(not isinstance(v,(int,np.integer)) for v in (x,y,width,height)) or min(x,y)<0 or min(width,height)<1 or x+width>a.shape[1] or y+height>a.shape[0]:
        raise ValueError('Region outside native frame')
    return a[y:y+height,x:x+width]


def compare(base, candidate, tile=256):
    """Bounded-row diagnostics; never automatically approve changed pixels."""
    validate(base);validate(candidate)
    if base.shape!=candidate.shape or not isinstance(tile,int) or tile<1:raise ValueError('Matching native geometry required')
    changed=clipped=dark=0; total=base.shape[0]*base.shape[1]; squared=0.; peak=0
    for y in range(0,len(base),tile):
        a=base[y:y+tile]; b=candidate[y:y+tile]
        d=b.astype(np.int32)-a.astype(np.int32)
        changed+=np.count_nonzero(np.any(d!=0,axis=2))
        clipped+=np.count_nonzero(np.any((b==65535)&(a<65535),axis=2))
        dark+=np.count_nonzero(np.any((b==0)&(a>0),axis=2))
        squared+=np.sum(d.astype(np.float64)**2);peak=max(peak,int(np.max(abs(d))))
    return dict(pixels=total,changed=int(changed),new_highlight_clipped=int(clipped),new_black_clipped=int(dark),rmse=float(np.sqrt(squared/(3*total))),max_delta=peak,automatic_accept=changed==0,blocked=bool(clipped or dark))


def patch_metrics(a):
    """Linear luminance diagnostics for user-selected same-coordinate patches.
    Gradient and residual energy can rise from noise, not just real detail.
    """
    validate(a)
    if min(a.shape[:2])<8:raise ValueError('Patch too small')
    l=srgb_to_linear(a.astype(np.float32)/65535)@np.array([.2126,.7152,.0722],np.float32)
    gx=cv2.Sobel(l,cv2.CV_32F,1,0,ksize=3)/8;gy=cv2.Sobel(l,cv2.CV_32F,0,1,ksize=3)/8
    r=l-cv2.GaussianBlur(l,(5,5),1)
    return dict(gradient_rms=float(np.sqrt(np.mean(gx[2:-2,2:-2]**2+gy[2:-2,2:-2]**2))),residual_rms=float(np.sqrt(np.mean(r[2:-2,2:-2]**2))))


def write_cfa_crop_grid(path, reference, candidate, *, white, pattern="RGGB"):
    """Write native-pixel mosaic crops with synchronized coordinates."""
    import base64
    from pathlib import Path
    if (reference.shape != candidate.shape or reference.ndim != 2
            or reference.dtype != np.uint16 or candidate.dtype != np.uint16
            or not 0 < white <= 65535):
        raise ValueError("Expected two matched uint16 mosaics")
    h, w = reference.shape
    size = min(h, w, 128)
    points = (("Center", (h-size)//2, (w-size)//2),
              ("Mid-frame", (h-size)//2, (w-size)//4),
              ("Top left", 0, 0),("Top right", 0, w-size),
              ("Bottom left", h-size, 0),("Bottom right", h-size, w-size))
    cards = []
    for index, (title, y, x) in enumerate(points):
        images = []
        for label, frame in (("Reference", reference), ("Result", candidate)):
            codes = frame[y:y+size, x:x+size]
            pixels = np.rint(255*np.sqrt(np.minimum(codes/white, 1))).astype(np.uint8)
            ok, encoded = cv2.imencode(".png", pixels)
            if not ok:
                raise OSError("Could not encode crop")
            url = "data:image/png;base64,"+base64.b64encode(encoded).decode("ascii")
            images.append(f'<figure><img alt="{label}" src="{url}"><figcaption>{label}</figcaption></figure>')
        cards.append(f'<details id="crop{index}" open><summary>{title} ({x}, {y})</summary>'
                     +''.join(images)+'</details>')
    nav = ' '.join(f'<a href="#crop{i}">{label}</a>' for i,(label,*_) in enumerate(points))
    body = '\n'.join(cards)
    Path(path).write_text(f'''<!doctype html><meta charset="utf-8"><title>CFA crop review</title>
<style>body{{font:16px system-ui;max-width:850px;margin:2rem auto;color:#243041}}
nav a{{margin-right:1rem}}figure{{display:inline-block;margin:1rem}}img{{image-rendering:pixelated}}</style>
<h1>CFA crop review</h1><p>{pattern} sensor samples with identical display scaling.</p><nav>{nav}</nav>{body}''')
