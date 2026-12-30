"""Deterministic synthetic comparison on flat and textured Bayer observations."""
import json
import numpy as np

from omega_spectral import fuse_spectral


def run():
    y,x = np.indices((96,112))
    rng = np.random.default_rng(367)
    results = []
    for texture in (False,True):
        truth = 1800+70*(2*(y%2)+x%2)+texture*150*np.sin(.81*x+.3*y)
        frames = np.rint(truth+rng.normal(0,8.,(4,*truth.shape))).astype(np.uint16)
        fused,_ = fuse_spectral(frames,[64]*4,white=4095,support=np.ones_like(frames,bool))
        row = dict(scene="texture" if texture else "flat",observations=4)
        for name,image in (("reference",frames[0]),("mean",frames.mean(0)),("spectral",fused)):
            phase_error=(image-truth)[::2,::2]
            spectrum = abs(np.fft.rfft2(phase_error))**2/phase_error.size**2
            row[name] = dict(rms_dn=float(np.sqrt(np.mean((image-truth)**2))),
                             high_band_variance_dn2=float(spectrum[:,10:].sum()))
        results.append(row)
    return results


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
