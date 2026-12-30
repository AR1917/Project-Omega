import cv2
import numpy as np

from omega_peaking import focus_peaking, native_loupe


def test_noise_aware_peaking_distinguishes_focus_without_clipped_halos():
    rng = np.random.default_rng(497)
    y,x = np.indices((88,96))
    clean = 600+150*(x>52)
    sharp = clean+rng.normal(0,3,clean.shape)
    soft = cv2.GaussianBlur(sharp,(25,25),5)
    sharp[31:35,44:48] = 4095
    mask,score = focus_peaking(sharp,noise_dn=3,white=4095)
    _,blur_score = focus_peaking(soft,noise_dn=3,white=4095)
    assert score>blur_score
    assert mask[:,20:30].sum()==0
    assert not mask[28:38,41:51].any()


def test_native_loupe_preserves_indices_and_values_near_corner():
    raw = np.arange(64*84,dtype=np.uint16).reshape(64,84)
    crop,display,origin = native_loupe(raw,center_yx=(63,83),size=24,zoom=3)
    assert origin == (40,60)
    np.testing.assert_array_equal(crop,raw[-24:,-24:])
    np.testing.assert_array_equal(display[::3,::3],crop)
