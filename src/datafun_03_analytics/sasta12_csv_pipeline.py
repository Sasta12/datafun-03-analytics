"""sasta12_csv_pipeline.py - CSV ETVL pipeline for happiness data analysis.

ETVL:
  E = Extract (read)
  T = Transform (process)
  V = Verify (check)
  L = Load (write results to data/processed)

This module processes CSV data from the 2020 World Happiness Report
and calculates happiness metrics by region.

CUSTOM: We use keyword-only function arguments.
In our functions, you'll see a `*,`.
The asterisk can appear anywhere in the list of parameters.
EVERY argument AFTER the asterisk must be passed
using the named keyword argument (also called kwarg), rather than by position.

WHY: Requiring named arguments prevents argument-order mistakes.
It also makes our function calls self-documenting, which can be especially helpful in
data-processing pipelines.
"""

import csv
from pathlib import Path
import statistics
from typing import Any

# === DEFINE ETL STEP FUNCTIONS ===


def extract_csv_by_region(*, file_path: Path) -> dict[str, list[float]]:
    """E: Read CSV and extract scores grouped by region.

    Args:
        file_path: Path to input CSV file.

    Returns:
        Dictionary mapping region names to lists of scores.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Missing input file: {file_path}")

    regions: dict[str, list[float]] = {}
    with file_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames is None or "Regional indicator" not in reader.fieldnames:
            raise KeyError(
                f"CSV missing expected column 'Regional indicator'. Found: {reader.fieldnames}"
            )

        for row in reader:
            region = (row.get("Regional indicator") or "").strip()
            score_str = (row.get("Ladder score") or "").strip()

            if not region or not score_str:
                continue

            try:
                score = float(score_str)
                if region not in regions:
                    regions[region] = []
                regions[region].append(score)
            except ValueError:
                continue

    return regions


def transform_regional_stats(*, regions: dict[str, list[float]]) -> dict[str, dict[str, float]]:
    """T: Calculate statistics for each region.

    Args:
        regions: Dictionary mapping regions to score lists.

    Returns:
        Dictionary mapping regions to their statistics.
    """
    if not regions:
        raise ValueError("No regional data found for analysis.")

    regional_stats: dict[str, dict[str, float]] = {}

    for region, scores in regions.items():
        if scores:
            regional_stats[region] = {
                "count": float(len(scores)),
                "min": min(scores),
                "max": max(scores),
                "mean": statistics.mean(scores),
                "stdev": statistics.stdev(scores) if len(scores) > 1 else 0.0,
            }

    return regional_stats


def verify_regional_stats(*, regional_stats: dict[str, dict[str, float]]) -> None:
    """V: Sanity-check the regional statistics dictionary.

    Args:
        regional_stats: Dictionary with statistics to verify.

    Raises:
        KeyError: If expected keys are missing.
        ValueError: If any stats values are invalid.

    Returns:
        None
    """
    required_keys = {"count", "min", "max", "mean", "stdev"}

    for region, stats in regional_stats.items():
        missing = required_keys - set(stats.keys())
        if missing:
            raise KeyError(f"Region {region} missing stats keys: {sorted(missing)}")

        if stats["count"] <= 0:
            raise ValueError(f"Region {region} count must be positive.")

        if stats["min"] > stats["max"]:
            raise ValueError(f"Region {region} min cannot be greater than max.")


def load_regional_report(*, regional_stats: dict[str, dict[str, float]], out_path: Path) -> None:
    """L: Write regional statistics to a text file.

    Args:
        regional_stats: Dictionary with regional statistics.
        out_path: Path to output text file.

    Returns:
        None
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as f:
        f.write("World Happiness Report - Regional Statistics\n")
        f.write("=" * 50 + "\n\n")

        for region in sorted(regional_stats.keys()):
            stats = regional_stats[region]
            f.write(f"Region: {region}\n")
            f.write(f"  Count: {int(stats['count'])}\n")
            f.write(f"  Minimum: {stats['min']:.2f}\n")
            f.write(f"  Maximum: {stats['max']:.2f}\n")
            f.write(f"  Mean: {stats['mean']:.2f}\n")
            f.write(f"  Std Dev: {stats['stdev']:.2f}\n")
            f.write("\n")


# === DEFINE THE FULL PIPELINE FUNCTION ===


def run_csv_pipeline(*, raw_dir: Path, processed_dir: Path, logger: Any) -> None:
    """Run the full ETVL pipeline for regional happiness analysis.

    Args:
        raw_dir: Path to data/raw directory.
        processed_dir: Path to data/processed directory.
        logger: Logger for logging messages.

    Returns:
        None
    """
    logger.info("Sasta12 CSV: START")

    input_file = raw_dir / "2020_happiness.csv"
    output_file = processed_dir / "sasta12_regional_happiness_stats.txt"

    # E
    regions = extract_csv_by_region(file_path=input_file)

    # T
    regional_stats = transform_regional_stats(regions=regions)

    # V
    verify_regional_stats(regional_stats=regional_stats)

    # L
    load_regional_report(regional_stats=regional_stats, out_path=output_file)

    logger.info("Sasta12 CSV: wrote %s", output_file)
    logger.info("Sasta12 CSV: END")
