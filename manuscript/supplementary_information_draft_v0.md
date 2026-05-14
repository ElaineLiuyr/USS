# Supplementary Information Draft v1

Working title: Supplementary Information for "A simulation-trained latent active bubble population closure for interpreting non-equivalent sonochemical proxy observables"

This draft collects implementation-level equations, parameter choices, sensitivity checks and reproducibility notes that are too detailed for the main Methods section. The same terminology as the manuscript is used throughout: the latent bubble population is a reduced-order closure over simulated prior worlds, not a direct reconstruction of a unique experimental bubble population.

## S1. Reproducibility Map

| Component | Config / script | Main outputs |
|---|---|---|
| single-bubble 100k dataset | `configs/single_bubble_dataset_v1_100k.yaml`, `scripts/run_dataset_v1_cpu_parallel.py` | `data/single_bubble/dataset_v1_100k_low_fidelity.csv` |
| reduced-chemistry sensitivity | `configs/high_fidelity_points.yaml`, `scripts/run_high_fidelity_points.py`, `scripts/analyze_high_fidelity_v0.py` | `results/high_fidelity/mechanism_sensitivity.md` |
| residual correction sensitivity | `configs/residual_correction_v0.yaml`, `scripts/train_residual_correction.py`, `scripts/apply_residual_correction_phase_maps.py` | `results/high_fidelity/residual_correction_v0/`, `results/high_fidelity/corrected_phase_maps_summary.md` |
| cycle-convergence diagnostic | `configs/cycle_convergence_v1.yaml`, `scripts/analyze_cycle_convergence.py` | `results/single_bubble/cycle_convergence_v1/`, `figures/draft/cycle_convergence_v1.png` |
| acoustic field specification | `docs/acoustic_field_spec.md`, `src/acoustics/fields.py` | exact field formulas, quadrature weights, shielding and energy-proxy definitions |
| surrogate training | `configs/single_bubble_surrogate_v1.yaml`, `scripts/train_single_bubble_surrogate.py` | `models/single_bubble_surrogate/`, `results/surrogate/` |
| population-prior worlds | `configs/population_prior_v1_2k.yaml`, `scripts/run_population_prior_smoke.py` | `data/virtual_worlds/population_prior_v1_2k/` |
| LABP closure | `configs/labp_closure_v1.yaml`, `configs/labp_closure_v1_radius.yaml`, `configs/labp_integrated_head_v1.yaml` | `results/labp/labp_closure_v1*/`, `results/labp/labp_integrated_head_v1/` |
| mechanism ablations | `configs/population_prior_v1_no_shielding.yaml`, `configs/population_prior_v1_fixed_distribution.yaml` | `results/ablations/mechanism_v1/` |
| energy-budget ablation | `configs/population_prior_v1_energy_budget.yaml`, `configs/population_prior_v1_no_energy.yaml`, `scripts/analyze_energy_budget_ablation.py` | `results/ablations/no_energy/` |
| threshold constraint diagnostic | `configs/population_prior_v1_threshold.yaml`, `scripts/analyze_threshold_constraint.py` | `results/ablations/threshold_constraint/` |
| internal simulated-prior checks and Fig. 6 | `scripts/build_ablation_summary.py`, `scripts/plot_fig6_submission.py`, `scripts/plot_submission_readability_figures.py` | `results/ablations/summary.md`, `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`, `results/figures/fig6_internal_validation_submission/`, `figures/draft/Fig6_internal_validation_submission_v2.png` |
| literature checks | `scripts/run_literature_model_checks.py`, `scripts/plot_submission_readability_figures.py` | `results/literature/`, `figures/draft/Fig7_external_literature_checks_submission_v2.png` |
| uncertainty / ordering diagnostics | `scripts/summarize_uncertainty_coverage.py` | `results/literature/uncertainty_coverage.md`, `results/literature/uncertainty_coverage.csv` |
| single-bubble reproducibility tables | `scripts/build_single_bubble_repro_tables.py` | `manuscript/supplementary_tables/single_bubble_surrogate_errors_v1.md` |

## S1A. Nomenclature and Symbol Table

| Symbol | Meaning in this manuscript |
|---|---|
| `\xi` | Operating descriptor: frequency, nominal drive pressure, reactor type, liquid settings and flow/batch descriptors where applicable. |
| `u` | Nuisance variables for simulated prior worlds, including nuclei distribution, acoustic coupling, attenuation strength, spatial focusing, gas saturation and survival/fragmentation rules. |
| `P_\mathrm{drive}` | Nominal pressure-amplitude coordinate used to construct an idealized acoustic field. It is not a calibrated local reactor pressure. |
| `h_r(x)` | Dimensionless normalized pressure shape for reactor type `r` (uniform, standing-wave or horn near-field). |
| `P_a^0(x)` | Unattenuated local pressure amplitude, `P_\mathrm{drive} h_r(x)`. |
| `P_a^\mathrm{eff}(x)` | Shielded effective local pressure amplitude passed to the single-bubble response model. |
| `C_u(x)` | Normalized cumulative density/path proxy used in the mean-field shielding expression. |
| `\lambda_u` | Bounded attenuation-strength nuisance parameter, not a calibrated acoustic absorption coefficient. |
| `R_0` | Ambient bubble radius used in the single-bubble solver and population quadrature. |
| `R_\mathrm{res}` | Minnaert-style resonance-radius proxy used in threshold and representative-bubble diagnostics. |
| `q_\phi` | Single-bubble response vector containing geometric, thermal and proxy-chemistry outputs. |
| `S_\phi` | Trained single-bubble surrogate mapping local inputs to `q_\phi`. |
| `\pi_s^\mathrm{phys}` | Physics-defined soft state prior derived from single-bubble score functions. |
| `\pi_\theta` | State probability after the LABP closure correction or residual term. |
| `n_u(x,R_0)` | Simulated prior-world bubble population used to generate virtual labels. |
| `n_\theta(x,R_0,s\mid\xi,u)` | LABP latent population closure over radius, space and activity state. |
| `Q_{m,s}(q_\phi)` | State-dependent observable-head contribution for virtual observable `m`. |
| `C_m` | Observable scale factor used in formal head equations or one-point literature diagnostics. |
| `Y_m`, `\hat Y_m` | Virtual observable/proxy response and model prediction for SL, OH/TA, H2O2 or KI/I3-. |
| `\hat{\mathbf g}_{b,s}` | Predicted 12-bin radius by 5-state latent fraction in the radius-binned LABP models. |
| `A_{b,s,m}` | Fixed radius-state observable-head coefficient used by the integrated-head oracle-consistency prototype. |
| `s_E` | Energy-budget scaling factor applied when the virtual population exceeds the available acoustic-energy proxy. |
| `g_\mathrm{th}` | Soft cavitation-threshold gate applied to strong-collapse state priors. |
| `\Delta_\psi` | Reduced air-chemistry residual stress-test correction in log space. |
| `D_\mathrm{corr}` | Frobenius or mean-absolute distance between observable correlation matrices. |

