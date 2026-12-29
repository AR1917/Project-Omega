"""Side-by-side comparison CLI for provenance.json or report.json runs (#72)."""
import argparse
import json
from pathlib import Path


def compare_json_dicts(before, after, *, keys=None):
    """Compare numeric top-level metrics between two report dictionaries."""
    deltas = {}
    all_keys = keys or sorted(set(before.keys()) & set(after.keys()))
    for key in all_keys:
        a, b = before.get(key), after.get(key)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
            deltas[key] = {
                "before": a,
                "after": b,
                "delta": b - a,
            }
    return deltas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    b = json.loads(args.before.read_text())
    a = json.loads(args.after.read_text())
    print(json.dumps(compare_json_dicts(b, a), indent=2))


if __name__ == "__main__":
    main()
