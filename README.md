# A Flexible Model of Working Memory -- Synaptic Dynamics Extension

Modified code for Bouchacourt & Buschman (2019), *A Flexible Model of Working Memory*, to investigate how excitatory synaptic timescales and Wang-inspired gating affect working-memory persistence and capacity.

The model uses the Brian2 spiking network simulator.

See `FlexibleWM.py` for the synaptic equations and `run_experiments.py` for the experiment configuration.

## Setup

Install **Brian2, brian2tools, NumPy, SciPy, Matplotlib, and Cython**. Run commands from the repository root.

```bash
python run_a_trial.py         # Run a single simulation
```

In `run_a_trial.py`, edit the parameter dictionary to change the simulation settings. Default parameters are defined at the beginning of `FlexibleWM.py`.

## Models

Three synaptic modes are available:

- `original`: Original FWMM with a single 10 ms synaptic decay.
- `dual`: Fast and slow excitatory exponential decays, normalized to preserve the integrated response to an isolated spike.
- `gating`: Fast and slow excitatory responses with nonlinear activation and saturation, inspired by Wang (1999).

The `dual` and `gating` modes preserve the original 10 ms decay for inhibitory (negative-weight) inputs.

Configure the models using:

- `--tau-fast`, `--tau-slow`: Fast and slow decay constants in seconds.
- `--slow-fraction`: Fraction of the integrated linear excitatory response assigned to the slow component (0–1).
- `--exc-gain`: Multiplier applied to positive recurrent excitation (default 1.0).

The gating model is a simplified approximation, not a full conductance-based NMDA model.

## Run experiments

Use `run_experiments.py` to run multiple trials and save their results. Use `--mode original`, `dual`, or `gating` to select the synaptic model.

### Capacity

Vary the number of items presented while keeping the delay fixed.

```bash
python run_experiments.py --experiment capacity --mode original --loads 1 3 5 7 --trials 10 --seed 42 --raster

python run_experiments.py --experiment capacity --mode dual --loads 1 3 5 7 --trials 10 --seed 42 --tau-fast 0.010 --tau-slow 0.080 --slow-fraction 0.10 --name-prefix dual_f10_p010 --raster
```

### Persistence

Vary the delay after stimulus offset (0.2 s), using one memory item.

```bash
python run_experiments.py --experiment persistence --mode original --delays 0.3 0.6 0.9 --trials 10 --seed 42 --raster

python run_experiments.py --experiment persistence --mode dual --delays 0.3 0.6 0.9 --trials 10 --seed 42 --tau-fast 0.010 --tau-slow 0.080 --slow-fraction 0.10 --name-prefix dual_f10_p010 --raster
```

Use `--experiment all` to run both, `--raster` to save spike rasters, and `--name-prefix` to distinguish parameter configurations in either experiment. See `python run_experiments.py --help` for all options.

### Output files

Each condition creates a separate folder:

- Capacity: `<prefix>_load_<N>/`
- Persistence: `persist_<prefix>_delay_<N>ms/`

The folders contain:

- `simulation_results.npz`: Trial results, retention, and decoded features.
- `Matrix_tuning.npz`: Sensory neuron tuning curves.
- `population_rates.npz`: Population firing-rate traces (capacity experiments).
- `rasterplot_trial*.png`: Spike rasters when `--raster` is enabled.

## Calibration measurements

Use `analyze_calibration.py` to compare population firing rates, temporal variability (CV), and activity-based retention across **single-load capacity runs**.

```bash
python analyze_calibration.py \
  original_load_1 \
  dual_f10_p010_load_1 \
  dual_f8_p010_load_1 \
  --decimals 2
```

Results are printed and saved to `calibration_summary.csv`.

Population-rate statistics use the last saved trial; retention uses all trials. These measurements help identify operating regimes comparable to the original FWMM before evaluating memory performance.

## Plot results

Use `plot_experiments.py` to compare saved simulation results without rerunning the network.

```bash
python plot_experiments.py --plot all \
  --series Original=original Dual=dual_f10_p010 \
  --output-dir figures
```

The script generates:

- `capacity_comparison`: Maintained items, correctly decoded items, and angular error versus load.
- `persistence_comparison`: Maintenance fraction, correct retention, and angular error versus delay.
- `population_rates_comparison`: Sensory and random-network firing rates over time.

Figures are saved as **PDF and 300-dpi PNG**. Capacity and persistence also produce CSV summaries.

Use `--plot capacity`, `persistence`, or `rates` to generate individual figures. Use `--series Label=prefix` to compare different configurations.

We use the original FWMM's **activity-based maintenance** as the primary measure of memory persistence and capacity. We provide additional measures of memory precision via **feature-correct retention** (default tolerance 30°) and **angular error**.
