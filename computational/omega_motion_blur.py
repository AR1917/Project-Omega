"""Offline motion guidance and restoration for measured, supported observations."""
import cv2
import numpy as np

if __package__:
    from .reconstruction import deconvolve
else:
    from reconstruction import deconvolve


def trajectory_psf(offsets_yx, dwell, *, max_span=6.):
    """Rasterize a calibrated image-motion trajectory into a normalized PSF."""
    points, weights = np.asarray(offsets_yx,float), np.asarray(dwell,float)
    if (points.ndim!=2 or points.shape[1]!=2 or len(points)<2 or weights.shape!=(len(points),)
            or not np.isfinite(points).all() or not np.isfinite(weights).all()
            or np.any(weights<=0) or not 0<max_span<=12):
        raise ValueError("Expected finite trajectory points and positive dwell")
    # Limit extent before centering to prevent kernels with no recoverable detail.
    points = points-points[0]
    if not np.isfinite(points).all() or max(np.ptp(points,axis=0))>max_span:
        raise ValueError("Trajectory exceeds the mild-blur budget")
    weights = weights/weights.max()
    weights /= weights.sum()
    points -= np.average(points,axis=0,weights=weights)
    radius = int(np.ceil(np.max(abs(points))))+1
    psf = np.zeros((2*radius+1,)*2)
    origin = np.floor(points).astype(int)
    fy,fx = (points-origin).T
    for dy, wy in enumerate((1-fy,fy)):
        for dx, wx in enumerate((1-fx,fx)):
            np.add.at(psf,(origin[:,0]+radius+dy,origin[:,1]+radius+dx),weights*wy*wx)
    return psf


def restore_patch(image, psf, *, method="wiener", white, noise_ratio=.04, gain_limit=2.5):
    """Return a bounded candidate on an unclipped linear RGB patch.

    PSF coordinates denote forward blur offsets. The reference is retained
    at its borders, or entirely when saturation or severe attenuation blocks
    a trustworthy inversion.
    """
    a,k = np.asarray(image,float),np.asarray(psf,float)
    if (a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<24
            or not np.isfinite(a).all() or not np.isfinite(white) or white<=0
            or a.min()<0 or a.max()>white
            or k.ndim!=2 or max(k.shape)>31 or any(n<1 or n%2==0 for n in k.shape)
            or not np.isfinite(k).all() or k.min()<0 or k.max()<=0
            or not np.isfinite(noise_ratio) or noise_ratio<=0 or not 1<=gain_limit<=4
            or method not in ("wiener","richardson_lucy")):
        raise ValueError("Invalid unclipped patch or restoration parameters")
    if np.any(a>=white):
        return a.copy(),dict(applied=False,reason="clipped_patch")
    k = k/k.max()
    k /= k.sum()
    ry,rx = np.array(k.shape)//2
    if not (ry or rx) or np.count_nonzero(k)==1 and k[ry,rx]==1:
        return a.copy(),dict(applied=False,reason="identity_psf")
    pad = max(8,2*max(ry,rx))
    padded = np.pad(a,((pad,pad),(pad,pad),(0,0)),mode="reflect")
    kernel = np.zeros(padded.shape[:2])
    kernel[:k.shape[0],:k.shape[1]] = k
    transfer = np.fft.rfft2(np.roll(kernel,(-ry,-rx),axis=(0,1)))
    weak = float((abs(transfer)<.15).mean())
    if weak>.25 or min(a.shape[:2])<=2*pad:
        return a.copy(),dict(applied=False,reason="insufficient_frequency_support",weak_fraction=weak)
    if method=="wiener":
        inverse = transfer.conj()/(abs(transfer)**2+noise_ratio)
        inverse *= np.minimum(1,gain_limit/np.maximum(abs(inverse),1e-12))
        inverse[0,0] = 1
        filtered = np.fft.irfft2(np.fft.rfft2(padded,axes=(0,1))*inverse[...,None],
                                 s=padded.shape[:2],axes=(0,1))[pad:-pad,pad:-pad]
    else:
        if not np.allclose(k,k[::-1,::-1]):
            raise ValueError("Richardson-Lucy comparison requires a symmetric PSF")
        filtered = deconvolve(a/white,k)*white
    # Preserve the original at frame boundaries and cap excursions to local extrema.
    hood = np.ones((3,3),np.uint8)
    filtered = np.clip(filtered,cv2.erode(a,hood),cv2.dilate(a,hood))
    y,x = np.indices(a.shape[:2])
    edge = np.minimum.reduce((y,x,a.shape[0]-1-y,a.shape[1]-1-x))
    blend = np.clip(edge/pad,0,1)[...,None]
    return a+blend*(filtered-a),dict(applied=True,method=method,weak_fraction=weak)


def preview_shake(first, second, *, background, sample_s, age_s, exposure_s,
                  sensor_per_preview, blur_limit=.75):
    """Use mutually consistent feature tracks to predict short-exposure blur.

    Timing and preview-to-sensor scale are measured inputs. This reports
    image-plane motion, not angular displacement or camera AF behavior.
    """
    if (first.ndim!=2 or first.shape!=second.shape or first.dtype!=np.uint8
            or second.dtype!=np.uint8 or min(first.shape)<48
            or background.shape!=first.shape or background.dtype!=bool
            or np.shape(sensor_per_preview)!=(2,)
            or not np.isfinite([sample_s,age_s,exposure_s,blur_limit,*sensor_per_preview]).all()
            or not 0<sample_s<=.3 or age_s<0 or exposure_s<=0 or blur_limit<=0
            or min(sensor_per_preview)<=0):
        raise ValueError("Invalid preview, calibration or timing")
    if age_s>sample_s or exposure_s>2*sample_s:
        return dict(state="unknown",reason="timing_outside_prediction_window")
    safe = cv2.erode(background.astype(np.uint8),np.ones((21,21),np.uint8))
    points = cv2.goodFeaturesToTrack(first,200,.015,8,mask=safe)
    if points is None or len(points)<12:
        return dict(state="unknown",reason="insufficient_features")
    track,good,_ = cv2.calcOpticalFlowPyrLK(first,second,points,None)
    if track is None or not np.any(good):
        return dict(state="unknown",reason="insufficient_tracks")
    back,bgood,_ = cv2.calcOpticalFlowPyrLK(second,first,track,None)
    if back is None:
        return dict(state="unknown",reason="inconsistent_tracks")
    candidate = (good.ravel()>0)&(bgood.ravel()>0)&(np.linalg.norm(back[:,0]-points[:,0],axis=1)<.35)
    displacement = (track-points)[candidate,0,::-1]
    if len(displacement)<12:
        return dict(state="unknown",reason="inconsistent_tracks")
    center = np.median(displacement,axis=0)
    keep = np.linalg.norm(displacement-center,axis=1)<.75
    if keep.sum()<12 or keep.mean()<.7:
        return dict(state="unknown",reason="background_motion_disagrees")
    # Coordinate order is y,x in sensor pixels.
    calibration = np.asarray(sensor_per_preview)
    velocity = np.median(displacement[keep],axis=0)*calibration/sample_s
    scatter = np.linalg.norm((displacement[keep]*calibration/sample_s-velocity),axis=1)
    predicted = float(np.linalg.norm(velocity)*exposure_s)
    uncertainty = float(np.percentile(scatter,90)*exposure_s)
    return dict(state="steady" if predicted+uncertainty<=blur_limit else "motion_warning",
                sensor_velocity_yx=velocity.tolist(),predicted_blur_px=predicted,
                scatter_blur_px=uncertainty,accepted_tracks=int(keep.sum()))
