"""Predict a rectangular edge under known shifts and measure inversion residual."""
import json
import numpy as np

if __package__:
    from .omega_cfa_model import area_observer, solve_patch
else:
    from omega_cfa_model import area_observer, solve_patch


def run():
    shape = (38,40)
    edge = 13
    colors = np.array([1400.,2400.,3100.])
    truth = np.broadcast_to(colors,(*shape,3)).copy()
    truth[:,edge:] *= 1.5
    reference = np.broadcast_to(colors*1.25,truth.shape).copy()
    y,x = np.indices((16,17))
    phase = y%2+x%2
    terms = []
    maximum_prediction_error = 0.
    for dy,dx in ((0,0),(0,.5),(.5,0),(.5,.5)):
        f,adj,valid = area_observer(shape,y.shape,shift_yx=(dy,dx))
        target = colors[phase]*(1+.5*np.clip(x+dx+1-edge/2,0,1))
        samples = target[valid]
        maximum_prediction_error = max(maximum_prediction_error,float(np.max(abs(f(truth)-samples))))
        terms.append((f,adj,samples,np.ones_like(samples)))
    result,support = solve_patch(reference,terms)
    test_forward, _, test_valid = area_observer(shape,y.shape,shift_yx=(.25,.25))
    test_target = (colors[phase]*(1+.5*np.clip(x+.25+1-edge/2,0,1)))[test_valid]
    def held_out(image):
        return float(np.sqrt(np.mean((test_forward(image)-test_target)**2)))
    def rms(image):
        return float(np.sqrt(np.mean(np.concatenate([f(image)-d for f,_,d,_ in terms])**2)))
    return dict(scene="analytic vertical rectangle", maximum_prediction_error_dn=maximum_prediction_error,
                supported_channel_fraction=float((support>0).mean()),
                reference_observation_rms_dn=rms(reference), solved_observation_rms_dn=rms(result),
                reference_holdout_rms_dn=held_out(reference), solved_holdout_rms_dn=held_out(result),
                unsupported_samples_changed=int((result[support==0]!=reference[support==0]).sum()))


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
