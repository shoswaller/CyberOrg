"""Print a GPS sampling quality report for a CSV file."""

import argparse
import csv
import json

from .quality import summarize
from .reader import read_rows


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m gps_report", description=__doc__)
    parser.add_argument("path", help="Input CSV file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    try:
        report = summarize(read_rows(args.path))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))

    if args.format == "json":
        print(json.dumps(report))
    else:
        print("total={total} good={good} weak={weak} invalid={invalid} "
              "good_rate_pct={good_rate_pct:.2f}".format(**report))


if __name__ == "__main__":
    main()
