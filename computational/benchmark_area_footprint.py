"""Noiseless prediction on point-sampled latent planes and area-integrated observations."""
import json
import numpy as np

from cfa_inverse import observation


def run():
    y, x = np.indices((144, 160), dtype=float)
    dy, dx = -.37, .23
    results = []
    for frequency in (.15, .6, 1.4):
        # Angular frequencies in radians per CFA phase pixel. Analytic box
        # integration gives exact attenuation with no sensor noise.
        scene = 1600 + 340*np.sin(frequency*x+.37*y)
        truth = (1600 + 340*np.sinc(frequency/4/np.pi)*np.sinc(.37/4/np.pi)
                 *np.sin(frequency*(x-dx)+.37*(y-dy)))
        errors = {}
        for kernel in ("bicubic", "area"):
            forward, _, valid = observation(scene.shape, (dy, dx), kernel=kernel)
            region = (y[valid] > 4) & (x[valid] > 4) & (y[valid] < 137) & (x[valid] < 153)
            errors[kernel] = float(np.sqrt(np.mean((forward(scene)-truth[valid])[region]**2)))
        results.append(dict(angular_frequency=frequency, rms_dn=errors))
    return {"cases": results, "latent_samples": "point sampled", "noise": "none"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
