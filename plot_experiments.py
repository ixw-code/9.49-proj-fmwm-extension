"""Plot saved FWMM experiment outputs with a single command.

Examples:
    python plot_experiments.py --plot all --modes original dual
    python plot_experiments.py --plot capacity --modes original dual gating
    python plot_experiments.py --plot persistence --delays .3 .6 .9
    python plot_experiments.py --plot rates --rate-load 3

This script reads previously saved simulation results. It does not run the model.
"""
import argparse
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('--plot', choices=['all', 'capacity', 'persistence', 'rates'], default='all')
parser.add_argument('--modes', nargs='+', choices=['original', 'dual', 'gating'], default=['original', 'dual', 'gating'])
parser.add_argument('--loads', type=int, nargs='+', default=[1, 3, 5, 7])
parser.add_argument('--delays', type=float, nargs='+', default=[.3, .6, .9])
parser.add_argument('--rate-load', type=int, default=3, help='Memory load used for population-rate comparison')
parser.add_argument('--output-dir', type=Path, default=Path('.'))
args = parser.parse_args()
args.output_dir.mkdir(parents=True, exist_ok=True)


def mean_retention(path):
    if not path.exists():
        print(f'Skipping missing file: {path}')
        return None
    with np.load(path) as data:
        per_trial = np.asarray(data['Matrix_all_results'])[:, 0]
    if per_trial.size == 0 or not np.isfinite(per_trial).any():
        print(f'Skipping empty/invalid data: {path}')
        return None
    return float(np.nanmean(per_trial))


def save(fig, filename):
    path = args.output_dir / filename
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f'Saved: {path}')


def capacity():
    fig, (count_ax, fraction_ax) = plt.subplots(1, 2, figsize=(11, 4.2))
    found = False
    for mode in args.modes:
        points = []
        for load in args.loads:
            val = mean_retention(Path(f'{mode}_load_{load}') / 'simulation_results.npz')
            if val is not None:
                points.append((load, val))
        if points:
            found = True
            xs, ys = zip(*sorted(points))
            count_ax.plot(xs, np.array(xs) * np.array(ys), 'o-', label=mode)
            fraction_ax.plot(xs, ys, 'o-', label=mode)
    if found:
        count_ax.set(xlabel='Items presented (memory load)', ylabel='Mean items retained')
        fraction_ax.set(xlabel='Items presented (memory load)', ylabel='Fraction retained', ylim=(0, 1.05))
        for ax in (count_ax, fraction_ax):
            ax.grid(alpha=.2)
            ax.legend()
        save(fig, 'capacity_comparison.png')
    else:
        plt.close(fig)
        print('No capacity results found; skipping capacity plot.')


def persistence():
    fig, ax = plt.subplots(figsize=(8, 4.5))
    found = False
    for mode in args.modes:
        points = []
        for delay in args.delays:
            ms = round(delay * 1000)
            val = mean_retention(Path(f'persist_{mode}_delay_{ms}ms') / 'simulation_results.npz')
            if val is not None:
                points.append((delay, val))
        if points:
            found = True
            xs, ys = zip(*sorted(points))
            ax.plot(xs, ys, 'o-', label=mode)
    if found:
        ax.set(xlabel='Delay after stimulus offset (s)', ylabel='Single-item retention fraction', ylim=(0, 1.05))
        ax.grid(alpha=.2)
        ax.legend()
        save(fig, 'persistence_comparison.png')
    else:
        plt.close(fig)
        print('No persistence results found; skipping persistence plot.')


def rates():
    fig, ax = plt.subplots(figsize=(8, 4.5))
    found = False
    for mode in args.modes:
        path = Path(f'{mode}_load_{args.rate_load}') / 'population_rates.npz'
        if not path.exists():
            print(f'Skipping missing file: {path}')
            continue
        with np.load(path) as data:
            t = np.asarray(data['t'])
            rate = np.asarray(data['sensory_rate'])
        valid = np.isfinite(t) & np.isfinite(rate) & (t >= 0)
        if not np.any(valid):
            continue
        bin_index = np.floor(t[valid] / .010).astype(int)
        count = bin_index.max() + 1
        sums = np.bincount(bin_index, weights=rate[valid], minlength=count)
        totals = np.bincount(bin_index, minlength=count)
        averages = sums / np.maximum(totals, 1)
        ax.plot((np.arange(count) + .5) * .010, averages, label=mode)
        found = True
    if found:
        ax.axvspan(.1, .2, color='gray', alpha=.15, label='Stimulus')
        ax.set(xlabel='Simulation time (s)', ylabel='Mean sensory firing rate (Hz)')
        ax.grid(alpha=.2)
        ax.legend()
        save(fig, 'population_rate_comparison.png')
    else:
        plt.close(fig)
        print('No population-rate data found; skipping rate plot.')


if args.plot in ('all', 'capacity'):
    capacity()
if args.plot in ('all', 'persistence'):
    persistence()
if args.plot in ('all', 'rates'):
    rates()
