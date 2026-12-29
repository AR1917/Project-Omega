"""Independent linear sensor simulations. Frequencies in cycles per sensor pixel."""
import json
import cv2
import numpy as np
from cfa_inverse import reconstruct


def edge_response(frame, distance):
    bins = np.floor((distance + 16)*4).astype(int)
    valid = (bins >= 0) & (bins < 128)
    esf = np.bincount(bins[valid], frame[valid])/np.bincount(bins[valid])
    spectrum = abs(np.fft.rfft(np.diff(esf)*np.hanning(127), 2048))
    spectrum /= spectrum[0]
    def crossing(level):
        hits = np.flatnonzero(spectrum[:257] <= level)
        if not len(hits):
            return None
        k = hits[0]
        return float((k-1+(spectrum[k-1]-level)/(spectrum[k-1]-spectrum[k]))/512)
    return dict(mtf50=crossing(.5), mtf10=crossing(.1),
                overshoot_dn=float(max(0, esf.max()-4000, 1000-esf.min())))


def audit():
    y, x = np.indices((192, 256))
    channel = y%2+x%2
    shift = (-.75, 1.375)
    results = []
    for kind in ("edge", "color", "texture", "flat", "motion"):
        def sample(dy, dx):
            signal = np.zeros_like(x, float)
            for a in (-.25, .25):
                for b in (-.25, .25):
                    u, v = x+b-dx, y+a-dy
                    value = np.full_like(u, 2500.)
                    if kind == "edge":
                        value += 1500*np.tanh((u-.173*v-110)/1.7)
                    elif kind == "texture":
                        value += 300*np.sin(1.42*u+.7*v)
                    elif kind == "color":
                        value += (channel-1)*400*np.sin(1.9*u+.23*v)
                    elif kind == "motion" and dy:
                        value[65:125, 80:160] += 1200
                    signal += value/4
            return signal
        truth = sample(0, 0)
        source = sample(*shift)
        for seed in (507, 613, 719):
            rng = np.random.default_rng(seed)
            def noisy(a):
                return np.rint(rng.poisson(a*4)/4+rng.normal(0, 3, a.shape)).astype(np.uint16)
            ref, src = noisy(truth), noisy(source)
            output = reconstruct((ref, src), ((0, 0), shift), white=16383,
                                 noise_dn=25, noise_model=(3, .25))
            case = dict(scene=kind, seed=seed)
            for name, frame in (("single", ref), ("inverse", output)):
                err = frame-truth
                scores = dict(rms_dn=float(np.sqrt(np.mean(err**2))))
                if kind == "edge":
                    dist = (x-.173*y-110)/np.hypot(1, .173)
                    scores.update(edge_response(frame, dist))
                    scores["edge_alternating_error_dn"] = float(
                        np.std(np.diff(err, axis=0)[abs(dist[:-1]) < 3])/2)
                if kind == "texture":
                    scores["contrast_transfer"] = float(np.mean(err*(truth-2500))/truth.var()+1)
                    rgb = cv2.cvtColor(np.rint(frame).astype(np.uint16), cv2.COLOR_BayerRGGB2RGB)
                    scores["false_chroma_dn"] = float(np.std(rgb[:,:,0].astype(float)-rgb[:,:,2]))
                if kind in ("flat", "color"):
                    power = abs(np.fft.fft2(err-err.mean()))**2/err.size**2
                    radius = np.hypot(np.fft.fftfreq(len(y))[:,None], np.fft.fftfreq(x.shape[1]))
                    scores["band_power_dn2"] = np.histogram(radius, [0,.1,.25,.4,.71], weights=power)[0].tolist()
                if kind == "motion":
                    scores["changed_core_fraction"] = float(np.mean(frame[72:118,88:152] != ref[72:118,88:152]))
                case[name] = scores
            results.append(case)
    return results


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
