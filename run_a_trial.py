# Bouchacourt and Buschman 2019
# A Flexible Model of Working Memory

from FlexibleWM import *

settings = {
    'name_simu': 'gating_load_3',
    'synapse_mode': 'gating',        # 'original', 'dual', or 'gating'
    'slow_fraction': 0.5,            # fraction of *excitatory* synaptic response that is slow
    'tau_fast': 0.002,               # seconds; AMPA-like
    'tau_slow': 0.080,               # seconds; NMDA-like
    'tau_rise_fast': 0.0005,         # seconds; numerical approximation to fast rise
    'tau_rise_slow': 0.002,          # seconds
    'gating_max': 25.0,             # adjustable saturation ceiling (effective activation units)
    'specific_load': True,
    'value_of_specific_load': 3,
    'Number_of_trials': 1,
    'seed': 42,
    'plot_raster': True,
    'record_population_rates': True,
}
# Add here any parameter you want to change from default. Defaults values are at the beginning of FlexibleWM.py
MyModel = FlexibleWM(settings)
MyModel.run_a_trial() 
gcPython.collect() 


# if you want to create a specific network first, you can call MyModel.initialize_weights() with a dictionnary including 'create_a_specific_network':True ; then calling MyModel.run_a_trial() using a dictionnary including 'same_network_to_use':True 

