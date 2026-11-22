"""
Phase-noise model of the type-II, third-order charge-pump PLL.

Each noise source is injected where it physically lives, and reaches the output phase
through   (forward gain from the injection point to phi_out) / (1 + L).

CONVENTIONS
    L(f)  "script-L": single-sideband phase noise in dBc/Hz
    S_phi(f) = 2 * 10**(L/10)   double-sideband phase-noise PSD in rad^2/Hz
    Noise transfer functions (NTFs) are complex; |NTF|^2 scales PSDs.

UNITS of each NTF (phi_out per unit of source):
    ntf_ref : rad / rad     (reference or divider phase noise)
    ntf_cp  : rad / A       (charge-pump noise current)
    ntf_vco : rad / rad     (free-running VCO phase noise)
    ntf_r   : rad / V       (loop-filter resistor noise voltage, in series with R)
"""

import numpy as np

from pllmodel.loop import loop_gain

K_BOLTZMANN = 1.380649e-23  # J/K


# ---------------------------------------------------------------------------
# Unit conversions (done for you)
# ---------------------------------------------------------------------------

def dbc_to_sphi(L_dbc):
    """SSB phase noise in dBc/Hz -> DSB phase PSD S_phi in rad^2/Hz."""
    return 2 * 10 ** (np.asarray(L_dbc, dtype=float) / 10)


def sphi_to_dbc(S_phi):
    """DSB phase PSD in rad^2/Hz -> SSB phase noise in dBc/Hz."""
    return 10 * np.log10(np.asarray(S_phi, dtype=float) / 2)


def resistor_noise_psd(R, T=300.0):
    """Thermal noise voltage PSD of a resistor, 4kTR, in V^2/Hz."""
    return 4 * K_BOLTZMANN * T * R


# ---------------------------------------------------------------------------
# Noise transfer functions — YOURS (yesterday's table, one line each)
# All take the same arguments as loop_gain: (f, Icp, Kvco, N, R, C1, C2)
# ---------------------------------------------------------------------------

def ntf_ref(f, Icp, Kvco, N, R, C1, C2):
    """
    Reference (or divider) phase noise -> output phase.
    Expect: low-pass, |NTF| -> N in-band.
    Hint: L = loop_gain(f, Icp, Kvco, N, R, C1, C2), then one line.
    """
    L = loop_gain(f, Icp, Kvco, N, R, C1, C2)
    return N * L / (1 + L)


def ntf_cp(f, Icp, Kvco, N, R, C1, C2):
    """
    Charge-pump noise current (A) -> output phase (rad).
    Expect: same shape as ntf_ref, scaled by 2*pi/Icp.
    Bonus: write it using ntf_ref(...) — that IS the 'refer it to the input' insight.
    """
    H_ref = ntf_ref(f, Icp, Kvco, N, R, C1, C2)
    return (2 * np.pi / Icp) * H_ref


def ntf_vco(f, Icp, Kvco, N, R, C1, C2):
    """
    Free-running VCO phase noise -> output phase.
    Expect: high-pass, |NTF| -> 1 out-of-band.
    """
    L = loop_gain(f, Icp, Kvco, N, R, C1, C2)
    return 1 / (1 + L)


def ntf_r(f, Icp, Kvco, N, R, C1, C2):
    """
    Loop-filter resistor noise voltage (V, in series with R) -> output phase (rad).
    Two factors:
      1. divider to Vctrl through C2:  [C1/(C1+C2)] / (1 + s/wp3),  wp3 = (C1+C2)/(R*C1*C2)
      2. Vctrl -> phi_out:              (Kvco/s) / (1 + L)
    Expect: band-pass, peaking near fc.
    """
    L = loop_gain(f, Icp, Kvco, N, R, C1, C2)
    s = 1j * 2 * np.pi * f
    wp3 = (C1 + C2) / (R*C1*C2)
    ntfr = ((C1 / (C1 + C2)) / (1 + (s / wp3))) * ((Kvco / s) / (1 + L))
    return ntfr


# ---------------------------------------------------------------------------
# Combining sources (done for you)
# ---------------------------------------------------------------------------

def output_noise_breakdown(f, pll, ref_dbc, cp_in, vco_dbc, T=300.0):
    """
    Output phase noise contributed by each source, in dBc/Hz.

    pll     : dict with keys Icp, Kvco, N, R, C1, C2
    ref_dbc : reference phase noise at f (dBc/Hz) — scalar or array
    cp_in   : CP noise current density (A/sqrt(Hz)) — scalar or array
    vco_dbc : free-running VCO phase noise at f (dBc/Hz) — array

    Returns dict {'ref', 'cp', 'vco', 'R', 'total'} of dBc/Hz arrays.
    """
    args = (f, pll["Icp"], pll["Kvco"], pll["N"], pll["R"], pll["C1"], pll["C2"])
    S = {
        "ref": np.abs(ntf_ref(*args)) ** 2 * dbc_to_sphi(ref_dbc),
        "cp":  np.abs(ntf_cp(*args)) ** 2 * np.asarray(cp_in, dtype=float) ** 2,
        "vco": np.abs(ntf_vco(*args)) ** 2 * dbc_to_sphi(vco_dbc),
        "R":   np.abs(ntf_r(*args)) ** 2 * resistor_noise_psd(pll["R"], T),
    }
    S["total"] = S["ref"] + S["cp"] + S["vco"] + S["R"]
    return {k: sphi_to_dbc(v) for k, v in S.items()}


# ---------------------------------------------------------------------------
# Jitter — YOURS (Sunday)
# ---------------------------------------------------------------------------

def integrate_jitter(f, L_dbc, f0, f1, f2):
    """
    RMS jitter (seconds) of a carrier at f0 from SSB phase noise L_dbc(f),
    integrated from f1 to f2.

        sigma_phi^2 = 2 * integral L(f) df   (L in linear units, not dB)
        sigma_t     = sigma_phi / (2*pi*f0)

    TODO (yours):
      1. keep only f1 <= f <= f2   (numpy: mask = (f >= f1) & (f <= f2))
      2. convert L from dBc/Hz to linear: 10**(L/10)
      3. integrate with np.trapezoid(y, x)   (trapezoid rule; works on log-spaced f)
      4. sigma_phi = sqrt(2 * that); return sigma_phi / (2*pi*f0)
    Oracle: flat -110 dBc/Hz from 10 kHz to 1 MHz at 5 GHz -> 142 fs.
    """
    f = np.asarray(f, dtype=float)
    L = np.asarray(L_dbc, dtype=float)
    mask = (f >= f1) & (f <= f2)
    L_linear = 10 ** (L[mask] / 10)
    sigma_phi_2 = 2 * np.trapezoid(L_linear, f[mask])
    sigma_phi = np.sqrt(sigma_phi_2)
    return sigma_phi / (2 * np.pi * f0)
