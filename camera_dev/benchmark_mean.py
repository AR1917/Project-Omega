#!/usr/bin/env python3
"""Repeatable host RAW Mean comparison on derived bursts. No network access or camera writes."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile

import numpy as np
import rawpy
import tifffile

ROOT = Path(__file__).resolve().parents[1]
BASE = 'afb16d242638ecd6bf38989bb58be2961a009a1d'
JAVA = 'OM-Kamera-A7II/app/src/main/java'
SEED = 20261222
BLACK = 512
WHITE = 16383
SAMPLES = ('851.arw', '967.arw', '968.arw')
GATE_CASES = ('identity', 'drift', 'impulses', 'motion', 'noise', 'drift_noise', 'drift_motion')


def compile_replay(folder, baseline):
    src = ROOT / JAVA
    if baseline:
        src = folder / 'src'
        snapshot = subprocess.check_output(["git", "archive", BASE, JAVA], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(snapshot)) as archive:
            archive.extractall(src, filter="data")
        src = src / JAVA
    subprocess.run(['javac', '--release', '8', '-sourcepath', src, '-d', folder,
                    ROOT / 'test_support/Log.java', ROOT / 'camera_dev/MeanReplay.java'], check=True)


def write_fixture(name, frame):
    # Single uncompressed strip in a minimal test TIFF with CFA and sensor identity.
    h, w = frame.shape
    header = bytearray(256)
    struct.pack_into('<2sHI', header, 0, b'II', 42, 8)
    for start, entries in [
            (8, [(0x10f, 2, 5, 160), (0x110, 2, 9, 170), (0x14a, 4, 1, 64)]),
            (64, [(0x100, 4, 1, w), (0x101, 4, 1, h), (0x102, 3, 1, 16), (0x103, 3, 1, 1),
                  (0x111, 4, 1, 256), (0x117, 4, 1, 2*w*h), (0x828e, 1, 4, 0x02010100)])]:
        struct.pack_into('<H', header, start, len(entries))
        for i, entry in enumerate(entries):
            struct.pack_into('<HHII', header, start + 2 + i * 12, *entry)
    header[160:165] = b'SONY\0'
    header[170:179] = b'ILCE-7M2\0'
    with name.open('xb') as out:
        out.write(header)
        frame.astype('<u2').tofile(out)


def generate(folder, scene, case):
    rng = np.random.default_rng(SEED)
    h, w = scene.shape
    # Independent coordinates, away from the outer edge. No exclusions for texture or sampling tiles.
    count = max(16, h * w // 12000)
    y = rng.integers(4, h - 4, count)
    x = rng.integers(4, w - 4, count)
    affected = np.zeros_like(scene, dtype=bool)
    if case == 'impulses':
        affected[y, x] = True
    gains = [1, 1, 1, 1, 1]
    if case in ('drift', 'drift_noise', 'drift_motion'):
        gains = [1, 1, 1, 1.025, 1.04]
    inputs = []
    for i, gain in enumerate(gains):
        raw = (scene - BLACK) * gain + BLACK
        if case in ('noise', 'drift_noise'):
            # Added independent noise on top of a fixed real mosaic, in test-container DN.
            raw += rng.standard_normal(raw.shape, dtype=np.float32) * np.sqrt(36 + .35 * np.maximum(raw-BLACK, 0))
        if case == 'impulses' and i == 0:
            raw[y, x] += np.where(scene[y, x] > 8000, -6000, 6000)
        if case in ('motion', 'drift_motion') and i >= 3:
            raw[h//2-30:h//2+30, w//2-40:w//2+40] += 2200
        path = folder / f'{i}.arw'
        write_fixture(path, np.clip(np.rint(raw), 0, WHITE))
        inputs.append(path)
    return inputs, gains, affected


def measure(folder, classes, inputs, gains, scene, mask):
    output = folder / (classes.name + '.dng')
    subprocess.run(['java', '-Xmx24m', '-cp', classes, 'com.github.ronyx2.omkamera.MeanReplay',
                    output, *inputs], check=True)
    fields = {}
    for line in Path(str(output) + '.merge.tsv').read_text().splitlines():
        key, *values = line.split('\t')
        if len(values) == 1:
            fields[key] = values[0]
    ref = int(Path(fields['reference']).stem)
    expected = np.clip(np.rint((scene - BLACK) * gains[ref] + BLACK), 0, WHITE)
    if ref >= 3 and folder.name in ('motion', 'drift_motion'):
        h, w = scene.shape
        expected[h//2-30:h//2+30, w//2-40:w//2+40] += 2200
        np.minimum(expected, WHITE, out=expected)
    result = tifffile.imread(output)
    assert result.shape == expected.shape and result.dtype == np.uint16
    err = np.abs(result - expected)
    stats = dict(reference=ref, retained=int(fields['retained_frames']), merged=int(fields['merged_pixels']),
                 mean_abs_dn=float(err.mean(dtype=np.float64)),
                 rmse_dn=float(np.sqrt(np.mean(err**2, dtype=np.float64))), peak_dn=int(err.max()),
                 changed_pixels=int(np.count_nonzero(err)))
    # Common exposure scale, independent of which input each version selected.
    # Do not compare moving targets to an arbitrarily chosen time instant.
    if folder.name not in ('motion', 'drift_motion'):
        delta = (result.astype(np.float32) - BLACK) / gains[ref] - (scene - BLACK)
        stats['common_scale_rmse_dn'] = float(np.sqrt(np.mean(delta**2, dtype=np.float64)))
    if folder.name in ('motion', 'drift_motion'):
        h, w = scene.shape
        region = err[h//2-30:h//2+30, w//2-40:w//2+40]
        stats['motion_region_peak_dn'] = int(region.max())
        stats['motion_region_rmse_dn'] = float(np.sqrt(np.mean(region**2, dtype=np.float64)))
    if mask.any():
        stats.update(affected_pixels=int(mask.sum()), recovered_exactly=int(np.count_nonzero(err[mask] == 0)),
                     spillover_pixels=int(np.count_nonzero(err[~mask])))
    for key in ('repaired_reference_pixels', 'excluded_impulse_samples', 'exposure_matched_frames',
                'predicted_noise_rms_ratio'):
        if key in fields:
            stats[key] = float(fields[key])
    return stats


def check_regressions(report):
    rows = report['results']
    expected = {(source, case) for source in SAMPLES for case in GATE_CASES}
    actual = {(row['source'], row['case']) for row in rows}
    if len(rows) != len(expected) or actual != expected or any(row['shape'] != [4024, 6024] for row in rows):
        raise ValueError('Missing, duplicate, or non-full-resolution replay cases')
    for row in rows:
        case, candidate = row['case'], row['current']
        label = f"{row['source']} {case}"
        if candidate['retained'] != 5:
            raise ValueError(f'{label} discarded a frame from the controlled burst')
        if case in ('identity', 'drift', 'motion', 'drift_motion') and candidate['peak_dn'] > 1:
            raise ValueError(f'{label} changed the expected mosaic')
        if case == 'noise' and candidate['common_scale_rmse_dn'] > row['sprint21']['common_scale_rmse_dn'] + .1:
            raise ValueError(f'{label} increased the noise floor')
        if case == 'impulses' and candidate['spillover_pixels']:
            raise ValueError(f'{label} changed pixels outside the injected sites')
        if case == 'drift_noise' and row['source'] == '967.arw' and candidate['common_scale_rmse_dn'] > 7:
            raise ValueError(f'{label} exceeded the 7 DN common-scale RMS limit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw_directory', type=Path)
    parser.add_argument('--full', action='store_true', help='6024 x 4024 instead of center crops')
    parser.add_argument('--sample', choices=SAMPLES)
    parser.add_argument('--case', choices=GATE_CASES)
    parser.add_argument('--gate', action='store_true', help='enforce full-resolution replay limits')
    args = parser.parse_args()
    if args.gate and (not args.full or args.sample or args.case):
        parser.error('--gate requires the complete full-resolution replay')
    manifest = json.loads((ROOT / 'camera_dev/evidence/sprint9-public-samples.json').read_text())
    report = {'baseline': BASE, 'heap_limit': '24 MiB host Java', 'seed': SEED,
              'type': 'synthetic repeats of fixed public mosaics with controlled perturbations',
              'numpy': np.__version__, 'rawpy': rawpy.__version__, 'results': []}
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'sprint21'
        current = Path(tmp) / 'current'
        for directory in [base, current]:
            directory.mkdir()
            compile_replay(directory, directory == base)
        for sample in manifest['samples']:
            if args.sample and sample['path'] != args.sample:
                continue
            source = args.raw_directory / sample['path']
            if hashlib.sha256(source.read_bytes()).hexdigest() != sample['sha256']:
                raise ValueError('Unexpected source checksum for ' + source.name)
            with rawpy.imread(str(source)) as raw:
                scene = raw.raw_image[:4024, :6024].astype(np.float32).clip(0, WHITE)
            if not args.full:
                scene = scene[1500:2524, 2244:3780].copy()
            cases = [args.case] if args.case else GATE_CASES
            for case in cases:
                with tempfile.TemporaryDirectory(dir=tmp) as job:
                    folder = Path(job) / case
                    folder.mkdir()
                    inputs, gains, mask = generate(folder, scene, case)
                    record = dict(source=source.name, case=case, shape=list(scene.shape))
                    for classes in [base, current]:
                        record[classes.name] = measure(folder, classes, inputs, gains, scene, mask)
                    report['results'].append(record)
                    print(sample['path'], case, 'complete', file=sys.stderr, flush=True)
            if hashlib.sha256(source.read_bytes()).hexdigest() != sample['sha256']:
                raise AssertionError('Source changed')
    print(json.dumps(report, indent=2, allow_nan=False))
    if args.gate:
        check_regressions(report)


if __name__ == '__main__':
    main()
