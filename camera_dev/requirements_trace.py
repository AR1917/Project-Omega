#!/usr/bin/env python3
"""Build a complete, source-linked requirement ledger from MASTER_REQUIREMENTS.md."""
import csv
import re
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'MASTER_REQUIREMENTS.md'
OUTPUT = ROOT / 'REQUIREMENT_TRACEABILITY.csv'
SECTION = re.compile(r'^## (\d+)\. (.+)$')
SUBSECTION = re.compile(r'^### (.+)$')
ORDERED = re.compile(r'^\d+\. (.+)$')
SOURCE_LINK = re.compile(r'^https?://')
IMPLEMENTATION = {
    1: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java', 'tests/AlphaSprint22Test.java'),
    3: ('camera_dev/development.py', 'camera_dev/test_development.py'),
    4: ('camera_dev/benchmark_mean.py', 'camera_dev/test_benchmark_mean.py'),
    9: ('FEATURE_MATRIX.json', ''),
    10: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawFile.java', 'camera_dev/raw_check.py'),
    11: ('camera_dev/evidence/omega-decoder-parity.json', 'camera_dev/omega_fixture_analysis.py'),
    15: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawStackQuality.java', 'tests/AlphaAlignmentWindowTest.java'),
    16: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawStackQuality.java', 'tests/AlphaSprint16Test.java'),
    19: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaMergeReport.java', 'tests/AlphaSprint19Test.java'),
    22: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java', 'tests/AlphaSprint22Test.java'),
    26: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawDetail.java', 'tests/AlphaRawDetailTest.java'),
    33: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java', ''),
    35: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusAssist.java', 'tests/AlphaSprint12Test.java'),
    40: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AutoIso.java', ''),
    51: ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStagedExport.java', 'tests/AlphaSprint17Test.java'),
    52: ('camera_dev/benchmark_mean.py', 'camera_dev/test_benchmark_mean.py'),
    53: ('camera_dev/benchmark_mean.py', 'camera_dev/test_benchmark_mean.py'),
    54: ('camera_dev/benchmark_mean.py', 'camera_dev/test_benchmark_mean.py'),
    58: ('HARDWARE_VALIDATION.md', ''),
    61: ('ROADMAP.md', ''),
    67: ('PROJECT_STATE.json', ''),
    68: ('SPRINT23_CHECKPOINT.json', ''),
    69: ('NEXT_TASK.md', ''),
    70: ('camera_dev/development.py', 'camera_dev/test_development.py'),
    74: ('camera_dev/omega_usb_capture.py', 'camera_dev/test_omega_usb_capture.py'),
    75: ('camera_dev/omega_usb_capture.py', 'camera_dev/test_omega_usb_capture.py'),
}
POLICY = {1, 2, 3, 57, 58, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73}


def collect():
    section = None
    group = ''
    rows = []
    counts = {}
    lines = SOURCE.read_text().splitlines()
    for line_no, line in enumerate(lines, 1):
        title = SECTION.match(line)
        if title:
            section = int(title.group(1))
            group = ''
            continue
        if section is None or line.startswith('# PART') or line == '---':
            continue
        subtitle = SUBSECTION.match(line)
        if subtitle:
            group = subtitle.group(1)
            continue
        item = line[2:] if line.startswith('- ') else ORDERED.sub(r'\1', line) if ORDERED.match(line) else None
        if item is None and line.strip() and not line.startswith('#') and not SOURCE_LINK.match(line) and not line.startswith('    '):
            item = line.strip()
        if not item or item == 'END OF MASTER SPECIFICATION.':
            continue
        implementation, tests = IMPLEMENTATION.get(section, ('', ''))
        # Section evidence is relevant context, never proof of a specific feature.
        status = 'policy recorded' if section in POLICY else 'unassessed' if implementation else 'planned'
        if section in (74, 75):
            status = 'host_contract, physical_verified=false'
            if section == 75 and item.startswith('Reject stale simulated preview'):
                implementation, tests = ('camera_dev/omega_usb_offline.py',
                                         'camera_dev/test_omega_usb_offline.py')
        elif section == 11 and 'DSC00627.ARW' in item:
            status = 'blocked, fixture missing'
        elif section == 11 and 'DSC00628.ARW' in item:
            status = 'decoder parity verified, other checks open'
        elif section == 16 and item == 'Odd-pixel translation.':
            implementation, tests, status = ('OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawStackQuality.java', 'tests/AlphaOddShiftDiagnosisTest.java', 'open, safe fallback tested')
        elif section == 16 and item == 'Integer translation.':
            status = 'partial, even-pixel translation tested'
        elif section == 10 and item in ('Sony compressed ARW decoding.', 'Sony uncompressed ARW decoding.'):
            status = 'host verified, physical runtime pending'

        counts[section] = counts.get(section, 0) + 1
        rows.append(dict(id=f'OMEGA-{section:02d}-{counts[section]:03d}',
                         section=str(section), group=group, source_line=line_no, requirement=item,
                         implementation=implementation, tests=tests, status=status))
    return rows


def main():
    rows = collect()
    master_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with OUTPUT.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} trace entries across {len(set(r["section"] for r in rows))} sections, master SHA-256 {master_hash}')


if __name__ == '__main__':
    main()
