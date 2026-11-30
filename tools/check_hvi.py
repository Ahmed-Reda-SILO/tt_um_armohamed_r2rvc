#!/usr/bin/env python3
"""Fail when the final GDS violates the foundry's 0.84 um HVI width rule."""
import argparse
import hashlib
import json
from pathlib import Path

import klayout.db as kdb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--allow-errors", action="store_true",
                        help="Record a failing baseline without returning failure.")
    args = parser.parse_args()
    layout = kdb.Layout()
    layout.read(str(args.gds))
    top = layout.top_cell()
    if top is None:
        raise SystemExit("Expected exactly one top cell")
    hvi = kdb.Region(top.begin_shapes_rec(layout.layer(75, 20))).merged()
    threshold = round(0.84 / layout.dbu)
    errors = hvi.width_check(threshold)
    result = {
        "gds": str(args.gds),
        "sha256": hashlib.sha256(args.gds.read_bytes()).hexdigest(),
        "top_cell": top.name,
        "klayout_version": kdb.__version__,
        "layer": [75, 20],
        "minimum_width_um": 0.84,
        "error_count": errors.count(),
        "error_boxes_um": [str(pair.bbox().to_dtype(layout.dbu))
                           for pair in errors.each()],
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if errors.count() and not args.allow_errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
