"""Plot FWMM capacity, persistence, precision, and population activity from saved runs.

Example:
  python plot_experiments.py --plot all --series Original=original Dual=dual_f10_p010

The original FWMM maintenance metric is kept intact. Feature-correct retention
and angular error are additional readouts, not replacements for maintenance.
"""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot', choices=['all', 'capacity', 'persistence', 'rates'], default='all')
    parser.add_argument('--series', nargs='+', default=['Original=original', 'Dual=dual'],
                        help='One or more LABEL=FOLDER_PREFIX values')
    parser.add_argument('--loads', nargs='+', type=int, default=[1, 3, 5, 7])
    parser.add_argument('--delays', nargs='+', type=float, default=[0.3, 0.6, 0.9])
    parser.add_argument('--rate-load', type=int, default=1)
    parser.add_argument('--tolerance-deg', type=float, default=30.0)
    parser.add_argument('--data-dir', type=Path, default=Path('.'))
    parser.add_argument('--output-dir', type=Path, default=Path('figures'))
    args = parser.parse_args()
    if not 0 < args.tolerance_deg <= 180:
        parser.error('--tolerance-deg must be between 0 and 180')
    series = []
    for value in args.series:
        if '=' not in value:
            parser.error('--series entries must have the form LABEL=PREFIX')
        label, prefix = value.split('=', 1)
        if not label or not prefix:
            parser.error('Both the series label and prefix are required')
        series.append((label, prefix))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    return args, series


def load_memory(path, tolerance):
    """Read per-trial FWMM maintenance and stimulated-item ML decoding."""
    with np.load(path) as d:
        maintenance = np.asarray(d['Matrix_all_results'], dtype=float)[:, 0]
        targets = np.asarray(d['Matrix_initial_input'], dtype=float)
        estimates = np.asarray(d['Results_ml_spikes'], dtype=float)
        strengths = np.asarray(d['Matrix_abs_all'], dtype=float)

    if targets.shape != estimates.shape or targets.shape != strengths.shape:
        raise ValueError(f'Incompatible decoder array shapes in {path}')
    n_trials = len(maintenance)
    if n_trials == 0 or targets.shape[0] != n_trials:
        raise ValueError(f'No valid trials in {path}')
    presented = np.isfinite(targets)
    n_items = int(presented.sum())
    if not n_items:
        raise ValueError(f'No presented items in {path}')

    # 512 possible stimulus angles around the ring. Distance wraps at 0/512.
    error_index = (estimates - targets + 256) % 512 - 256
    error_deg = np.abs(error_index) * 360 / 512
    active = presented & (strengths > 3) & np.isfinite(strengths)
    correct = active & np.isfinite(error_deg) & (error_deg <= tolerance)
    active_errors = error_deg[active & np.isfinite(error_deg)]

    return {
        'n_trials': n_trials,
        'n_items': n_items,
        'maintenance_fraction': float(np.nanmean(maintenance)),
        'maintained_items': float(np.nanmean(maintenance * presented.sum(axis=1))),
        'correct_fraction': float(correct.sum() / n_items),
        'correct_items': float(correct.sum() / n_trials),
        'active_ml_error_deg': float(active_errors.mean()) if len(active_errors) else np.nan,
    }


def save_figure(fig, out_dir, name):
    fig.tight_layout()
    for suffix in ('.pdf', '.png'):
        target = out_dir / (name + suffix)
        fig.savefig(target, dpi=300, bbox_inches='tight')
        print(f'Saved {target}')
    plt.close(fig)


def save_csv(rows, out_dir, name):
    if not rows:
        return
    target = out_dir / (name + '.csv')
    with target.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'Saved {target}')


