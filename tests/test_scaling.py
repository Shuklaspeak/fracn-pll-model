"""
Tests for pllmodel.scaling. Each test re-checks the scaled loop with the real
forward model (phase_margin), so a wrong direction fails loudly.

Scenarios 1-3 are the 11-27 drill.
"""
import pytest

from pllmodel.loop import kvco_rad, design_filter, phase_margin
from pllmodel.scaling import scale_loop

N, KVCO, ICP, FC, PM = 150, kvco_rad(100e6), 100e-6, 500e3, 60.0
R, C1, C2 = design_filter(FC, PM, ICP, KVCO, N)


def check(fc_factor=1.0, cap_factor=1.0, N_factor=1.0, kvco_factor=1.0):
    """Scale, then measure fc and PM of the new loop with the forward model."""
    R2, C1n, C2n, Icp2 = scale_loop(R, C1, C2, ICP, fc_factor, cap_factor,
                                    N_factor, kvco_factor)
    fc2, pm2 = phase_margin(Icp2, KVCO * kvco_factor, N * N_factor, R2, C1n, C2n)
    assert fc2 == pytest.approx(FC * fc_factor, rel=0.01), "fc moved to the wrong place"
    assert pm2 == pytest.approx(PM, abs=0.5), "phase margin changed"
    return R2, C1n, C2n, Icp2


def test_identity():
    R2, C1n, C2n, Icp2 = check()
    assert (R2, C1n, C2n, Icp2) == pytest.approx((R, C1, C2, ICP))


def test_scenario1_halve_fc_same_icp():
    """Drill S1: halve fc, keep Icp -> C x4, R / 2."""
    R2, C1n, C2n, Icp2 = check(fc_factor=0.5, cap_factor=4.0)
    assert R2 == pytest.approx(R / 2)
    assert Icp2 == pytest.approx(ICP)


def test_scenario2_double_N():
    """Drill S2: N x2 at same fc and caps -> Icp x2 (not /2)."""
    R2, C1n, C2n, Icp2 = check(N_factor=2.0)
    assert Icp2 == pytest.approx(2 * ICP)
    assert R2 == pytest.approx(R)


def test_scenario3_quarter_area():
    """Drill S3: C /4 at same fc -> Icp /4, R x4 (not /4)."""
    R2, C1n, C2n, Icp2 = check(cap_factor=0.25)
    assert R2 == pytest.approx(4 * R)
    assert Icp2 == pytest.approx(ICP / 4)


def test_combined():
    """Everything at once: fc x2, caps x0.5, N x1.5, Kvco x0.7."""
    check(fc_factor=2.0, cap_factor=0.5, N_factor=1.5, kvco_factor=0.7)
