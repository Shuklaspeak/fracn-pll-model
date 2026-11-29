"""
Noise budget: what does it take to reach < 100 fs rms?
Run from the repo root:   python scripts/budget.py
Saves docs/budget_bw_sweep.png

Three levers, explored together:
  1. loop bandwidth fc        (swept; PM held at 60 deg via design_filter)
  2. reference                (crystal floor, and an optional frequency doubler)
  3. charge-pump current Icp  (more current -> lower CP noise referred to input)

IMPORTANT MODELING POINT — the doubler:
  A frequency doubler doubles the reference PHASE too, so its phase noise rises by
  20*log10(2) = +6 dB, while N halves (-6 dB in-band). The crystal's own contribution
  at the output is therefore UNCHANGED. A doubler helps the noise that is referred
  to the PFD input and multiplied by N — CP noise here — not the crystal itself.

Placeholder source spectra (same as plot_noise.py):
  crystal 40 MHz: flat floor (swept) · CP: 0.3 pA/sqrt(Hz) at Icp = 100 uA, i_n^2 ∝ Icp
  (W-scaled devices) · VCO: -120 dBc/Hz at 1 MHz, -20 dB/dec.
"""
import sys, pathlib, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import matplotlib.pyplot as plt
from pllmodel.loop import kvco_rad, design_filter
from pllmodel.noise import output_noise_breakdown, integrate_jitter

F_OUT, F_XTAL, PM, KVCO = 6e9, 40e6, 60.0, kvco_rad(100e6)
F = np.logspace(3, 8, 3000)                          # 1 kHz .. 100 MHz offset
F1, F2 = 10e3, 100e6                                 # jitter integration band
VCO_DBC = -120.0 - 20 * np.log10(F / 1e6) #???
SPEC_FS = 100.0


def jitter(fc, xtal_floor, doubler, icp):
    """Total and per-source jitter (fs) for one design point."""
    f_ref = F_XTAL * (2 if doubler else 1)
    N = F_OUT / f_ref
    ref_dbc = xtal_floor + (20 * np.log10(2) if doubler else 0.0)
    cp_in = 0.3e-12 * np.sqrt(icp / 100e-6)          # i_n^2 ∝ Icp
    R, C1, C2 = design_filter(fc, PM, icp, KVCO, N)
    pll = dict(Icp=icp, Kvco=KVCO, N=N, R=R, C1=C1, C2=C2) #what does this do?
    L = output_noise_breakdown(F, pll, np.full_like(F, ref_dbc), cp_in, VCO_DBC) #?
    return {k: integrate_jitter(F, v, F_OUT, F1, F2) * 1e15 for k, v in L.items()}, (R, C1, C2)


FC_GRID = np.logspace(np.log10(50e3), np.log10(3e6), 40) #??


def best_fc(xtal_floor, doubler, icp): #didn't understant what this is doing?
    """Sweep fc; return (fc_opt, jitter dict at fc_opt, (R, C1, C2))."""
    results = [(fc, *jitter(fc, xtal_floor, doubler, icp)) for fc in FC_GRID]
    fc, j, rc = min(results, key=lambda r: r[1]["total"]) #what is j?
    return fc, j, rc


# ---------------------------------------------------------------------------
# 1. Bandwidth sweep at the baseline (crystal -150, no doubler, 100 uA)
# ---------------------------------------------------------------------------
sweep = {k: [] for k in ["ref", "cp", "R", "vco", "total"]}
for fc in FC_GRID:
    j, _ = jitter(fc, -150.0, False, 100e-6)
    for k in sweep:
        sweep[k].append(j[k])

fig, ax = plt.subplots(figsize=(8, 5))
for k in ["ref", "cp", "R", "vco"]:
    ax.loglog(FC_GRID, sweep[k], "--", label=k)
ax.loglog(FC_GRID, sweep["total"], "-", lw=2.5, label="total")
ax.axhline(SPEC_FS, color="red", lw=1, ls=":", label="100 fs spec")
i_opt = int(np.argmin(sweep["total"]))
ax.axvline(FC_GRID[i_opt], color="gray", lw=0.8, ls=":")
ax.set_xlabel("Loop bandwidth fc (Hz)")
ax.set_ylabel("Integrated jitter, 10 kHz–100 MHz (fs rms)")
ax.set_title(f"Baseline: optimum fc = {FC_GRID[i_opt]/1e3:.0f} kHz → "
             f"{sweep['total'][i_opt]:.0f} fs")
ax.grid(True, which="both", alpha=0.3)
ax.legend()
fig.tight_layout()
out = pathlib.Path(__file__).resolve().parents[1] / "docs" / "budget_bw_sweep.png"
fig.savefig(out, dpi=150)
print(f"saved {out}\n")

# ---------------------------------------------------------------------------
# 2. Combinations, each at its own optimum bandwidth
# ---------------------------------------------------------------------------
print(f"{'crystal':>8} {'doubler':>8} {'Icp':>7} | {'fc_opt':>8} | {'total':>6} "
      f"{'ref':>6} {'cp':>6} {'R':>6} {'vco':>6} | meets?")
rows = []
for xtal, dbl, icp in itertools.product([-150, -155, -160, -165], [False, True],
                                        [100e-6, 200e-6, 400e-6]):
    fc, j, _ = best_fc(xtal, dbl, icp)
    rows.append((xtal, dbl, icp, fc, j))
    ok = "YES" if j["total"] < SPEC_FS else ""
    print(f"{xtal:>8} {str(dbl):>8} {icp*1e6:>5.0f}uA | {fc/1e3:>6.0f}k | "
          f"{j['total']:6.1f} {j['ref']:6.1f} {j['cp']:6.1f} {j['R']:6.1f} {j['vco']:6.1f} | {ok}")