## S2. Single-Bubble Solver, Proxy Chemistry and Surrogate Errors

### S2.1 Keller--Miksis Equation

The reference low-fidelity single-bubble solver is implemented in `src/single_bubble/km_solver.py`. It solves

```math
\left(1-\frac{\dot R}{c}\right)R\ddot R
+
\frac{3}{2}
\left(1-\frac{\dot R}{3c}\right)\dot R^2
=
\frac{1}{\rho}
\left(1+\frac{\dot R}{c}\right)F
+
\frac{R}{\rho c}\frac{dF}{dt},
```

with

```math
F=
p_B
-
p_\infty(t)
-
\frac{2\sigma}{R}
-
\frac{4\mu\dot R}{R},
```

and

```math
p_\infty(t)=p_0-P_a\sin(2\pi ft).
```

The code evaluates `dF/dt` explicitly except for the viscous acceleration term `-4 mu Rddot/R`; this term is moved to the left-hand side through the effective acceleration coefficient

```math
\left(1-\frac{\dot R}{c}\right)R+\frac{4\mu}{\rho c}.
```

### S2.2 Gas, Thermal and Vapor Assumptions

The low-fidelity solver uses a compact polytropic air/vapor model. This layer is used to construct broad state-prior phase maps and surrogate targets; it is not intended to provide quantitative gas-temperature histories or calibrated sonochemical yields:

```math
p_B(R)=p_v+
\left(p_0+\frac{2\sigma}{R_0}-p_v\right)
\left(\frac{R_0}{R}\right)^{3\gamma},
```

with `gamma=1.4` for air. The low-fidelity gas temperature proxy is

```math
T_g(R)=
T_0
\left(\frac{R_0}{R}\right)^{3(\gamma-1)}.
```

Vapor pressure is held constant in the low-fidelity model (`p_v=2338 Pa` for the default water property set). No explicit evaporation/condensation, vapor transport, non-equilibrium heat transfer or gas diffusion is included in this layer. Those effects are outside the low-fidelity state-prior map and are represented only indirectly in the reduced-chemistry sensitivity path.

Default liquid properties in the solver are `rho=998.2 kg m^-3`, `c=1481 m s^-1`, `mu=1e-3 Pa s`, `sigma=0.072 N m^-1`, `p0=101325 Pa`, and `T0=293.15 K`; the formal dataset samples temperature, viscosity and surface tension around the water baseline according to `configs/single_bubble_dataset_v1_100k.yaml`.

### S2.3 Numerical Protocol and Failure Handling

The formal `dataset_v1_100k` run uses:

| item | value |
|---|---:|
| ODE backend | SciPy `solve_ivp` |
| method | `DOP853` |
| cycles simulated | 4 |
| cycles analyzed | last 3 |
| points per cycle | 60 |
| relative tolerance | `1e-6` |
| absolute tolerance | `1e-9` |
| maximum step | period / 30 |
| CPU workers | 12 |

The solver marks a row as failed if any of the following occurs:

- the ODE integration fails;
- the solution is empty;
- any radius or wall-velocity trace is non-finite;
- `R <= 0.02 R0`;
- `|Rdot| >= 0.8 c`;
- the parallel runner catches a solver exception, e.g. an overflow in an extreme-collapse row.

The formal 100000-row dataset contains 99830 valid rows and 170 failures. Failure rows are retained in metadata and in failure-risk training files, but are excluded from the single-bubble surrogate regression loss because their response vectors may contain non-finite proxy values. Event-terminated rows are retained when the traces remain finite and do not trigger the failure criteria.

The regression split summary is archived in `manuscript/supplementary_tables/single_bubble_surrogate_split_summary_v1.csv`.

### S2.4 Low-Fidelity Proxy Equations

The proxy chemistry layer is implemented in `src/chemistry/low_fidelity.py`. These quantities are smooth regime indicators, not calibrated chemical yields. For a trajectory segment in the analyzed cycles, define

```math
A(t)=4\pi R(t)^2,\quad
V(t)=\frac{4}{3}\pi R(t)^3,
```

```math
h_K(T)=\exp[-K/T],
```

and the collapse gate

```math
G_c(t)=
\sigma\left(\frac{T_g(t)-T_c}{T_c/8}\right)
\sigma\left(
\frac{\max[-\dot R(t),0]-u_c}{u_c}
\right),
```

with multiplication between the two sigmoid factors, `T_c=1200 K`, and `u_c=1 m s^-1`. Expansion and compression gates are

```math
G_e(t)=\max\left[\frac{R(t)}{R_0}-1,0\right],
\quad
G_p(t)=\max\left[1-\frac{R(t)}{R_0},0\right].
```

The integrated proxies are

```math
\Phi_\mathrm{OH}^{low}
=
\int A(t)G_c(t)\exp[-12000/T_g(t)]\,dt,
```

```math
\Phi_{\mathrm{H_2O_2,bubble}}^{low}
=
\int A(t)G_c(t)\exp[-9000/T_g(t)]\,dt,
```

```math
\Phi_{\mathrm{H_2O_2,recomb}}^{low}
=
\int
\left[
A(t)G_c(t)\exp[-12000/T_g(t)]
\right]^2 dt,
```

```math
\Phi_{\mathrm{H_2O_2}}^{low}
=
\Phi_{\mathrm{H_2O_2,bubble}}^{low}
+
\Phi_{\mathrm{H_2O_2,recomb}}^{low},
```

```math
\Phi_\mathrm{SL}^{low}
=
\int
V(t)G_c(t)G_p(t)\exp[-22000/T_g(t)]\,dt,
```

```math
\Phi_\mathrm{interface}^{low}
=
\int
A(t)[1+G_e(t)]\exp[-6000/T_g(t)]\,dt,
```

```math
\Phi_\mathrm{red}^{low}
=
\Phi_\mathrm{consume}^{low}
=
\int
V(t)
\sigma\left(\frac{T_g(t)-9000}{1200}\right)
[1+G_p(t)]\,dt,
```

and

```math
\Phi_\mathrm{collapse\,work}^{low}
=
\int |\dot R(t)|G_p(t)\,dt.
```

All integrals are evaluated by trapezoidal integration over the last analyzed cycles after clipping negative rates to zero.

### S2.5 Reduced Air-Chemistry Residual Stress Test

The reduced air-chemistry path is a sensitivity stress test, not an experimental calibration of the OH/H2O2 observable heads. The v0 representative set contains 1084 points selected from overheated/oxidant-consuming, high-temperature, radical-producing, SL-active, threshold-mixed, high-pressure and control strata. Two reduced-chemistry runs failed through KM re-integration overflow and are retained in `data/single_bubble/high_fidelity_failures.csv`. The residual-correction model therefore uses 1082 valid rows.

