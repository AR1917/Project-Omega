"""Injected CFA defects and held-out shot/read model qualification."""
import json
import numpy as np
from omega_sensor_calibration import fit_defects, qualify_phase_noise, repair_defects


def run():
    rng = np.random.default_rng(223)
    y,x = np.indices((64,72))
    phase = 2*(y%2)+x%2
    gain = .15+.15*phase
    dark = lambda: np.rint(rng.normal(512,4,(8,*y.shape))).astype(np.uint16)

    def flats(levels):
        return np.stack([np.rint(512+s+rng.normal(0,np.sqrt(16+s*gain),
                   (2,*y.shape))).astype(np.uint16) for s in levels])

    noise = qualify_phase_noise(dark(),flats([400,1000,2200,2800]),
                               dark(),flats([850,1800]),white=4095)
    d = dark()
    f = flats([950,1200,1600,2100]).reshape((8,*y.shape))
    d[:,:,20] += 300
    d[:,13,15] += 600
    d[0,10,10] += 600
    f[:,31,33] = 600
    found = fit_defects(d,f,white=4095)
    injected = np.zeros(y.shape,bool)
    injected[:,20] = True
    injected[13,15] = injected[31,33] = True
    truth = (700+100*phase).astype(np.uint16)
    data = truth.copy()
    data[injected] = 50
    output,provenance = repair_defects(data,found["defects"],white=4095)
    return dict(injected_sites=int(injected.sum()), detected_sites=int(found["defects"].sum()),
                false_replacements=int(((provenance!=0)&~injected).sum()),
                repairs_equal_truth=int((output[injected]==truth[injected]).sum()),
                transient_excluded=bool(found["transient_dark"][10,10] and not found["defects"][10,10]),
                noise=noise)


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
