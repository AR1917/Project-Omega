"""Opt-in linear RGB chroma noise reduction with explicit protection masks."""
import cv2
import numpy as np

LUMA = np.array([.2126,.7152,.0722])


def denoise_chroma(image, variance, *, white, protected=None):
    """Shrink R−G and B−G residuals separately using known chroma variance.

    The reference luminance is preserved. Supply a protected mask for fine
    colored features. Clipped pixels and strong local boundaries bypass filtering.
    """
    a = np.asarray(image,float)
    if (a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<5
            or not np.isfinite(a).all() or not np.isfinite(white) or white<=0
            or a.min()<0 or a.max()>white):
        raise ValueError("Expected finite bounded linear RGB")
    variance = np.asarray(variance,float)
    if (variance.shape not in ((2,),(*a.shape[:2],2))
            or not np.isfinite(variance).all() or np.any(variance<=0)):
        raise ValueError("Supply positive variance for both chroma differences")
    if protected is not None and (protected.shape!=a.shape[:2] or protected.dtype!=bool):
        raise ValueError("Expected a Boolean protection mask")
    y = a @ LUMA
    chroma = a[..., [0,2]]-a[...,1,None]
    blur = lambda v: cv2.GaussianBlur(v,(5,5),1.)
    mean = blur(chroma)
    local_variance = np.maximum(0,blur(chroma**2)-mean**2)
    shrink = np.clip(variance/np.maximum(local_variance,variance),0,1)
    # A large outlier could be a real colored point light.
    safe = (np.abs(chroma-mean)<=3.5*np.sqrt(variance)).all(axis=-1)
    safe &= abs(y-blur(y)) <= 3*np.sqrt(np.sum(variance,axis=-1))
    safe &= (a.max(axis=-1)<white)&(a.min(axis=-1)>0)
    if protected is not None:
        safe &= ~protected
    safe = cv2.erode(safe.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    delta = shrink*(mean-chroma)
    correction = np.stack([delta[...,0],np.zeros_like(y),delta[...,1]],axis=-1)
    correction -= (correction @ LUMA)[...,None]
    # Scale the whole correction to stay in range without changing luminance.
    limits = np.ones_like(a)
    np.divide(white-a,correction,out=limits,where=correction>0)
    np.divide(-a,correction,out=limits,where=correction<0)
    gain = np.minimum(1,limits.min(axis=-1))*safe
    return a+gain[...,None]*correction, gain>0


def main():
    import argparse
    import hashlib
    from pathlib import Path

    import tifffile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path,help="Linear sRGB TIFF")
    parser.add_argument("output",type=Path,help="New float32 linear TIFF")
    parser.add_argument("--white",type=float,required=True)
    parser.add_argument("--variance",type=float,nargs=2,required=True,metavar=("RG","BG"))
    parser.add_argument("--protect",type=Path,help="Binary TIFF protection mask")
    args = parser.parse_args()
    with args.source.open("rb") as stream:
        before = hashlib.file_digest(stream,"sha256").hexdigest()
    source = tifffile.imread(args.source)
    mask = None if args.protect is None else tifffile.imread(args.protect)!=0
    result,_ = denoise_chroma(source,args.variance,white=args.white,protected=mask)
    with args.source.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=before:
            raise ValueError("Input changed during processing")
    with args.output.open("xb") as stream:
        tifffile.imwrite(stream,result.astype(np.float32),photometric="rgb",
                         metadata=dict(source_sha256=before,chroma_variances=args.variance))


if __name__=="__main__":
    main()
