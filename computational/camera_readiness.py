"""Read-only evidence replay and calibration coverage; never authorizes camera installation."""
import argparse
import json
from pathlib import Path
import session_evidence as s
import optical_validation as o


def replay_session(root, record, runner=None):
    fresh=s.session(root,[r['path'] for r in record['captures']],record['scene_attestation'],runner)
    if fresh!=record: raise ValueError('Capture session replay mismatch')
    return dict(exact=True,distinct_captures=len(fresh['captures']),backend_injected=fresh['backend_injected'],scene_verified=False)


def coverage(protocol_lens, exact_exif_lens, entries):
    """Entries are (patch paths, lens evidence); exact EXIF mapping is operator supplied."""
    if not isinstance(exact_exif_lens,str) or not exact_exif_lens.strip(): raise ValueError('Exact EXIF lens required')
    plan=o.protocol(protocol_lens)
    required={(r['focal_mm'],r['aperture'],region) for r in plan['series'] for region in plan['regions']}
    seen=set(); hashes=set()
    for paths,record in entries:
        ident=record['identity']; key=(ident['focal_mm'],ident['aperture'],ident['region'])
        if ident['lens']!=exact_exif_lens or key not in required or key in seen: raise ValueError('Unexpected or duplicate calibration cell')
        o.replay_lens(paths,record)
        h=set(record['patch_sha256'])
        if hashes & h: raise ValueError('Reused calibration patch bytes')
        hashes.update(h);seen.add(key)
    return dict(required=len(required),replayed=len(seen),missing=[list(k) for k in sorted(required-seen)],complete=len(seen)==len(required),optical_provenance_verified=False,automatic_correction=False)


def replay_hardware(root,record):
    fresh=s.evidence(root,record['entries'])
    if fresh!=record: raise ValueError('Hardware evidence replay mismatch')
    return dict(exact=True,missing=fresh['missing'],nonpassing=[r['stage'] for r in fresh['entries'] if r['outcome']!='pass'],hardware_validated=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['session','hardware']);p.add_argument('root');p.add_argument('record');a=p.parse_args()
    record=json.loads(Path(a.record).read_text())
    print(json.dumps((replay_session if a.kind=='session' else replay_hardware)(a.root,record),indent=2,allow_nan=False))
