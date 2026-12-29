"""Validate REQUIREMENT_TRACEABILITY.csv structure and unique IDs (#49)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACE_PATH = ROOT / "REQUIREMENT_TRACEABILITY.csv"


def validate(path=TRACE_PATH):
    if not path.exists():
        return [f"Missing {path.name}"]
    errors = []
    seen_ids = set()
    rows = 0
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            return ["Empty CSV header"]
        id_col = reader.fieldnames[0]
        for idx, row in enumerate(reader, start=2):
            rows += 1
            rid = (row.get(id_col) or "").strip()
            if not rid:
                errors.append(f"Row {idx}: empty ID in column {id_col}")
            elif rid in seen_ids:
                errors.append(f"Row {idx}: duplicate ID {rid}")
            seen_ids.add(rid)
    if rows == 0:
        errors.append("No data rows found")
    return errors


def main():
    errors = validate()
    if errors:
        print("REQUIREMENTS TRACE CHECK FAILED:", file=sys.stderr)
        for err in errors[:20]:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("REQUIREMENTS TRACE CHECK PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
