"""Plot simplified analytical synaptic kernels (no Brian2 required).

These curves validate the chosen timescales mathematically, NOT the full
Brian2 network. For network-level checking use plot_population_rates.py.
"""
import numpy as np
import matplotlib.pyplot as plt

T_REF, T_FAST, T_SLOW, P = .010, .002, .080, .5
ms = np.linspace(0, 250, 1000)
t = ms / 1000
original = np.exp(-t/T_REF)
fast = (1-P)*T_REF/T_FAST*np.exp(-t/T_FAST)
slow = P*T_REF/T_SLOW*np.exp(-t/T_SLOW)
plt.figure(figsize=(7, 4))
plt.plot(ms, original, label='Original: 10 ms')
plt.plot(ms, fast+slow, label='Dual: area-matched combined')
plt.plot(ms, fast, '--', label='Fast contribution: 2 ms')
plt.plot(ms, slow, '--', label='Slow contribution: 80 ms')
plt.xlabel('Time after one spike (ms)')
plt.ylabel('Relative synaptic activation (unit weight)')
plt.legend()
plt.tight_layout()
plt.savefig('synapse_validation.png', dpi=200)
print('Saved synapse_validation.png')
