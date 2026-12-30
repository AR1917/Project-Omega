"""Compare matched temporal weighting with a simple mean on synthetic RAW."""
import json
import numpy as np

from omega_temporal import matched_stack, multiscale_update


def run():
    rng = np.random.default_rng(367)
    y,x = np.indices((160,192))
    truth = 1800+180*np.sin(.72*x+.18*y)+90*(x%2+y%2)
    noise = [4,8,4,12]
    frames = [np.rint(truth+rng.normal(0,s,truth.shape)).astype(np.uint16) for s in noise]
    simple = np.mean(frames,axis=0)
    weighted,n_eff,_ = matched_stack(frames,[s*s for s in noise],white=4095)
    low,report = multiscale_update(frames[0],weighted,np.ones(truth.shape,bool),[0,1],[1,1])
    def rms(image):
        return float(np.sqrt(np.mean((image-truth)**2)))
    return dict(reference_dn=rms(frames[0]),simple_mean_dn=rms(simple),
                inverse_variance_dn=rms(weighted),low_band_dn=rms(low),
                mean_n_eff=float(n_eff.mean()), mean_band_weights=report)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
