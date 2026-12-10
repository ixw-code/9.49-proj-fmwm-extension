"""Summarize existing FWMM saved results without rerunning simulations.

Usage:
    python analyze_calibration.py original_load_1 dual_f10_p010_load_1 dual_f8_p025_load_1

Outputs: calibration_summary.csv and a readable terminal summary.

Notes:
- Population-rate traces currently describe the last recorded trial, NOT all trials.
- Retention summaries use all trials stored in simulation_results.npz.
- Means and CV use post-stimulus data from >=0.2 s with 10-ms bins.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("folders", nargs="+", type=Path,
                    help="Experiment output directories, e.g. dual_f10_p010_load_1")
parser.add_argument("--output", default="calibration_summary.csv")
parser.add_argument("--after", type=float, default=0.2,
                    help="Analyze firing rates from this time onward (seconds)")
parser.add_argument("--bin-ms", type=float, default=10,
                    help="Population-rate averaging bin width in milliseconds")
parser.add_argument("--decimals", type=int, default=3,
                    help="Decimal places for reported statistics (default: 3)")
args = parser.parse_args()


def rate_stats(t, rate, start, bin_seconds):
    """Return mean Hz and temporal CV after binning a population rate trace."""
    t = np.asarray(t, dtype=float).ravel()
    rate = np.asarray(rate, dtype=float).ravel()
    valid = np.isfinite(t) & np.isfinite(rate) & (t >= start)
    if not np.any(valid):
        return np.nan, np.nan
    time_bins = np.floor((t[valid] - start) / bin_seconds).astype(int)
    sums = np.bincount(time_bins, weights=rate[valid])
    counts = np.bincount(time_bins)
    binned = sums[counts > 0] / counts[counts > 0]
    mean = float(binned.mean())
    cv = float(binned.std(ddof=1) / mean) if len(binned) > 1 and mean > 0 else np.nan
    return mean, cv


rows = []
for folder in args.folders:
    result_file = folder / "simulation_results.npz"
    rates_file = folder / "population_rates.npz"
    if not result_file.is_file():
        print(f"SKIP {folder}: missing {result_file}")
        continue

    with np.load(result_file, allow_pickle=False) as r:
        retention = np.asarray(r["Matrix_all_results"])[:, 0].astype(float)
        def param(name, fallback=""):
            if name not in r.files:
                return fallback
            value = np.asarray(r[name])
            return value.item() if value.ndim == 0 else str(value)
        row = {
            "condition": folder.name,
            "mode": str(param("synapse_mode")),
            "tau_fast_ms": float(param("tau_fast", np.nan))*1000,
            "tau_slow_ms": float(param("tau_slow", np.nan))*1000,
            "slow_fraction": param("slow_fraction"),
            "exc_gain": param("exc_gain"),
            "memory_load": param("memory_load"),
            "seed": param("seed"),
            "n_trials": len(retention),
            "retention_mean": float(np.nanmean(retention)) if np.isfinite(retention).any() else np.nan,
            "sensory_mean_hz": np.nan,
            "sensory_rate_cv": np.nan,
            "control_mean_hz": np.nan,
            "control_rate_cv": np.nan,
        }

    if rates_file.is_file():
        with np.load(rates_file, allow_pickle=False) as r:
            time = np.asarray(r["t"])
            for prefix, field in (("sensory", "sensory_rate"),
                                  ("control", "control_rate")):
                rate = np.asarray(r[field])
                if len(rate) == len(time):
                    mean, cv = rate_stats(time, rate, args.after, args.bin_ms / 1000)
                    row[f"{prefix}_mean_hz"] = mean
                    row[f"{prefix}_rate_cv"] = cv
    else:
        print(f"NOTE {folder}: no population_rates.npz")
    rows.append(row)

if not rows:
    raise SystemExit("No readable experiment directories found.")

if args.decimals < 0 or args.decimals > 10:
    parser.error("--decimals must be between 0 and 10")

# Format reported measurements, but preserve parameter precision and integer counts.
stat_fields = ("retention_mean", "sensory_mean_hz", "sensory_rate_cv",
               "control_mean_hz", "control_rate_cv")
def fmt_stat(value):
    return f"{value:.{args.decimals}f}" if np.isfinite(value) else ""

fields = list(rows[0])
with open(args.output, "w", newline="") as fh:
    writer = csv.DictWriter(fh, fieldnames=fields)
    writer.writeheader()
    writer.writerows([{**row, **{key: fmt_stat(row[key]) for key in stat_fields}}
                      for row in rows])

print("\nCondition                         Sensory Hz   Sensory CV   Control Hz   Control CV   Retention")
for row in rows:
    print(f"{row['condition'][:32]:32} "
          f"{fmt_stat(row['sensory_mean_hz']):>10} "
          f"{fmt_stat(row['sensory_rate_cv']):>12} "
          f"{fmt_stat(row['control_mean_hz']):>12} "
          f"{fmt_stat(row['control_rate_cv']):>12} "
          f"{fmt_stat(row['retention_mean']):>11}")
print(f"\nSaved: {args.output}")
print("Firing-rate numbers are from the last recorded trial only; "
      "retention is averaged over all trials.")