The reduced chemistry target is the clipped log-space residual

```math
\Delta_\psi=
\log_{10}(q_\mathrm{high}+\epsilon)
-
\log_{10}(q_\mathrm{low}+\epsilon),
\quad
\Delta_\psi\in[-80,25].
```

The clipping is not a cosmetic detail: the reduced chemistry and the smooth low-fidelity proxies differ by very large factors. On the representative set, the median reduced-minus-low residuals are -21.86 log10 units for OH and -42.32 log10 units for H2O2. The corresponding low-versus-reduced Spearman correlations are 0.565 and 0.566.

Residual-correction test performance is:

| target | test delta MAE | test delta RMSE | test delta R2 | interpretation |
|---|---:|---:|---:|---|
| OH residual | 13.18 | 18.21 | 0.641 | usable for coarse mechanism-sensitivity mapping |
| H2O2 residual | 17.30 | 23.08 | 0.323 | weak; only suitable for stress-test visualization |
| reducing-channel residual | 13.21 | 18.26 | 0.639 | coarse sensitivity signal |
| consumption residual | 19.15 | 26.83 | -0.007 | not reliable as a quantitative correction |

Applying this model to the five-frequency phase-map grid gives median predicted shifts of -78.26 log10 units for OH and -78.05 log10 units for H2O2. Peak locations change in four of five frequency groups for both OH and H2O2, with median absolute pressure shift 0.167 MPa. These corrected maps should therefore be read as evidence that chemical mechanism choice can move inferred optimum regions. They should not be used as calibrated absolute yields, nor as proof that the OH/H2O2 heads are chemically validated.

### S2.6 Single-Bubble Surrogate Per-Target Errors

The v1 balanced surrogate is a mixture-of-experts MLP trained on standardized log10-transformed valid rows. Its test mean log10 MAE is 1.184 and its mean log-space R2 is 0.919. The per-target test errors are:

| target | log10 MAE | log10 RMSE | R2 log10 |
|---|---:|---:|---:|
| Rmax_over_R0 | 0.0338 | 0.0958 | 0.9757 |
| Rmin_over_R0 | 0.0580 | 0.0998 | 0.8237 |
| Tmax_K | 0.0696 | 0.1198 | 0.8238 |
| max_wall_velocity_m_s | 0.1705 | 0.2460 | 0.9366 |
| collapse_severity | 0.3485 | 0.5020 | 0.9221 |
| E_abs_proxy_J | 0.1365 | 0.3208 | 0.9770 |
| Phi_OH_low | 1.1890 | 1.9626 | 0.9140 |
| Phi_H2O2_low | 0.9159 | 1.5030 | 0.9191 |
| Phi_H2O2_bubble_low | 0.9133 | 1.5034 | 0.9191 |
| Phi_H2O2_recomb_low | 2.4446 | 4.0261 | 0.9131 |
| Phi_SL_low | 3.9687 | 7.1081 | 0.8880 |
| Phi_interface_low | 0.3856 | 0.6414 | 0.9529 |
| Phi_red_low | 0.1290 | 0.2801 | 0.9859 |
| Phi_consume_low | 0.1271 | 0.2795 | 0.9859 |
| Phi_collapse_work_low | 6.8752 | 14.5581 | 0.8437 |

The full evaluation/test/OOD table is archived in `manuscript/supplementary_tables/single_bubble_surrogate_errors_v1.md` and `single_bubble_surrogate_errors_v1.csv`.

### S2.7 Cycle-Convergence Check

The formal low-fidelity dataset uses four total acoustic cycles and analyzes the final three cycles. To check whether this numerical protocol changes the state-prior regime labels, 34 representative cases were rerun with 4, 8 and 12 total cycles while keeping the final-three-cycle analysis window fixed. The cases were selected from the multi-frequency phase maps and the formal 100000-row dataset to cover all five physics-defined states, with additional emphasis on the radical-producing and overheated/oxidant-consuming regimes.

No selected run failed numerically. Relative to the 12-cycle reference, the overall dominant-state match fraction was 0.853 for both 4-cycle and 8-cycle reruns. Match fractions were 1.000 for the selected `s0_low_activity`, `s1_interfacial_ros`, `s3_sl_active` and `s4_over_hot_consuming` cases, but only 0.375 for selected `s2_radical_producing` cases. Median feature deltas were small: for 4 versus 12 cycles, median relative deltas were `2.52e-13` for `Rmax_over_R0` and `1.75e-13` for `Tmax_K`; median absolute log10 deltas were `5.90e-11`, `4.15e-11` and `1.87e-10` for OH, H2O2 and SL proxies, respectively. The p90 log-proxy deltas were much larger because the selected boundary/stress cases include near-floor and near-threshold proxy values.

This diagnostic supports using the four-cycle protocol for broad low-fidelity phase-map construction in stable regimes, but it also adds a caveat: radical-producing boundary regions are cycle-sensitive under the present soft state prior and should not be overinterpreted as sharply classified states. The complete table and figure are archived in `results/single_bubble/cycle_convergence_v1/` and `manuscript/supplementary_tables/cycle_convergence_v1.md`.

## S3. Acoustic Fields and Shielding

The full implementation-level specification is archived in `docs/acoustic_field_spec.md`. This section summarizes the definitions used by the v1/v2 population-prior worlds. The acoustic fields are idealized pressure-amplitude maps used for reduced-order closure training; they are not calibrated reactor simulations.

The config variable `pressure_Pa` is the nominal drive-pressure amplitude `P_drive` in Pa. The unattenuated local field is

```math
P_a^0(x_i;\xi,u)=\eta_uP_\mathrm{drive}h_r(x_i),
```

where `eta_u=eta_ac` is sampled in `[0.20,0.90]` and `h_r(x)` is normalized to a maximum of one. The v1/v2 pressure grid is `[0.12,0.20,0.35,0.50,0.65,0.80] MPa`.

The default spatial grid uses `points_per_reactor=24`, `height_m=0.06`, `radius_m=0.025`, `horn_lz_m=0.018` and `horn_lr_m=0.010`. Each point stores `point_id`, `x_norm`, `z_m`, `r_m`, `path_coordinate`, `pressure_shape=h_r` and a normalized quadrature weight `space_weight`.

The three field shapes are:

- uniform: `h_r(x)=1`;
- standing wave: `h_r(x)=0.15+0.85|\sin(\pi x)|`, normalized by its maximum on the midpoint axial grid;
- horn near-field:

```math
h_r(r,z)=
\frac{\exp(-z/l_z)\exp[-r^2/(2l_r^2)]}
{\max_j \exp(-z_j/l_z)\exp[-r_j^2/(2l_r^2)]}.
```

The uniform and standing-wave reactors use one-dimensional midpoint axial quadrature with `space_weight=1/N`. The horn near-field uses a cylindrical annular grid with weights proportional to `pi(r_+^2-r_-^2) Delta z`, normalized to sum to one.

