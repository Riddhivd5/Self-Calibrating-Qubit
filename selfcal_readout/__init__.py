"""
selfcal_readout -- drift-capable IQ readout generator for superconducting qubits (Self-Calibrating Qubit Readout, QuaNaD Lab,
PES University).

    from selfcal_readout import IQDriftGenerator, DriftParams          # base model v1.5, profiles generic / q0 / q1 / q2
    gen = IQDriftGenerator(DriftParams(drift_profile="q1", rng_seed=0))
    iq, states = gen.generate_shots(n_shots=1000, t_hours=24.0)         # complex IQ points and the prepared states

    from selfcal_readout import make_generator                         # profiles refit on 149 IBM ibm_fez snapshots, with events
    from selfcal_readout import make_controlled                        # a step or ramp of known size, for controlled experiments

Modules: generator (base model), events (rare drift events), refit (fitted profiles), controlled (imposed shifts).
Validation against Lienhard et al. (2022) and the IBM snapshots: notebooks/validate_generator.ipynb.
The repository root keeps iq_generator.py, iq_generator_events.py, iq_generator_refit.py and iq_generator_controlled.py as thin
aliases of these modules, so existing scripts run unchanged.
"""
from .generator import DRIFT_PROFILES, RAW_IQ_SCALE, DriftParams, IQDriftGenerator
from .events import IQDriftGeneratorEvents
from .refit import PARAMS_PATH, make_generator, register_profiles
from .controlled import ControlledShiftGenerator, make_controlled

__version__ = "1.5.0"
__all__ = ["DRIFT_PROFILES", "RAW_IQ_SCALE", "DriftParams", "IQDriftGenerator", "IQDriftGeneratorEvents", "PARAMS_PATH",
           "make_generator", "register_profiles", "ControlledShiftGenerator", "make_controlled"]
