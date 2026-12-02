"""The selfcal_readout package and the root-level aliases are the same modules, and the packaged fit parameters match the analysis output."""
import filecmp
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.join(os.path.dirname(__file__), "..")


def test_aliases_are_the_package_modules():
    import iq_generator, iq_generator_controlled, iq_generator_events, iq_generator_refit
    import selfcal_readout as sr
    assert iq_generator is sr.generator
    assert iq_generator_events is sr.events
    assert iq_generator_refit is sr.refit
    assert iq_generator_controlled is sr.controlled
    assert iq_generator.DRIFT_PROFILES is sr.DRIFT_PROFILES


def test_packaged_params_match_analysis_output():
    import selfcal_readout as sr
    assert filecmp.cmp(sr.PARAMS_PATH, os.path.join(ROOT, "analysis", "refit_results", "refit_params.json"), shallow=False)


def test_public_api_runs():
    import numpy as np
    import selfcal_readout as sr
    iq, st = sr.IQDriftGenerator(sr.DriftParams(drift_profile="q1", rng_seed=0)).generate_shots(n_shots=200, t_hours=5.0)
    assert iq.shape == (200,) and set(np.unique(st)) <= {0, 1}
    for g in (sr.make_generator("q2", seed=1), sr.make_controlled("q1", seed=1, kind="step")):
        iq, st = g.generate_shots(n_shots=100, t_hours=60.0)
        assert np.isfinite(iq).all()
