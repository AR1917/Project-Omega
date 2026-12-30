"""Experimental windowed temporal noise reduction on aligned Bayer phases."""
import numpy as np


def fuse_spectral(frames, variances, *, white, support, block=16):
    """Blend low-SNR reference frequencies with a matched temporal estimate.

    Inputs are registered, equal-exposure uint16 mosaics. The Boolean support
    excludes motion and occlusion per frame. A block with incomplete support
    in an auxiliary uses other observations or retains the reference.
    """
    a, v, valid = np.asarray(frames), np.asarray(variances,float), np.asarray(support)
    if (a.ndim!=3 or len(a)<2 or a.dtype!=np.uint16 or valid.shape!=a.shape
            or valid.dtype!=bool or v.shape!=(len(a),) or not np.isfinite(v).all()
            or np.any((v<1e-9)|(v>1e12)) or not 0<white<=65535
            or type(block) is not int or block<8 or block>64 or block%2
            or min(a.shape[1:])<2*block):
        raise ValueError("Invalid calibrated spectral burst")
    result = a[0].astype(float)
    contribution = np.zeros_like(result)
    window = np.outer(np.hanning(block+2)[1:-1],np.hanning(block+2)[1:-1])
    noise_energy = float(np.sum(window**2))
    step = block//2

    def starts(length):
        return sorted(set([*range(0,length-block+1,step),length-block]))

    for y,x in np.ndindex(2,2):
        phase = np.s_[y::2,x::2]
        pad = ((0,0),(step,step),(step,step))
        plane = np.pad(a[:,y::2,x::2],pad,mode="reflect")
        masks = np.pad(valid[:,y::2,x::2],pad,mode="reflect")
        h,w = plane.shape[1:]
        accum = np.zeros((h,w),float)
        den = np.zeros_like(accum)
        counts = np.zeros_like(accum)
        for top in starts(h):
            for left in starts(w):
                roi = np.s_[top:top+block,left:left+block]
                data = plane[:,roi[0],roi[1]]
                usable = (masks[:,roi[0],roi[1]] & (data<white)).all(axis=(1,2))
                den[roi] += window**2
                if not usable[0]:
                    continue
                accepted = np.flatnonzero(usable)
                if len(accepted)<2:
                    continue
                centered = data[accepted].astype(float)-data[0].mean()
                spectra = np.fft.rfft2(centered*window,axes=(-2,-1))
                precision = 1/v[accepted]
                delta = np.average(spectra-spectra[0],axis=0,weights=precision)
                noise_power = noise_energy/precision.sum()
                # Robust temporal power prevents a single observation from
                # assigning a stable-detail label to a transient frequency.
                power = np.median(abs(spectra)**2,axis=0)
                signal = np.maximum(power-noise_energy*np.median(v[accepted]),0.)
                mix = noise_power/(signal+noise_power)
                # Accept the temporal DC correction and retain reference detail at high SNR.
                mix[0,0] = 1
                correction = np.fft.irfft2(delta*mix,s=(block,block),axes=(-2,-1))
                accum[roi] += window*correction
                counts[roi] += window**2
        crop = np.s_[step:-step,step:-step]
        ok = masks[0][crop] & (plane[0][crop]<white)
        update = accum/np.maximum(den,.5)
        result[phase] += np.where(ok,update[crop],0)
        result[phase] = np.where(ok,np.clip(result[phase],0,white),plane[0][crop])
        contribution[phase] = np.where(ok,(counts/np.maximum(den,.5))[crop],0)
    return result, contribution
