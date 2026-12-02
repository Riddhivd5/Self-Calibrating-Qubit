"""Alias kept so existing scripts run unchanged: this module IS selfcal_readout.refit (moved there on 25 Nov 2026)."""
import sys

from selfcal_readout import refit as _m

sys.modules[__name__] = _m
