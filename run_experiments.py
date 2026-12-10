"""Run FWMM capacity and/or persistence experiments with selectable synaptic modes.

Examples:
    python run_experiments.py --experiment capacity --mode original --loads 1 3 5 7 --trials 3
    python run_experiments.py --experiment persistence --mode dual --delays .3 .6 .9 --trials 5
    python run_experiments.py --experiment all --mode gating --trials 3

Capacity: vary memory load at fixed total simulation time (`--simtime`).
Persistence: vary delay after stimulus offset (0.2 s); memory load is 1.

Saved folders match the naming convention expected by plot_experiments.py:
    PREFIX_load_N/
    persist_PREFIX_delay_NNNms/

The same seed is used across modes for a given run. This doesn't guarantee
identical spike draws after dynamics diverge.
"""

import argparse



def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return number


def nonnegative_float(value):
    number = float(value)
    if number < 0:
        raise argparse.ArgumentTypeError('must be nonnegative')
    return number


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--experiment', choices=['capacity', 'persistence', 'all'],
                        default='capacity', help='Which experiment to run (default: capacity)')
    parser.add_argument('--mode', choices=['original', 'dual', 'gating'], required=True)
    parser.add_argument('--loads', type=positive_int, nargs='+', default=[1, 3, 5, 7],
                        help='Memory loads for the capacity experiment')
    parser.add_argument('--delays', type=nonnegative_float, nargs='+', default=[.3, .6, .9],
                        help='Seconds after stimulus offset for persistence')
    parser.add_argument('--trials', type=positive_int, default=3)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--slow-fraction', type=float, default=0.5)
    parser.add_argument('--tau-fast', type=float, default=0.002, help='Fast decay in seconds')
    parser.add_argument('--tau-slow', type=float, default=0.080, help='Slow decay in seconds')
    parser.add_argument('--exc-gain', type=float, default=1.0, help='Scale positive synaptic drive')
    parser.add_argument('--tau-rise-fast', type=float, default=0.0005, help='Gating fast rise time in seconds')
    parser.add_argument('--tau-rise-slow', type=float, default=0.002, help='Gating slow rise time in seconds')
    parser.add_argument('--gating-alpha', type=float, default=1000.0, help='Gating opening rate in inverse seconds')
    parser.add_argument('--gating-max', type=float, default=25.0, help='Gating output scale')
    parser.add_argument('--simtime', type=float, default=1.1,
                        help='Total simulation time in seconds for capacity')
    parser.add_argument('--raster', action='store_true', help='Save spike raster plots')
    parser.add_argument('--name-prefix', default=None,
                        help='Folder prefix for both experiments; default is MODE.')
    args = parser.parse_args()

    if any(x <= 0 for x in (args.exc_gain, args.tau_fast, args.tau_slow, args.tau_rise_fast, args.tau_rise_slow, args.gating_alpha, args.gating_max)):
        parser.error('--exc-gain, --tau-fast and --tau-slow must be positive')
    if not 0 <= args.slow_fraction <= 1:
        parser.error('--slow-fraction must be between 0 and 1')
    if any(load > 8 for load in args.loads):
        parser.error('Baseline FWMM has 8 sensory rings; --loads values must be <= 8')
    if args.simtime <= 0.2:
        parser.error('--simtime must exceed stimulus offset (0.2 seconds)')

    from FlexibleWM import FlexibleWM

    common = {
        'synapse_mode': args.mode,
        'slow_fraction': args.slow_fraction,
        'tau_fast': args.tau_fast,
        'tau_slow': args.tau_slow,
        'exc_gain': args.exc_gain,
        'tau_rise_fast': args.tau_rise_fast,
        'tau_rise_slow': args.tau_rise_slow,
        'gating_alpha': args.gating_alpha,
        'gating_max': args.gating_max,
        'Number_of_trials': args.trials,
        'seed': args.seed,
        'plot_raster': args.raster,
        'specific_load': True,
    }

    if args.experiment in ('capacity', 'all'):
        for load in args.loads:
            name = f'{args.name_prefix or args.mode}_load_{load}'
            print(f'\n=== CAPACITY: {name} ({args.trials} trials) ===', flush=True)
            FlexibleWM({
                **common,
                'name_simu': name,
                'value_of_specific_load': load,
                'simtime': args.simtime,
                'record_population_rates': True,
            }).run_a_trial()

    if args.experiment in ('persistence', 'all'):
        for delay in args.delays:
            # Round to milliseconds to match plot_experiments.py naming.
            delay_ms = round(delay * 1000)
            name = f'persist_{args.name_prefix or args.mode}_delay_{delay_ms}ms'
            print(f'\n=== PERSISTENCE: {name} ({args.trials} trials) ===', flush=True)
            FlexibleWM({
                **common,
                'name_simu': name,
                'value_of_specific_load': 1,
                'simtime': 0.2 + delay,
                'record_population_rates': False,
            }).run_a_trial()


if __name__ == '__main__':
    main()