Mean-field shielding is

```math
P_a^\mathrm{eff}(x_i)=P_a^0(x_i)\exp[-\lambda_uC_u(x_i)],
```

with

```math
C_u(x_i)=
\frac{\sum_{j:\ell_j\le \ell_i}\rho_u^\mathrm{proxy}(x_j)w_j}
{\max_i\sum_{j:\ell_j\le \ell_i}\rho_u^\mathrm{proxy}(x_j)w_j}.
```

Here `ell_i=path_coordinate_i`, `w_i=space_weight_i`, and `rho_u^proxy` is a pointwise normalized population-density proxy. The no-shielding ablation sets `lambda_u=0` or directly bypasses attenuation.

The attenuation strength `lambda_u=attenuation_strength` is sampled in `[0,1.5]`. It is a bounded nuisance/sensitivity parameter in the virtual-world ensemble, not a calibrated acoustic absorption coefficient in `Np/m`. The standalone attenuation sensitivity check pairs full and no-shielding worlds over this range and reports effective-pressure and observable shifts.

Population spatial preference uses the same field shape:

```math
\omega_x(x_i|u)=
\frac{0.2+h_r(x_i)^{\kappa_u}}
{\sum_j[0.2+h_r(x_j)^{\kappa_u}]w_j},
```

where `kappa_u=spatial_focus` is sampled in `[0,2.5]`. The `0.2` background floor prevents all nuclei from collapsing into the pressure maximum.

Spatial smoothness is computed from the pointwise latent density:

```math
N_\theta(x_i)=\int n_\theta(x_i,R_0)dR_0.
```

With graph edges `e=(i,j)`, the diagnostic/regularization term is

```math
\mathcal L_\mathrm{smooth}
=
\lambda_r
\frac{\sum_e w_e
\left[
\frac{\log(N_\theta(x_j)+\epsilon)-\log(N_\theta(x_i)+\epsilon)}
{d_e}
\right]^2}
{\sum_e w_e}.
```

The default weights are `lambda_r=0.1` for uniform fields, `1.0` for standing-wave fields and `0.25` for horn near-fields. The lower horn weight prevents the diagnostic from penalizing the intended near-field localization too strongly.

## S4. Population-Prior Worlds

The Minnaert radius proxy is

```math
R_\mathrm{res}(f)=
\frac{1}{2\pi f}
\left(\frac{3\gamma P_0}{\rho}\right)^{1/2}.
```

The radius prior is a mixture of lognormal components:

```math
p_R(R_0|f,u)=
\sum_{k=1}^{K_u}
a_{k,u}
\operatorname{LogNormal}
\left(R_0;\log(b_{k,u}R_\mathrm{res}),\sigma_{k,u}\right).
```

The current nuclei modes are `small_nuclei`, `resonant` and `broad_tail`; each uses three mixture components centered at different multiples of `R_res`.

Spatial preference is

```math
\omega_x(x_i|u)=
\frac{0.2+h_r(x_i)^{\kappa_u}}
{\sum_j[0.2+h_r(x_j)^{\kappa_u}]w_j}.
```

The survival/fragmentation factor is

```math
S(R_0,P_a^\mathrm{eff},f,u)
=
\operatorname{clip}\{(0.15+0.85A)(1-\chi_uHL),0.03,1\},
```

where

```math
A=\sigma[(P_a^\mathrm{eff}-120000)/80000],
```

```math
H=\sigma[(P_a^\mathrm{eff}-650000)/120000],
```

```math
L=\sigma[(R_0/R_\mathrm{res}-1.8)/0.4].
```

The simulated prior density is

```math
n_u(x_i,R_j|\xi,u)=
N_u\omega_x(x_i|u)p_R(R_j|f,u)
S(R_j,P_a^\mathrm{eff}(x_i),f,u).
```

### Energy-Budget Proxy

For the v1 virtual-world diagnostic, the uncapped absorbed-energy proxy is computed from the same population weights used by the observable heads:

```math
E_{\mathrm{abs},u}^{\mathrm{uncapped}}
=
\sum_{i,j}
n_u(x_i,R_j)\Delta R_j w_i
\left(1-\frac{1}{2}r_{\mathrm{fail},ij}\right)
E_{\mathrm{abs},ij}^{\mathrm{SB}} .
```

The available acoustic-energy proxy is

```math
E_{\mathrm{avail},u}
=
\alpha_E
\frac{(\eta_u P_{\mathrm{drive}})^2}{2\rho c}
A_t\tau ,
```

where `alpha_E=0.02` and `tau=1 s` in the v1 diagnostic configs. If the uncapped absorbed-energy proxy exceeds the available proxy, the whole population density is scaled by

```math
s_E=\min\left(1,\frac{E_{\mathrm{avail},u}}
{E_{\mathrm{abs},u}^{\mathrm{uncapped}}}\right),
\quad
n_u \leftarrow s_E n_u .
```

The no-energy ablation sets `s_E=1` while keeping the same sampled worlds and acoustic fields. This constraint is used as an idealized virtual-world energy diagnostic, not as a calibrated acoustic power balance for a specific reactor.

### Cavitation-Threshold Soft Gate

The v1 threshold constraint applies an idealized Minnaert-radius-aware pressure gate to the strong activity states. The resonant radius is

```math
R_\mathrm{res}(f)=
\frac{1}{2\pi f}
\sqrt{\frac{3\gamma p_0}{\rho}}.
```

The local pressure threshold is

```math
P_\mathrm{th}(R_0,f)
=
P_{\mathrm{th},0}
\left[
1+a_\mathrm{th}
\left|\log\left(\frac{R_0}{R_\mathrm{res}}\right)\right|^2
\right],
```

with `P_th,0=150 kPa` and `a_th=0.35` in the v1 diagnostic. The soft gate is

```math
g_\mathrm{th}
=
g_\mathrm{min}
+
(1-g_\mathrm{min})
\sigma\left(
\frac{P_a^\mathrm{eff}-P_\mathrm{th}}{\Delta P_\mathrm{th}}
\right),
```

where `g_min=0.02` and `Delta P_th=45 kPa`. For `s2_radical_producing`, `s3_sl_active` and `s4_over_hot_consuming`, the state probabilities are updated as

```math
\tilde{\pi}_s
=
g_\mathrm{th}\pi_s,
\quad
s\in\{s2,s3,s4\},
```

and then all five state probabilities are renormalized. The no-threshold paired comparison sets `g_th=1` while keeping the same virtual-world seed, acoustic fields and nuclei priors.

This constraint is intended to formalize the assumption that strong collapse/radical/SL states should be improbable below a radius- and frequency-dependent cavitation threshold. It is not a calibrated threshold law for a specific transducer or reactor.

## S5. Physics-Defined Activity States

States are defined as:

