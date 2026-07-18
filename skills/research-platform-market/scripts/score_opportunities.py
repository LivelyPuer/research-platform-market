#!/usr/bin/env python3
"""Rank platform-market opportunities from a transparent 0-5 rubric."""

from __future__ import annotations

import argparse
import csv
import os
import sys
import tempfile
from pathlib import Path


FACTORS = (
    "demand",
    "growth",
    "monetization",
    "distribution_access",
    "gap",
    "execution_fit",
    "competition",
    "risk",
)

WEIGHTS = {
    "demand": 0.20,
    "growth": 0.10,
    "monetization": 0.15,
    "distribution_access": 0.10,
    "gap": 0.15,
    "execution_fit": 0.10,
    "competition": 0.10,
    "risk": 0.10,
}


def number(row: dict[str, str], key: str, low: float, high: float) -> float:
    try:
        value = float(row[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{key!r} must be a number") from exc
    if not low <= value <= high:
        raise ValueError(f"{key!r} must be between {low:g} and {high:g}")
    return value


def score(row: dict[str, str]) -> tuple[float, float, float]:
    values = {key: number(row, key, 0, 5) for key in FACTORS}
    confidence = number(row, "confidence", 0, 1)
    favorable = values | {
        "competition": 5 - values["competition"],
        "risk": 5 - values["risk"],
    }
    raw = sum(favorable[key] * WEIGHTS[key] for key in WEIGHTS) * 20
    adjusted = raw * (0.70 + 0.30 * confidence)
    return round(raw, 1), round(confidence, 2), round(adjusted, 1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rank platform opportunities using the research-platform-market rubric."
    )
    parser.add_argument("input", type=Path, help="Input CSV using the bundled template")
    parser.add_argument("--output", type=Path, help="Write ranked CSV; stdout if omitted")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing output file (default: refuse to overwrite)",
    )
    return parser.parse_args()


def spreadsheet_safe(row: dict[str, str]) -> dict[str, str]:
    """Prevent free-text cells from becoming formulas in spreadsheet software."""
    return {
        key: "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value
        for key, value in row.items()
    }


def main() -> int:
    args = parse_args()
    try:
        with args.input.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            required = {"segment", "confidence", *FACTORS}
            missing = required - set(reader.fieldnames or ())
            if missing:
                raise ValueError("missing columns: " + ", ".join(sorted(missing)))
            rows = []
            for line, row in enumerate(reader, start=2):
                try:
                    raw, confidence, adjusted = score(row)
                except ValueError as exc:
                    raise ValueError(f"line {line}: {exc}") from exc
                rows.append(
                    row
                    | {
                        "raw_score": f"{raw:.1f}",
                        "confidence_normalized": f"{confidence:.2f}",
                        "adjusted_score": f"{adjusted:.1f}",
                    }
                )
        rows.sort(key=lambda item: float(item["adjusted_score"]), reverse=True)
        fieldnames = list(reader.fieldnames or ()) + [
            "raw_score",
            "confidence_normalized",
            "adjusted_score",
        ]
        safe_rows = [spreadsheet_safe(row) for row in rows]
        if args.output is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(safe_rows)
        else:
            if args.output.exists() and not args.force:
                raise ValueError(f"output already exists: {args.output} (use --force to replace it)")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            temporary_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    newline="",
                    encoding="utf-8",
                    dir=args.output.parent,
                    prefix=f".{args.output.name}.",
                    suffix=".tmp",
                    delete=False,
                ) as output:
                    writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(safe_rows)
                    output.flush()
                    os.fsync(output.fileno())
                    temporary_path = Path(output.name)
                os.replace(temporary_path, args.output)
                temporary_path = None
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
