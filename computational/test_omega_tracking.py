import numpy as np
from omega_tracking import SubjectTrack


def scene(patch,x,y,duplicate=None):
    a = np.full((100,128),60,np.uint8)
    a[y:y+24,x:x+24] = patch
    if duplicate:
        x,y = duplicate
        a[y:y+24,x:x+24] = patch
    return a


def test_follows_selected_region_and_latches_loss():
    patch = np.random.default_rng(489).integers(20,240,(24,24),dtype=np.uint8)
    track = SubjectTrack(scene(patch,25,32),[25,32,24,24],0)
    one = track.update(scene(patch,29,30),.04)
    two = track.update(scene(patch,33,28),.08)
    assert one["roi"]==[29,30,24,24]
    assert two["velocity_xy_px_s"]==[100,-50] and two["prediction_residual_px"]==0
    assert track.update(np.zeros((100,128),np.uint8),.12)["state"]=="lost"
    assert track.update(scene(patch,37,26),.16)["roi"] is None
    track.stop()
    assert track.update(scene(patch,37,26),.20)["state"]=="off"


def test_rejects_two_equally_plausible_targets_and_stale_timing():
    patch = np.random.default_rng(485).integers(20,240,(24,24),dtype=np.uint8)
    first = scene(patch,45,32)
    track = SubjectTrack(first,[45,32,24,24],0,radius=28)
    report = track.update(scene(patch,31,32,duplicate=(58,32)),.04)
    assert report["reason"]=="ambiguous_match"
    track = SubjectTrack(first,[45,32,24,24],0)
    assert track.update(first,.45)["reason"]=="preview_timing"