| State | Label | Intended physical region |
|---|---|---|
| `s0` | low activity / stable | low expansion, low temperature, weak chemistry |
| `s1` | interfacial ROS | high interface flux and moderate collapse |
| `s2` | radical-producing | OH/H2O2 production window |
| `s3` | SL-active | high SL proxy and strong collapse |
| `s4` | overheated/oxidant-consuming collapse | high temperature and reducing/consumption channels |

The prior probability is

```math
\pi_s^\mathrm{phys}(q_\phi)=
\frac{\exp[z_s(q_\phi)/\tau_s]}
{\sum_{s'}\exp[z_{s'}(q_\phi)/\tau_s]},
\quad \tau_s=0.75.
```

Bounded features are

```math
A_T=\operatorname{clip}(T_\mathrm{max}/5000,0,1),
```

```math
A_R=\operatorname{clip}
\left[
\frac{\log(1+\max(R_\mathrm{max}/R_0-1,0))}
{\log(1+8)},0,1
\right],
```

```math
A_E=\operatorname{clip}[\log(1+E_\mathrm{abs}/10^{-8}),0,1],
\quad
A_C=\operatorname{clip}[\log(1+\Phi_\mathrm{collapse}/10^{-5}),0,1],
```

and

```math
G_H=\sigma[(T_\mathrm{max}-5000)/500].
```

Let `L_rad`, `L_int`, `L_SL` and `L_red` be percentile-scaled ranks of radical, interface, SL and reducing/consuming log proxy strengths. The v2 state-score forms are:

```math
z_0 =
2.0(1-A_R)+1.4(1-A_T)+1.0(1-A_E)+1.0(1-A_\mathrm{chem})-2.0F,
```

```math
z_1 =
1.8L_\mathrm{int}+0.8A_R+0.4(1-L_\mathrm{SL})+0.3(1-G_H)-1.5F,
```

```math
z_2 =
2.0L_\mathrm{rad}+0.6A_T+0.4A_C+0.5(1-L_\mathrm{red})+0.5(1-G_H)-1.5F,
```

```math
z_3 =
2.2L_\mathrm{SL}+0.9A_T+0.7A_C+0.2A_R-1.2F,
```

```math
z_4 =
2.2G_H+1.8L_\mathrm{red}G_H+0.8A_TG_H+0.4A_CG_H+2.0G_H-1.3(1-G_H)-1.2F.
```

`F` is the solver-failure flag or risk signal.

### S5.1 s4 Merge and Over-Hot Threshold Sensitivity

The `s4_over_hot_consuming` state is intentionally restrictive and is retained as a rare stress-state rather than as a broadly populated class. A post-hoc sensitivity diagnostic tests two questions:

1. whether merging `s4` into `s3_sl_active` changes the main observable decomposition;
2. whether changing the overheated-state midpoint, width and boost parameters creates low-temperature or statistically dominant `s4` behavior.

In the population-prior virtual worlds, `s4` contributes `0.00117` of the total latent population and `0.00160` of the SL observable-head contribution. It contributes zero direct OH, H2O2 and KI positive observable-head mass under the current head definitions. The stress-channel terms associated with `s4` correspond to H2O2 consumption/source ratio `0.0706` and KI reduction/source ratio `0.181`. Thus `s4` is a mechanism tag for extreme-collapse consuming/reducing channels, not a dominant net-oxidant source.

On the formal 100k single-bubble map, the baseline prior has 14 dominant `s4` cases, and none occur below 5000 K. The threshold variants tested were:

- `merge_s4_to_s3`, which transfers baseline `s4` probability to `s3`;
- `strict_mid5500`, with overheated-state midpoint 5500 K;
- `loose_mid4800_width800`, with midpoint 4800 K and width 800 K;
- `broad_width1200`, with width 1200 K;
- `low_boost0` and `high_boost4`, with overheated-state boost 0 and 4.

The number of dominant `s4` cases ranges from 0 to 26 across these variants, and no variant produces a dominant `s4` case below 5000 K. Across the tested variants and observables, the maximum contribution-fraction L1 distance from the baseline is `0.150`, and the maximum single-state fraction shift is `0.0749`. The largest shift occurs in the SL split between `s3` and `s4`; OH, H2O2 and KI key radical/oxidant group fractions change only weakly. The full diagnostic is stored in `results/states/s4_merge_sensitivity/`, with compact tables in `manuscript/supplementary_tables/s4_sensitivity_v1.*` and the supplementary figure `figures/draft/s4_sensitivity_v1.png`.

## S6. LABP Closure Loss

The manuscript-level closure is

```math
n_\theta(x,R_0,s|\xi,u)=
n_\theta(x,R_0|\xi,u)\pi_\theta(s|x,R_0,\xi,u),
```

with

```math
\pi_\theta(s|\cdot)\propto
\pi_s^\mathrm{phys}(q_\phi)\exp[r_{\theta,s}(\cdot)].
```

The current v1 implementation predicts

```math
\hat{\tilde{\mathbf y}}=f_\theta(\xi,u),
\quad
\hat{\mathbf f}=\operatorname{softmax}(\ell_{\theta,s}),
\quad
\hat{\mathbf g}_{b,s}=\operatorname{softmax}(\ell_{\theta,b,s}).
```

The training loss is

```math
\mathcal L =
\operatorname{MSE}(\hat{\tilde{\mathbf y}},\tilde{\mathbf y})
+\lambda_sD_\mathrm{KL}(\mathbf f\|\hat{\mathbf f})
+\lambda_{sr}D_\mathrm{KL}(\hat{\mathbf f}\|\mathbf f)
+\lambda_rD_\mathrm{KL}(\mathbf g\|\hat{\mathbf g})
+\lambda_{rr}D_\mathrm{KL}(\hat{\mathbf g}\|\mathbf g).
```

For `labp_closure_v1_radius`, the current weights are `lambda_s=0.4`, `lambda_sr=0.2`, `lambda_r=0.6` and `lambda_rr=0.1`.

### S6.1 Integrated-Head Prototype

To distinguish the v1 joint amortized closure from a training-time latent-integrated graph, an additional prototype was trained with no direct observable head. The model predicts only the discretized radius-state distribution:

```math
\hat{\mathbf g}_{b,s}=\operatorname{softmax}(\ell_{\theta,b,s}).
```

For each virtual world, the population-prior generator exports fixed radius-state observable-head coefficients

```math
A_{b,s,m}=\frac{Y_{b,s,m}}{g_{b,s}},
```

with zero coefficients where `g_{b,s}` is numerically zero. The observable prediction used in the training loss is then

```math
\hat Y_m=\sum_{b,s}\hat g_{b,s}A_{b,s,m}.
```

The loss combines standardized log-observable MSE with weak state and radius-state KL regularization:

```math
\mathcal L_\mathrm{int}=
\operatorname{MSE}(\log_{10}\hat{\mathbf Y},\log_{10}\mathbf Y)
+0.05D_\mathrm{KL}(\mathbf f\|\hat{\mathbf f})
+0.15D_\mathrm{KL}(\mathbf g\|\hat{\mathbf g})
+0.0075D_\mathrm{KL}(\hat{\mathbf g}\|\mathbf g).
```

