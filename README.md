# fracn-pll-model

A Python phase-noise and spur model of a fractional-N charge-pump PLL, built from first principles
and validated against hand analysis. Open-source data only.

> **Status:** integer-N loop, phase-noise/jitter model, loop scaling and noise budget complete (18 tests passing).
> Next: reference-spur model and a transistor-level charge pump (IHP SG13G2).

## Target specification

| Parameter | Value | Note |
|---|---|---|
| Reference frequency | 40 MHz | |
| Output frequency | 6 GHz | 5–7 GHz LO range |
| Divider ratio N | 150 | integer for now; fractional from week 6 |
| Loop bandwidth (crossover fc) | 500 kHz | |
| Phase margin | 60° | |
| VCO gain Kvco | 100 MHz/V | |
| Charge-pump current Icp | 100 µA | |
| Integrated jitter | < 100 fs rms | system target (from week 2) |
| Reference spur | < −70 dBc | (from week 4) |
| Fractional spur | < −55 dBc | (from week 8) |

## Design method

The loop filter is a series R–C1 branch shunted by C2. C1 and R give the integrator and the stabilizing zero; C2 smooths the charge-pump current pulses on V<sub>ctrl</sub> to suppress the reference spur, at the cost of a third pole. The phase-domain loop gain is

$$L(s) = K\,\frac{1+s/\omega_z}{s^2\,(1+s/\omega_{p3})},\qquad K=\frac{I_{cp}K_{vco}}{2\pi N\,(C_1+C_2)},\qquad \omega_z=\frac{1}{RC_1},\qquad \omega_{p3}=\frac{C_1+C_2}{R\,C_1C_2}$$

**Phase margin.** The two integrators contribute −180°, so $PM(\omega_c) = \arctan(\omega_c/\omega_z) - \arctan(\omega_c/\omega_{p3})$. Setting $dPM/d\omega_c = 0$ gives $\omega_c = \sqrt{\omega_z\,\omega_{p3}}$: crossover belongs at the geometric mean of the zero and the pole. With $b = \omega_{p3}/\omega_z = 1 + C_1/C_2$,

$$PM_{max} = \arctan\frac{\sqrt{b}-1/\sqrt{b}}{2}\quad\Longrightarrow\quad \sqrt{b} = \tan PM + \sec PM$$

so the phase-margin target alone fixes the capacitor ratio: 60° → b ≈ 13.9, C1/C2 ≈ 12.9.

**Loop gain.** Forcing $|L(j\omega_c)| = 1$ at that point gives the exact condition $K = \omega_c^2/\sqrt{b}$. The usual approximation $\omega_z \ll \omega_c \ll \omega_{p3}$ (where $|L| \approx K/(\omega_z\omega_c)$) gives the same answer, because $(1+b)/(1+1/b) = b$ exactly.

**Spec → components.** `design_filter()` inverts these relations: PM → b; f<sub>c</sub> → ω<sub>z</sub>, ω<sub>p3</sub>; K → C1 + C2; b → C1, C2; ω<sub>z</sub> → R. For the nominal spec: **R = 50.8 kΩ, C1 = 23.4 pF, C2 = 1.81 pF** (f<sub>z</sub> = 134 kHz, f<sub>p3</sub> = 1.87 MHz). `tests/test_loop.py` checks the round trip: the forward model returns f<sub>c</sub> = 500 kHz and PM = 60.0°.

**Trade-off.** More phase margin needs a larger b: a bigger C1 (area) and a relatively smaller C2, which pushes ω<sub>p3</sub> up and weakens ripple filtering at f<sub>ref</sub>. Phase margin is bought with reference-spur attenuation; 55–65° is the usual compromise.

## Results

### Open-loop gain at the nominal design
![Bode plot](docs/bode_nominal.png)

### What happens if Icp changes with the filter fixed?
![Icp sweep](docs/icp_sweep.png)

Doubling I<sub>cp</sub> raises |L| by 6 dB at every frequency, so crossover moves to wherever the curve falls back to 0 dB — and how far depends on the local slope. At −20 dB/dec (ω<sub>z</sub> ≪ ω<sub>c</sub> ≪ ω<sub>p3</sub>) f<sub>c</sub> would double; at −40 dB/dec (below ω<sub>z</sub>) it would move only √2×. Here f<sub>c</sub> sits only √b ≈ 3.7× from each corner, so the local slope is ≈ −22.7 dB/dec and 2× I<sub>cp</sub> gives **f<sub>c</sub> × 1.82 (500 → 909 kHz)**. Because the design places f<sub>c</sub> at the phase-margin peak, moving crossover in *either* direction lowers PM: **60° → 55.6° at 2× I<sub>cp</sub>**.

### Output phase noise and integrated jitter
![Noise breakdown](docs/noise_breakdown.png)

Each source reaches the output through *(forward gain from its injection point) / (1 + L)*: reference and charge-pump noise are low-passed with gain N in-band (CP noise is reference noise once referred to the input by 2π/I<sub>cp</sub>), VCO noise is high-passed by 1/(1 + L), and the loop-filter resistor's noise is band-passed, peaking near f<sub>c</sub> and attenuated above ω<sub>p3</sub> by C2.

