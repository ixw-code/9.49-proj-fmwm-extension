# A Flexible Model of Working Memory -- Synaptic Dynamics Extension

Extension of Bouchacourt & Buschman (2019), *A Flexible Model of Working Memory*, for testing how excitatory synaptic timescales and Wang-inspired gating affect working-memory activity.

## Setup

Use a Python environment with **Brian2, brian2tools, NumPy, SciPy, Matplotlib, and Cython** installed. Run commands from the repository root.

```bash
python validate_synapses.py  # Plot the isolated original/dual synaptic responses
python run_a_trial.py         # Run a single example (edit its settings in the file)
```

## Models

Set `--mode` in `run_experiments.py`:

- `original`: Original FWMM with a single 10 ms synaptic decay.
- `dual`: Area-normalized fast and slow *excitatory* exponential decays; negative-weight dynamics remain at 10 ms.
- `gating`: Fast/slow excitation with rise variables and saturating gating, inspired by Wang (1999). This is **not** a conductance-based NMDA model.

For `dual` and `gating`, `--tau-fast` and `--tau-slow` are in **seconds**; `--slow-fraction` (`p`, from 0 to 1) allocates the integrated *linear* excitatory response between fast and slow components. `--exc-gain` scales excitatory drive. In gating mode, nonlinear saturation means the integrated response is not generally preserved.

## Run experiments

**Capacity:** vary item load at a fixed delay. `--raster` saves a raster PNG for each trial.

```bash
python run_experiments.py --experiment capacity --mode original --loads 1 3 5 7 --trials 3 --seed 42 --raster
python run_experiments.py --experiment capacity --mode dual --loads 1 3 5 7 --trials 3 --seed 42 --tau-fast 0.010 --tau-slow 0.080 --slow-fraction 0.10 --name-prefix dual_f10_p010 --raster
python run_experiments.py --experiment capacity --mode gating --loads 1 --trials 3 --seed 42 --tau-fast 0.010 --tau-slow 0.080 --slow-fraction 0.10 --name-prefix gate_f10_p010 --raster
```

**Persistence:** vary the delay after stimulus offset (0.2 s), with one memory item.

```bash
python run_experiments.py --experiment persistence --mode original --delays 0.3 0.6 0.9 --trials 5 --seed 42 --raster
python run_experiments.py --experiment persistence --mode dual --delays 0.3 0.6 0.9 --trials 5 --seed 42 --tau-fast 0.010 --tau-slow 0.080 --slow-fraction 0.10 --raster
```

Use `--experiment all` to run both experiments, or `python run_experiments.py --help` for the full CLI. Custom `--name-prefix` applies **only to capacity output folders**.

## Analyze calibration

`analyze_calibration.py` summarizes saved **single-load capacity** runs without rerunning them:

```bash
python analyze_calibration.py \
  original_load_1 \
  dual_f10_p010_load_1 \
  dual_f8_p010_load_1 \
  dual_f10_p025_load_1 \
  --decimals 2
```

It prints a table and writes `calibration_summary.csv` with mean sensory/control firing rate (Hz), temporal rate coefficient of variation (CV), and activity-threshold retention. Use `--output <filename>` to change the CSV path.

**Important:** Firing-rate statistics are calculated from the **last recorded trial only**; retention averages across all saved trials. CV measures temporal fluctuations, not synchronization directly. Treat three-trial runs as exploratory.

## Plot results

```bash
python plot_experiments.py --plot all --modes original dual gating
```

Select `--plot capacity`, `persistence`, or `rates` for individual figures. This script expects **default** folders such as `original_load_1` and `dual_load_1`; custom `--name-prefix` calibration folders are **not** automatically discovered. Inspect their individual `rasterplot_trial*.png` files or use `analyze_calibration.py` instead.

## Output files

Each simulation writes a condition-specific folder, for example `dual_f10_p010_load_1/`, containing:

- `simulation_results.npz`: trial outcomes and metadata.
- `population_rates.npz`: saved population-rate traces for capacity experiments.
- `Matrix_tuning.npz`: tuning information.
- `rasterplot_trial*.png`: spike rasters when `--raster` is specified.

Persistence folders use the pattern `persist_<mode>_delay_<milliseconds>ms/`.

## Interpretation notes

- The decoder uses an activity threshold; retention does **not** by itself prove correct feature recall.
- Matching an isolated spike's integrated response does **not** guarantee identical recurrent-network dynamics.
- `gating` pools positive inputs into postsynaptic gating states and omits voltage-dependent NMDA currents. Its saturation and effective gain require separate validation/calibration.
- Compare conditions with matched seed settings, then repeat using additional seeds; matched integer seeds do not guarantee identical realized spike trains.

See `FlexibleWM.py` for the model equations and `run_experiments.py` for the experiment configuration.