The prototype uses float64 training because SL and OH floors can fall below the stable float32 range. On the v1 radius split, the integrated-head prototype gives test mean log10 MAE 0.017, state-fraction MAE 0.00425, radius-state MAE 0.000731 and observable-correlation distance 0.000719. The full table is archived in `manuscript/supplementary_tables/labp_integrated_head_v1.md` and `results/labp/labp_integrated_head_v1/`.

## S7. Observable Heads

For quadrature cell `i`, the damped population weight is

```math
W_i=n_i\Delta R_iw_i(1-0.5r_i),
```

where `r_i` is failure risk clipped to `[0,1]`.

The implemented SL head is

```math
Y_\mathrm{SL}=
\sum_iW_i[p_{i,3}\Phi_{\mathrm{SL},i}+0.65p_{i,4}\Phi_{\mathrm{SL},i}].
```

The OH/TA head is

```math
Y_\mathrm{OH}=
\sum_iW_i[0.65p_{i,1}+p_{i,2}+0.25p_{i,3}]
\Phi_{\mathrm{OH},i}.
```

The H2O2 head defines

```math
H_i=\Phi_{\mathrm{H2O2},i}+0.15\Phi_{\mathrm{H2O2,recomb},i},
```

and

```math
Y_\mathrm{H2O2}=
\sum_i
\max\{W_i(p_{i,1}+p_{i,2}+0.25p_{i,3})H_i
-0.25W_ip_{i,4}\Phi_{\mathrm{consume},i},0\}.
```

The KI/I3- net-oxidation proxy is

```math
\Phi_{\mathrm{KI},i}=
\max[\Phi_{\mathrm{OH},i}+\Phi_{\mathrm{H2O2},i}-0.35\Phi_{\mathrm{red},i},0],
```

```math
Y_\mathrm{KI}=
\sum_iW_i(p_{i,1}+p_{i,2}+0.20p_{i,3})\Phi_{\mathrm{KI},i}.
```

SCL is represented only through pre-specified external correlation proxies. The default display proxy in Figure 7 is `population_fraction_v2`.

## S8. External Literature Checks

Literature data are not used for training. The external checks are qualitative consistency checks:

- Kanthale 2008: normalized SL and H2O2 trend checks.
- Zhu et al. 2025: reported vs model-derived correlation matrix.
- Juretic 2015: batch-flow OH/TA ordering and flow-rate/residence proxy ordering.

### S8.1 Setting-Level Data Audit

The current core literature corpus was audited for strict external setting-level test data. The audit checks whether the same source provides frequency, pressure or power, reactor descriptors, calibrated local pressure or enough metadata to derive it, nuclei or gas-condition information, and raw SL/OH/H2O2/KI/SCL outputs at the same experimental setting level.

No complete independent setting-level multi-dosimetry dataset is available in the current corpus. Kanthale 2008 provides partial point-level SL and H2O2 digitizations; Juretic 2015 provides partial point-level OH/TA batch-flow and flow-rate data; Zhu et al. 2025 provides complete setting-level SL/SCL tables but not setting-level KI/I3, total ROS or H2O2 raw values. The compact audit table is stored in `manuscript/supplementary_tables/setting_level_external_audit_v1.csv`.

This is why the manuscript describes these comparisons as qualitative external consistency checks rather than complete setting-level external validation.

### S8.2 Kanthale Power--Pressure Mapping and One-Point Calibration

Kanthale 2008 reports acoustic power, not local pressure amplitude. The current check therefore uses an explicit idealized mapping to the standing-wave virtual-reactor pressure grid:

```math
P_\mathrm{map}=P_\mathrm{min}+
\operatorname{clip}
\left(
\frac{W-W_\mathrm{min}}{W_\mathrm{max}-W_\mathrm{min}},
0,1
\right)
(P_\mathrm{max}-P_\mathrm{min}).
```

For the current audit, `W_min=2.4 W`, `W_max=29 W`, `P_min=0.12 MPa`, `P_max=0.80 MPa`, and the nearest pressure is selected from `[0.12, 0.20, 0.35, 0.50, 0.65, 0.80] MPa`. The digitized frequencies are mapped to the nearest simulated frequencies: 213 to 150 kHz, 355 to 300 kHz, 647 to 500 kHz, and 1056 to 1000 kHz. This mapping is a model-checking device, not an acoustic calibration of the Kanthale reactor.

The one-point scale diagnostic is

```math
a_m =
\frac{Y^\mathrm{exp}_{m,1}}
{\hat Y^\mathrm{model}_{m,1}},
\quad
\hat Y^\mathrm{cal}_{m,j}=a_m\hat Y^\mathrm{model}_{m,j}.
```

In implementation, this scale is computed separately for each observable-frequency series from the first finite positive experimental/model pair in ascending digitized power order. It is used only to inspect raw-scale behavior and nuisance-band inclusion. The primary reported Kanthale comparison uses global and within-frequency normalized trends. The complete mapping and one-point calibration tables are stored in `results/literature/external_mapping_audit/` and `manuscript/supplementary_tables/external_check_mapping_audit_v1.*`.

#### S8.2.1 Kanthale Pressure-Mapping Sensitivity

Because the Kanthale study reports acoustic power rather than local pressure amplitude, a sensitivity diagnostic varies the idealized `W -> P_a` mapping used in the model check. The scenario set includes:

- power transform: linear and square-root in normalized reported power;
- pressure endpoints: baseline `0.12--0.80 MPa` plus low/high/compressed/expanded endpoint perturbations spanning `0.10--0.90 MPa`;
- frequency matching: nearest simulated frequency and log-frequency interpolation of log10 virtual-world medians;
- pressure selection after mapping: nearest virtual pressure-grid point.

The diagnostic contains 28 scenarios. The baseline `linear_baseline_nearest` case reproduces the main-text metrics: SL global Spearman `0.963`, H2O2 global Spearman `0.898`, SL within-frequency Spearman mean `0.952` and H2O2 within-frequency Spearman mean `0.938`.

Across all scenarios, SL remains rank-stable: global Spearman ranges from `0.788` to `0.963`, and mean within-frequency Spearman ranges from `0.816` to `0.952`. H2O2 is more sensitive to the pressure mapping: global Spearman ranges from `0.589` to `0.916`, and mean within-frequency Spearman ranges from `0.646` to `0.938`. The weakest H2O2 cases occur for square-root transforms with high upper-pressure endpoints. Frequency interpolation versus nearest-frequency matching has a smaller effect than the power-pressure transform and endpoint choices.

