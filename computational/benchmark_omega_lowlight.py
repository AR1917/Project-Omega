"""Compare chroma noise and luminance drift on a synthetic low-light target."""
import json
import numpy as np
from omega_lowlight import LUMA, denoise_chroma


def run():
    y,x = np.indices((96,112))
    scene = np.repeat((180+25*np.sin(.11*x))[...,None],3,axis=2)
    scene[40:44,51:55,0] += 90
    protected = np.zeros(y.shape,bool)
    protected[40:44,51:55] = True
    rng = np.random.default_rng(533)
    observed = scene+rng.normal(0,[10,3,7],scene.shape)
    output,changed = denoise_chroma(observed,[109,58],white=4095,protected=protected)
    def rms(image):
        d = image-scene
        return float(np.sqrt(np.mean((d[..., [0,2]]-d[...,1,None])**2)))
    return dict(reference_chroma_rms_dn=rms(observed),denoised_chroma_rms_dn=rms(output),
                maximum_luminance_drift_dn=float(np.max(abs((output-observed)@LUMA))),
                protected_changes=int(changed[protected].sum()))


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
