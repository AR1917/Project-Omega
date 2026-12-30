"""Review local same-color sampling from measured shifts and Bayer support."""
import argparse
import json
from pathlib import Path

if __package__:
    from .omega_sampling import analyze_cfa_sampling
else:
    from omega_sampling import analyze_cfa_sampling


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations",type=Path,help="JSON with shifts_yx and weights[tiles][frames][4]")
    parser.add_argument("--max-condition",type=float,default=10.)
    args = parser.parse_args()
    inputs = json.loads(args.observations.read_text())
    print(json.dumps(analyze_cfa_sampling(inputs["shifts_yx"], inputs["weights"],
                                          max_condition=args.max_condition), indent=2,
                     allow_nan=False))


if __name__ == "__main__":
    main()