This diagnostic supports using Kanthale as a broad normalized trend model check, especially for SL ranking, while explicitly limiting any claim about calibrated pressure-power mapping, absolute yields or peak-power prediction. The full sensitivity outputs are stored in `results/literature/kanthale_mapping_sensitivity/`, with compact tables in `manuscript/supplementary_tables/kanthale_mapping_sensitivity_v1.*` and the supplementary figure `figures/draft/kanthale_mapping_sensitivity_v1.png`.

### S8.3 Zhu et al. 2025 Summary-Statistic Correlation Check

The Zhu et al. 2025 check uses manually transcribed reported Pearson and Spearman correlations from Fig. 15. It is therefore a summary-statistic correlation check, not a setting-level validation of the experimental settings. The model-side variables are log10 virtual-world observables for SL, KI/I3-, H2O2 and total ROS. SCL is represented only by predefined correlation proxies derived from the interfacial `s1` state and radius/state information; it is not a trained quantitative head.

The default display proxy is `population_fraction_v2`, the relative `s1_interfacial_ros` population fraction. All predefined proxy variants are reported in the sensitivity table, including `flux_v1`, `surface_window_v2`, `surface_saturating_v2`, `population_fraction_v2`, `surface_fraction_v2`, `interface_contrast_v2` and `inverse_radius_v2`. For the selected display proxy, Spearman pair MAE is 0.183 and the matrix Frobenius distance is 0.962. Across all seven proxy variants, Spearman pair MAE ranges from 0.183 to 0.400, and the reported SCL-involving Spearman correlations fall within the proxy envelope for 4/4 pairs. Pearson pair MAE ranges from 0.215 to 0.353, with proxy-envelope inclusion for 3/4 SCL-involving Pearson pairs.

The complete Zhu et al. proxy-sensitivity table is stored in `results/literature/rsc_2025/scl_proxy_sensitivity.csv` and summarized in `manuscript/supplementary_tables/external_check_mapping_audit_v1.md`.

### S8.4 Correlation and Ordering Metrics

Correlation-matrix distance is

```math
D_\mathrm{corr}=
\|\operatorname{Corr}(\hat{\mathbf Y})-
\operatorname{Corr}(\mathbf Y)\|_F.
```

Digitized literature values are approximate and used for trend, correlation and ordering checks, not absolute calibration.

## S9. Internal Simulated-Prior Checks and Sensitivity Tables

The internal simulated-prior evidence package is provided in `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`.
It contains:

- Table S1: claim-evidence summary for LABP, direct baselines, single-scalar, single-bubble, shielding, radius-distribution, energy-budget and threshold-gate checks.
- Table S2: Figure 6 v3 internal check summary.
- Table S3-S5: observable-head dominant-state stability, correlation sensitivity and magnitude sensitivity under 512 head-weight perturbations.

The corresponding machine-readable tables are stored in `manuscript/supplementary_tables/*.csv`.

The submission version of Figure 6 is generated by `scripts/plot_fig6_submission.py`. It uses the same internal simulated-prior evidence but reorganizes it into model-family, latent-error, scalar-bottleneck, grouped-holdout and mechanism-ablation panels. The panel data are archived in `results/figures/fig6_internal_validation_submission/`. The grouped-holdout folds are stored in `results/labp/grouped_validation/` and summarized in `manuscript/supplementary_tables/grouped_validation_v1.md`. These splits are block-split out-of-prior diagnostics, not random held-out interpolation checks: leave-frequency, leave-reactor and leave-nuclei mean observable log10 MAEs are 1.234, 2.019 and 1.157, respectively.

The Major Revision baseline table is stored in `manuscript/supplementary_tables/major_revision_baselines_v1.md`. It adds:

- a stronger single-scalar activity baseline with a nonlinear observable decoder;
- an oracle PCA scalar bottleneck that reconstructs observables from a one-dimensional scalar computed from the true observable vector;
- a capacity-matched radius-resolved no-state baseline that predicts 12 radius-bin fractions while collapsing the activity-state dimension.

The key test-split results are:

| model | observable log10 MAE | correlation distance | latent metric |
|---|---:|---:|---:|
| LABP radius-state | 0.533 | 0.149 | radius-state MAE 0.00149 |
| direct MLP no-states | 0.648 | 0.101 | none |
| scalar linear decoder | 1.381 | 0.938 | none |
| scalar flexible decoder | 1.381 | 0.351 | none |
| oracle PCA scalar | 1.244 | 0.938 | none |
| radius no-state | 0.614 | 0.122 | radius MAE 0.00541 |

These controls support a narrower conclusion: radius information is useful even without states, and direct ML can interpolate observables, but a single scalar bottleneck is not sufficient and a state-resolved latent decomposition remains the more interpretable closure.

## S10. External Uncertainty-Band and Ordering Diagnostics

The manuscript does not report calibrated experimental prediction intervals. The literature sources generally do not provide enough information on local pressure amplitude, nuclei distribution, acoustic coupling, optical collection, probe chemistry and digitization uncertainty to support calibrated absolute-yield coverage. Instead, the external checks use three narrower diagnostics:

1. `nuisance-prior band inclusion`: whether digitized Kanthale SL/H2O2 points fall inside the 10th-90th percentile virtual-world band after the same normalization or one-point scaling used in the trend check;
2. `proxy-envelope inclusion`: whether reported Zhu et al. 2025 SCL-involving correlations fall inside the envelope produced by predefined SCL correlation-only proxy variants;
3. `ordering consistency`: whether Juretic OH/TA digitizations obey the expected batch/flow or residence-time ordering.

The complete output is stored in `results/literature/uncertainty_coverage.md` and `results/literature/uncertainty_coverage.csv`.

| Diagnostic | Scope | Items | Included | Fraction | Interpretation |
|---|---:|---:|---:|---:|---|
| Kanthale nuisance-prior band inclusion | global normalized H2O2 | 22 | 8 | 0.364 | global normalized bands are narrow and should not be read as calibrated prediction intervals |
| Kanthale nuisance-prior band inclusion | global normalized SL | 22 | 7 | 0.318 | global normalized bands are narrow and mainly test trend location |
| Kanthale nuisance-prior band inclusion | within-frequency H2O2 | 22 | 22 | 1.000 | within-series normalization gives broad nuisance bands |
| Kanthale nuisance-prior band inclusion | within-frequency SL | 22 | 20 | 0.909 | within-series normalization gives broad nuisance bands |
| Kanthale one-point calibrated raw-band inclusion | H2O2 | 22 | 15 | 0.682 | raw q10-q90 model band after one-point scaling |
| Kanthale one-point calibrated raw-band inclusion | SL | 22 | 15 | 0.682 | raw q10-q90 model band after one-point scaling |
| Zhu et al. 2025 SCL proxy-envelope inclusion | Pearson r | 4 | 3 | 0.750 | only SCL-involving reported pairs receive proxy envelopes |
| Zhu et al. 2025 SCL proxy-envelope inclusion | Spearman rho | 4 | 4 | 1.000 | selected-proxy Spearman pair MAE is 0.183 |
| Juretic batch-flow ordering | same energy-density bins | 4 | 4 | 1.000 | batch OH/TA exceeds continuous-flow OH/TA in all matched bins |
| Juretic residence-time ordering | same-amplitude flow pairs | 24 | 24 | 1.000 | lower flow rate / longer residence proxy gives higher OH/TA |

