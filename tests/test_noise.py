"""Tests for pllmodel.noise. Run from the repo root:  pytest -v"""

import numpy as np
import pytest

from pllmodel.loop import kvco_rad, design_filter
from pllmodel.noise import (ntf_ref, ntf_cp, ntf_vco, ntf_r,
                            integrate_jitter, dbc_to_sphi, sphi_to_dbc)

N, KVCO, ICP, FC, PM = 150, kvco_rad(100e6), 100e-6, 500e3, 60.0
R, C1, C2 = design_filter(FC, PM, ICP, KVCO, N)
ARGS = (ICP, KVCO, N, R, C1, C2)
F = np.logspace(2, 9, 20001)


def test_unit_conversions_round_trip():
    assert sphi_to_dbc(dbc_to_sphi(-110.0)) == pytest.approx(-110.0)


def test_ref_is_lowpass_with_gain_N():
    H = np.abs(ntf_ref(F, *ARGS))
    assert H[0] == pytest.approx(N, rel=0.01)          # in-band: x N
    assert H[-1] < 1e-3 * N                            # far out: rejected


def test_cp_is_ref_referred_by_2pi_over_icp():
    assert np.allclose(ntf_cp(F, *ARGS), ntf_ref(F, *ARGS) * 2 * np.pi / ICP)


def test_vco_is_highpass():
    H = np.abs(ntf_vco(F, *ARGS))
    assert H[0] < 1e-3                                 # in-band: suppressed
    assert H[-1] == pytest.approx(1.0, rel=0.01)       # far out: passes


def test_lowpass_plus_highpass_is_one():
    """ref/N and VCO transfer functions add to exactly 1: L/(1+L) + 1/(1+L)."""
    s = ntf_ref(F, *ARGS) / N + ntf_vco(F, *ARGS)
    assert np.allclose(s, 1.0)


def test_r_noise_is_bandpass_peaking_near_fc():
    H = np.abs(ntf_r(F, *ARGS))
    f_peak = F[np.argmax(H)]
    assert 0.2 * FC < f_peak < 5 * FC                  # peaks near the loop bandwidth
    assert H[0] < 1e-2 * H.max() and H[-1] < 1e-2 * H.max()


def test_jitter_oracle():
    f = np.logspace(3, 8, 20001)
    L = np.full_like(f, -110.0)
    sigma_t = integrate_jitter(f, L, f0=5e9, f1=10e3, f2=1e6)
    assert sigma_t == pytest.approx(141.6e-15, rel=0.01)
