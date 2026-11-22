"""
Output phase-noise breakdown at the nominal design, and integrated jitter.
Run from the repo root:   python scripts/plot_noise.py
Saves docs/noise_breakdown.png

SOURCE SPECTRA ARE PLACEHOLDERS until the transistor-level blocks exist:
    reference : flat -150 dBc/Hz (40 MHz crystal oscillator)
    CP        : 0.3 pA/sqrt(Hz) effective (after duty cycle) -> replaced by P1b
    VCO       : -120 dBc/Hz at 1 MHz offset, -20 dB/dec     -> replaced by P2
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import matplotlib.pyplot as plt
from pllmodel.loop import kvco_rad, design_filter
from pllmodel.noise import output_noise_breakdown, integrate_jitter

F0 = 6e9
N, KVCO, ICP, FC, PM = 150, kvco_rad(100e6), 100e-6, 500e3, 60.0
R, C1, C2 = design_filter(FC, PM, ICP, KVCO, N)
pll = dict(Icp=ICP, Kvco=KVCO, N=N, R=R, C1=C1, C2=C2)

f = np.logspace(3, 8, 4000)                      # 1 kHz .. 100 MHz offset
ref_dbc = np.full_like(f, -150.0)
cp_in = 0.3e-12
vco_dbc = -120.0 - 20 * np.log10(f / 1e6)

L = output_noise_breakdown(f, pll, ref_dbc, cp_in, vco_dbc)

fig, ax = plt.subplots(figsize=(8, 5))
styles = {"ref": "--", "cp": "--", "R": "--", "vco": "--", "total": "-"}
for k in ["ref", "cp", "R", "vco", "total"]:
    ax.semilogx(f, L[k], styles[k], lw=2.5 if k == "total" else 1.2, label=k)
ax.axvline(FC, color="gray", lw=0.8, ls=":")
ax.set_xlabel("Offset frequency (Hz)")
ax.set_ylabel("Phase noise (dBc/Hz)")
ax.set_ylim(-170, -70)
ax.grid(True, which="both", alpha=0.3)
ax.legend()

try:
    jit = integrate_jitter(f, L["total"], F0, 10e3, 100e6)
    title = f"Output phase noise @ {F0/1e9:.0f} GHz — jitter (10 kHz–100 MHz) = {jit*1e15:.1f} fs rms"
    print(f"integrated jitter = {jit*1e15:.1f} fs rms (spec < 100 fs)")
except NotImplementedError:
    title = f"Output phase noise @ {F0/1e9:.0f} GHz"
ax.set_title(title)
fig.tight_layout()
out = pathlib.Path(__file__).resolve().parents[1] / "docs" / "noise_breakdown.png"
fig.savefig(out, dpi=150)
print(f"saved {out}")