The population-prior ensemble contains 2160 worlds and 144 operating conditions, with 15 nuisance samples per condition. The median 10th-90th percentile nuisance-band widths are 5.34, 3.42, 3.15 and 2.89 log10 units for SL, OH, H2O2 and KI, respectively. For state fractions, the corresponding median band widths are 0.179 for `s0`, 0.0558 for `s1`, 0.0671 for `s2`, 0.0684 for `s3` and 0.00044 for `s4`.

These diagnostics should be cited as model-check inclusion or ordering diagnostics. They should not be described as calibrated uncertainty coverage unless future experiments provide calibrated uncertainty models for pressure, nuclei, optics and chemistry.

## S11. Supplementary Figure Captions

**Figure S1. Reduced-chemistry residual-corrected OH and H2O2 phase maps.**
Low-fidelity OH/H2O2 proxies are compared with residual-corrected maps derived from the reduced air-chemistry representative set. The residual model has large clipped log-space errors and is used as a mechanism-sensitivity stress test rather than as absolute chemical yield prediction or OH/H2O2-head validation. Peak locations shift in most frequency groups, supporting the decision to treat chemical mechanism sensitivity explicitly.

File: `figures/draft/Fig2_phase_maps_corrected.png`

**Figure S2. Reduced air-chemistry sensitivity.**
The reduced-chemistry representative set compares low-fidelity proxy outputs with reduced air-chemistry outputs in selected radical-producing, SL-active, overheated/oxidant-consuming and boundary regimes. The residual range spans many log units and motivates a clipped residual-correction model; the figure should be read as chemical-mechanism sensitivity, not calibrated yield validation.

File: `figures/draft/high_fidelity_v0_sensitivity.png`

**Figure S3. Observable-head weight sensitivity.**
The observable-head weights were perturbed within pre-specified sign-preserving ranges. SL and OH dominant-state assignments remain stable across the perturbation set, while magnitude shifts are reported separately. This check supports the use of fixed-sign head weights without treating each observable head as an unconstrained fitted model.

File: `figures/draft/head_weight_sensitivity_v1.png`

**Figure S4. Physics-defined states versus freely learned states.**
Freely learned state components are compared with the physics-defined state prior. The diagnostic evaluates component stability and alignment with physical state profiles, supporting the decision to define latent states from single-bubble response features instead of allowing arbitrary labels.

File: `figures/draft/free_states_ablation_v1.png`

**Figure S5. No-RTD ablation for OH/TA flow response.**
The reduced-order residence-time-distribution head is compared with an amplitude-only no-RTD response using digitized Juretic 2015 flow-rate data. The RTD head preserves same-amplitude flow-rate ordering, whereas the no-RTD response loses the residence-time trend.

File: `figures/draft/no_rtd_flow_oh_ablation_v1.png`

**Figure S6. Shielding sanity check.**
Matched full and no-shielding virtual worlds are compared over attenuation and pressure subsets. No-shielding systematically increases predicted SL, OH, H2O2 and KI responses in high-attenuation/high-pressure settings, supporting the role of shielding as a limiting mechanism in the virtual-world ensemble.

File: `figures/draft/shielding_sanity_v1.png`

**Figure S7. Mean-field attenuation sensitivity.**
The attenuation-strength nuisance variable is swept over a bounded range and paired with no-shielding worlds. The strongest attenuation bins show the largest no-shielding shifts, confirming that the attenuation parameter behaves as a sensitivity proxy rather than as a calibrated absorption coefficient.

File: `figures/draft/attenuation_sensitivity_v1.png`

**Figure S8. Spatial smoothness diagnostic.**
The graph finite-difference smoothness penalty is evaluated for uniform, standing-wave and horn near-field density profiles. The penalty is zero for constant fields, moderate for standing waves and lower-weighted for horn near-fields so that intended near-field localization is not over-penalized.

File: `figures/draft/spatial_smoothness_v1.png`

**Figure S9. Juretic 2015 flow-rate and OH/TA RTD-head check.**
Digitized Juretic 2015 flow-rate data are used to test whether the OH/TA response is more consistent with a residence-time-distribution head than with an amplitude-only no-RTD head. The reduced-order head uses a mean residence proxy derived from inverse flow rate and integrates the cumulative unit-rate OH/TA response over a normalized RTD. It gives a monotonic ordering consistent with all same-amplitude flow-rate pairings in the digitized set. This is a proxy consistency check of the flow head, not a calibrated RTD reconstruction of the Juretic reactor.

File: `figures/draft/oh_flow_rtd_head_juretic_v1.png`

**Figure S10. Energy-budget diagnostic and no-energy ablation.**
The energy-budget and no-energy virtual worlds use matched sampled worlds and acoustic fields. The diagnostic shows the uncapped absorbed-energy ratio, the pressure dependence of budget activation, and observable shifts when the energy cap is removed. Because the v1 cap scales the whole population uniformly, it constrains observable magnitudes but leaves state-fraction and radius-state-fraction decompositions essentially unchanged.

File: `figures/draft/no_energy_budget_ablation_v1.png`

**Figure S11. Cavitation-threshold constraint diagnostic.**
The threshold and no-threshold virtual worlds use matched sampled worlds, acoustic fields and nuclei priors. The diagnostic shows the weighted `P_a^\mathrm{eff}/P_\mathrm{th}` distribution, pressure dependence of strong-state suppression, threshold-active observable shifts, and global state-composition changes. Unlike the v1 energy budget, the threshold gate selectively suppresses `s2/s3/s4` and changes latent composition.

File: `figures/draft/threshold_constraint_diagnostic_v1.png`

**Figure S12. Single-bubble dataset coverage and solver-failure scan.**
The formal 100000-row low-fidelity dataset is summarized by radius, pressure, frequency, dominant physical state and solver status. The run produced 170 solver failures, which are retained as metadata and later used for the failure-risk diagnostic instead of being silently discarded.

File: `figures/draft/dataset_v1_100k_coverage.png`

**Figure S13. Single-bubble cycle-convergence diagnostic.**
Representative single-bubble cases were rerun with 4, 8 and 12 total acoustic cycles while analyzing the last three cycles. No selected run failed. Median feature deltas relative to the 12-cycle reference are small, and selected `s0`, `s1`, `s3` and `s4` cases retain their dominant state. State switches are concentrated in `s2` radical-producing boundary cases, so the four-cycle protocol is treated as adequate for broad low-fidelity phase-map construction but not as evidence for sharp classification of radical-producing boundary regimes.

File: `figures/draft/cycle_convergence_v1.png`
