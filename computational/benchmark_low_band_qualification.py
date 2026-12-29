"""Independent phase-safe low-band tests. Synthetic, with known translations."""
import json
import numpy as np

from cfa_multiscale import fuse_low_band


def run():
    y, x = np.indices((104, 128))
    phase = y%2+x%2
    scenes = [
        ("ramp", lambda u,v: 3*u+2*v),
        ("gradient", lambda u,v: .03*u*v),
        ("diagonal", lambda u,v: 250*np.tanh((u-.8*v-18)/2)),
        ("vertical", lambda u,v: 250*np.tanh((u-48)/2)),
        ("horizontal", lambda u,v: 250*np.tanh((v-44)/2)),
        ("sinusoid", lambda u,v: 180*np.sin(.18*u+.07*v)),
        ("mesh", lambda u,v: 150*np.sin(.3*u)*np.cos(.25*v)),
        ("moire", lambda u,v: 180*np.sin(1.9*u+.24*v)),
        ("color", lambda u,v: (phase-1)*220*np.sin(.5*u+.27*v)),
        ("shadow", lambda u,v: -2100+70*np.sin(.06*u)),
        ("highlight", lambda u,v: 3900+600*np.tanh((u-v)/3)),
    ]
    rows = []
    for name, scene in scenes:
        truth = np.clip(2500+scene(x,y),0,6500)
        for seed in (241, 811, 1093):
            rng = np.random.default_rng(seed)
            for dy, dx in ((1, -1), (-.625, 1.25)):
                def capture(signal):
                    return np.rint(np.clip(signal+rng.normal(0,6,x.shape),0,6500)).astype(np.uint16)
                src, ref = capture(2500+scene(x-dx,y-dy)), capture(truth)
                fused, weight = fuse_low_band(ref, src, (dy,dx), noise_dn=6, white=6500)
                core = np.s_[16:-16, 16:-16]
                rows.append(dict(scene=name, seed=seed, shift_yx=[dy,dx],
                                 reference_rms_dn=float(np.sqrt(np.mean((ref-truth)[core]**2))),
                                 fused_rms_dn=float(np.sqrt(np.mean((fused-truth)[core]**2))),
                                 support=float((weight[core]>0).mean())))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