With placeholder source spectra (reference −150 dBc/Hz flat, CP 0.3 pA/√Hz, VCO −120 dBc/Hz at 1 MHz), the integrated jitter (10 kHz–100 MHz) is **251 fs rms — 2.5× over the 100 fs target**. The reference dominates in-band (183 fs, amplified by 20·log N = 43.5 dB), with the loop-filter resistor close behind near f<sub>c</sub> (131 fs). Narrowing the bandwidth alone stalls at ~220 fs because VCO noise takes over (an optimum bandwidth exists). A cleaner crystal is the strongest single lever (181 fs at −160 dBc/Hz). Meeting 100 fs needs a combined budget — next step.

| Change (one at a time; every row redesigns the loop filter for 60° PM at the stated f<sub>c</sub>) | Total jitter | Reference | CP | Resistor | VCO |
|---|---|---|---|---|---|
| Baseline (f<sub>c</sub> = 500 kHz) | 251 fs | 183 | 77 | 131 | 78 |
| f<sub>c</sub> → 250 kHz | 221 fs | 129 | 54 | 131 | 110 |
| 80 MHz reference, same −150 dBc/Hz floor (N = 75)* | 157 fs | 92 | 39 | 93 | 78 |
| Reference −160 dBc/Hz | 181 fs | 58 | 77 | 131 | 78 |
| I<sub>cp</sub> × 4 (filter redesigned: same f<sub>c</sub> and PM, so C × 4 and R ÷ 4) | 211 fs | 183 | 19 | 66 | 78 |

*Corrected 2026-11-28: this row was first labelled "reference doubler". A doubler also doubles the reference's phase (+6 dB), which cancels the 6 dB gained by halving N, so the crystal's own contribution is unchanged; a doubler only reduces noise referred to the PFD input (CP here). The row is valid only for a genuinely cleaner 80 MHz reference.

### Noise budget: what it takes to reach 100 fs
![Bandwidth sweep](docs/budget_bw_sweep.png)

`scripts/budget.py` searches three levers together — loop bandwidth (PM held at 60°), reference (crystal floor and an optional ×2 doubler) and I<sub>cp</sub> — each combination at its own optimum bandwidth.

- **An optimum bandwidth exists** (≈200 kHz at baseline): narrower lets VCO noise through, wider lets reference and CP noise through.
- **Only one combination meets 100 fs:** −165 dBc/Hz crystal + doubler + 400 µA → **90 fs**. Even there the placeholder VCO (−120 dBc/Hz at 1 MHz) contributes ~54 fs — the budget is really asking for a quieter VCO, which is the job of the LC-VCO (P2).
- **A doubler does not reduce the crystal's contribution.** Doubling the reference raises its phase noise by 6 dB while N halves (−6 dB): at the same bandwidth the reference term is unchanged (114 fs both ways). It does cut everything referred to the PFD and multiplied by N — CP noise halves (48 → 24 fs).
- **Loop-filter resistor noise is independent of bandwidth.** From the design equations, R ∝ N·ω<sub>c</sub>/I<sub>cp</sub>; its noise reaches the output with a band-pass peak ∝ R/ω<sub>c</sub>² over a width ∝ ω<sub>c</sub>, so σ²<sub>R</sub> ∝ R/ω<sub>c</sub> ∝ N/I<sub>cp</sub>. It sets a floor (131 fs at 100 µA, N = 150) that only more I<sub>cp</sub> or a lower N can move — one reason the budget needs 400 µA.

### Loop scaling
`pllmodel/scaling.py` rescales the loop (bandwidth, capacitor area, N, K<sub>vco</sub>) while holding phase margin: C1 and C2 scale together (fixed b), R ∝ 1/(f<sub>c</sub>-factor · C-factor), I<sub>cp</sub> ∝ f<sub>c</sub>² · C · N / K<sub>vco</sub>. Tests re-check every case against the forward model.

## About this project

A self-study project. The derivations, design decisions and analysis are my own; I used AI assistance (Claude) as a tutor, for Python scaffolding and for documentation drafting. Every result here is one I can derive and defend.

## Repository layout

```
pllmodel/loop.py        linear loop model: loop gain, closed loop, phase margin, loop-filter design
pllmodel/noise.py       noise transfer functions (ref, CP, VCO, loop-filter R), output PN, integrated jitter
pllmodel/scaling.py     rescale the loop (fc, cap area, N, Kvco) at constant phase margin
tests/test_loop.py      analytic checks (oracle values, round trip, PM optimum)
tests/test_noise.py     NTF shapes, low-pass + high-pass = 1, jitter oracle
tests/test_scaling.py   scaling cases re-checked against the forward model
scripts/bode.py         Bode plot at the nominal design
scripts/sweep_icp.py    fc and PM vs Icp with a fixed filter
scripts/plot_noise.py   output phase-noise breakdown and integrated jitter
scripts/budget.py       noise budget: bandwidth optimum and lever combinations vs the 100 fs spec
```

## Running it

```bash
pip install -r requirements.txt
pytest -v
python scripts/bode.py
python scripts/sweep_icp.py
python scripts/plot_noise.py
python scripts/budget.py
```
