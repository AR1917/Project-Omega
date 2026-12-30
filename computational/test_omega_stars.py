import numpy as np

from omega_stars import repeated_stars


def test_repeated_stars_ignore_transients_defects_and_foreground():
    y,x = np.indices((70,80))
    star = 170*np.exp(-((y-24)**2+(x-26)**2)/2.4)
    rng = np.random.default_rng(589)
    frames = np.rint(500+star+rng.normal(0,4,(4,70,80))).astype(np.uint16)
    frames[0,14,15]=950
    frames[:,36,39]=980
    frames[:,55,50]=980
    defects = np.zeros_like(y,bool)
    defects[36,39]=True
    rows = repeated_stars(frames,noise_dn=4,white=16383,sky=y<45,defects=defects)
    assert len(rows)==1 and abs(rows[0]["x"]-26)<.3
    assert abs(rows[0]["y"]-24)<.3 and rows[0]["peak_snr"]>10