def plot_memory(args, series, kind):
    xs = args.loads if kind == 'capacity' else args.delays
    rows = []
    for label, prefix in series:
        for x in xs:
            folder = (f'{prefix}_load_{x}' if kind == 'capacity'
                      else f'persist_{prefix}_delay_{round(x * 1000)}ms')
            path = args.data_dir / folder / 'simulation_results.npz'
            if not path.exists():
                print(f'Skipping missing: {path}')
                continue
            values = load_memory(path, args.tolerance_deg)
            rows.append({'model': label, 'prefix': prefix, 'condition': x, **values})
    if not rows:
        print(f'No {kind} data found.')
        return

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
    xlabel = 'Memory load (items)' if kind == 'capacity' else 'Delay after stimulus offset (s)'
    for label, _ in series:
        points = sorted((r for r in rows if r['model'] == label), key=lambda r: r['condition'])
        if not points:
            continue
        x = [r['condition'] for r in points]
        first = 'maintained_items' if kind == 'capacity' else 'maintenance_fraction'
        second = 'correct_items' if kind == 'capacity' else 'correct_fraction'
        for ax, field in zip(axes, (first, second, 'active_ml_error_deg')):
            ax.plot(x, [r[field] for r in points], 'o-', label=label)
        for ax, label in zip(axes, ("A", "B", "C")):
            ax.text(
                -0.10, 1.08, label,
                transform=ax.transAxes,
                fontsize=12,
                fontweight="bold",
                va="top",
            )

    axes[0].set_title('FWMM maintenance')
    axes[1].set_title(f'Correct feature (±{args.tolerance_deg:g}°)')
    axes[2].set_title('Precision of active memories')
    axes[0].set_ylabel('Mean items maintained' if kind == 'capacity' else 'Retention fraction')
    axes[1].set_ylabel('Mean correct items' if kind == 'capacity' else 'Correct retention fraction')
    axes[2].set_ylabel('Mean absolute ML error (degrees)')
    if kind == 'persistence':
        for ax in axes[:2]:
            ax.set_ylim(-0.05, 1.05)
    for ax in axes:
        ax.set_xlabel(xlabel)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=8)
        if kind == 'capacity':
            ax.set_xticks(xs)
    save_figure(fig, args.output_dir, kind + '_comparison')
    save_csv(rows, args.output_dir, kind + '_summary')


def plot_rates(args, series):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    found = False
    for label, prefix in series:
        path = args.data_dir / f'{prefix}_load_{args.rate_load}' / 'population_rates.npz'
        if not path.exists():
            print(f'Skipping missing: {path}')
            continue
        with np.load(path) as data:
            time = np.asarray(data['t'], dtype=float).ravel()
            rates = [np.asarray(data[key], dtype=float).ravel()
                     for key in ('sensory_rate', 'control_rate')]
        for ax, rate in zip(axes, rates):
            valid = np.isfinite(time) & np.isfinite(rate) & (time >= 0)
            if not np.any(valid):
                continue
            # Fixed 10 ms averaging; not a smoothing filter across adjacent bins.
            bins = np.floor(time[valid] / .01).astype(int)
            sums = np.bincount(bins, weights=rate[valid])
            counts = np.bincount(bins)
            occupied = counts > 0
            ax.plot((np.arange(len(counts))[occupied] + .5) * .01,
                    sums[occupied] / counts[occupied], label=label, linewidth=1.1)
            found = True
    if not found:
        plt.close(fig)
        print('No population-rate data found.')
        return
    for ax, title in zip(axes, ('Sensory neurons', 'Random/control neurons')):
        ax.axvspan(.1, .2, color='gray', alpha=.15)
        ax.set(title=title, xlabel='Time (s)', ylabel='Population rate (Hz)')
        ax.grid(alpha=.2)
        ax.legend(fontsize=8)
    save_figure(fig, args.output_dir, 'population_rates_comparison')
    print('Note: rate traces represent the LAST saved trial, not the mean over trials.')


def main():
    args, series = arguments()
    if args.plot in ('all', 'capacity'):
        plot_memory(args, series, 'capacity')
    if args.plot in ('all', 'persistence'):
        plot_memory(args, series, 'persistence')
    if args.plot in ('all', 'rates'):
        plot_rates(args, series)


if __name__ == '__main__':
    main()
