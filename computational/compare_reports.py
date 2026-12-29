"""Side-by-side comparison CLI for provenance.json or report.json runs (#72)."""
import argparse
import json
import math
from pathlib import Path


def compare_json_dicts(before, after, *, keys=None):
    """Compare numeric top-level metrics between two report dictionaries."""
    deltas = {}
    all_keys = keys or sorted(set(before.keys()) & set(after.keys()))
    for key in all_keys:
        a, b = before.get(key), after.get(key)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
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
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--higher-is-better", action="append", default=[])
    parser.add_argument("--lower-is-better", action="append", default=[])
    args = parser.parse_args()
    b = json.loads(args.before.read_text())
    a = json.loads(args.after.read_text())
    comparisons = compare_json_dicts(b, a)
    print(json.dumps(comparisons, indent=2))
    if args.strict:
        higher = set(args.higher_is_better)
        lower = set(args.lower_is_better)
        unknown = set(comparisons)-higher-lower
        for key in unknown:
            if key.lower().startswith(("mtf", "snr", "psnr", "ssim", "coverage")):
                higher.add(key)
            elif key.lower().startswith(("rms", "rmse", "mae", "false_chroma", "runtime", "peak_rss", "clipping")):
                lower.add(key)
        if (higher & lower or not comparisons or (higher | lower) != set(comparisons)):
            parser.error("Specify the direction of every metric using --higher-is-better or --lower-is-better")
        if any(not math.isfinite(row["delta"]) or
               (row["delta"] < -1e-9 if key in higher else row["delta"] > 1e-9)
               for key, row in comparisons.items()):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
