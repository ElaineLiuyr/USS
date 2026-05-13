# Supplementary Information Draft v1

Working title: Supplementary Information for "A physics-constrained latent active bubble population model for multi-observable sonochemical activity"

This draft collects implementation-level equations, parameter choices, sensitivity checks and reproducibility notes that are too detailed for the main Methods section. The same terminology as the manuscript is used throughout: the latent bubble population is a reduced-order closure over simulated prior worlds, not a direct reconstruction of a unique experimental bubble population.

## S1. Reproducibility Map

| Component | Config / script | Main outputs |
|---|---|---|
| single-bubble 100k dataset | `configs/single_bubble_dataset_v1_100k.yaml`, `scripts/run_dataset_v1_cpu_parallel.py` | `data/single_bubble/dataset_v1_100k_low_fidelity.csv` |
| surrogate training | `configs/single_bubble_surrogate_v1.yaml`, `scripts/train_single_bubble_surrogate.py` | `models/single_bubble_surrogate/`, `results/surrogate/` |
| population-prior worlds | `configs/population_prior_v1_2k.yaml`, `scripts/run_population_prior_smoke.py` | `data/virtual_worlds/population_prior_v1_2k/` |
| LABP closure | `configs/labp_closure_v1.yaml`, `configs/labp_closure_v1_radius.yaml` | `results/labp/labp_closure_v1*/` |
| mechanism ablations | `configs/population_prior_v1_no_shielding.yaml`, `configs/population_prior_v1_fixed_distribution.yaml` | `results/ablations/mechanism_v1/` |
| energy-budget ablation | `configs/population_prior_v1_energy_budget.yaml`, `configs/population_prior_v1_no_energy.yaml`, `scripts/analyze_energy_budget_ablation.py` | `results/ablations/no_energy/` |
| threshold constraint diagnostic | `configs/population_prior_v1_threshold.yaml`, `scripts/analyze_threshold_constraint.py` | `results/ablations/threshold_constraint/` |
| internal validation evidence summary | `scripts/build_ablation_summary.py` | `results/ablations/summary.md`, `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md` |
| literature checks | `scripts/run_literature_model_checks.py` | `results/literature/`, `figures/draft/Fig7_external_literature_checks_v1.png` |
| uncertainty / ordering diagnostics | `scripts/summarize_uncertainty_coverage.py` | `results/literature/uncertainty_coverage.md`, `results/literature/uncertainty_coverage.csv` |

## S2. Acoustic Fields and Shielding

The unattenuated field is

```math
P_a^0(x;\xi)=P_\mathrm{drive}h_r(x),
```

where `h_r(x)` is normalized to a maximum of one. The three field shapes are:

- uniform: `h_r(x)=1`;
- standing wave: `h_r(x)=0.15+0.85|\sin(\pi x)|`, normalized by its maximum;
- horn near-field:

```math
h_r(r,z)=
\exp(-z/l_z)\exp[-r^2/(2l_r^2)].
```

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

The no-shielding ablation sets `lambda_u=0`.

The attenuation strength `lambda_u` is a bounded nuisance/sensitivity parameter in the virtual-world ensemble, not a calibrated acoustic absorption coefficient. The standalone attenuation sensitivity check pairs full and no-shielding worlds over `0 <= lambda_u <= 1.5` and reports effective-pressure and observable shifts.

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

## S3. Population-Prior Worlds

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

## S4. Physics-Defined Activity States

States are defined as:

| State | Label | Intended physical region |
|---|---|---|
| `s0` | low activity / stable | low expansion, low temperature, weak chemistry |
| `s1` | interfacial ROS | high interface flux and moderate collapse |
| `s2` | radical-producing | OH/H2O2 production window |
| `s3` | SL-active | high SL proxy and strong collapse |
| `s4` | over-hot consuming | high temperature and reducing/consumption channels |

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

## S5. LABP Closure Loss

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

## S6. Observable Heads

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

## S7. External Literature Checks

Literature data are not used for training. The external checks are:

- Kanthale 2008: normalized SL and H2O2 trend checks.
- RSC 2025: reported vs model-derived correlation matrix.
- Juretic 2015: batch-flow OH/TA ordering and flow-rate/residence proxy ordering.

The one-point scale diagnostic is

```math
a_m =
\frac{Y^\mathrm{exp}_{m,1}}
{\hat Y^\mathrm{model}_{m,1}},
\quad
\hat Y^\mathrm{cal}_{m,j}=a_m\hat Y^\mathrm{model}_{m,j}.
```

Correlation-matrix distance is

```math
D_\mathrm{corr}=
\|\operatorname{Corr}(\hat{\mathbf Y})-
\operatorname{Corr}(\mathbf Y)\|_F.
```

Digitized literature values are approximate and used for trend, correlation and ordering checks, not absolute calibration.

## S8. Internal Validation and Sensitivity Tables

The internal validation evidence package is provided in `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`.
It contains:

- Table S1: claim-evidence summary for LABP, direct baselines, single-scalar, single-bubble, shielding, radius-distribution, energy-budget and threshold-gate checks.
- Table S2: Figure 6 v3 internal validation summary.
- Table S3-S5: observable-head dominant-state stability, correlation sensitivity and magnitude sensitivity under 512 head-weight perturbations.

The corresponding machine-readable tables are stored in `manuscript/supplementary_tables/*.csv`.

## S9. External Uncertainty-Band and Ordering Diagnostics

The manuscript does not report calibrated experimental prediction intervals. The literature sources generally do not provide enough information on local pressure amplitude, nuclei distribution, acoustic coupling, optical collection, probe chemistry and digitization uncertainty to support calibrated absolute-yield coverage. Instead, the external checks use three narrower diagnostics:

1. `nuisance-prior band inclusion`: whether digitized Kanthale SL/H2O2 points fall inside the 10th-90th percentile virtual-world band after the same normalization or one-point scaling used in the trend check;
2. `proxy-envelope inclusion`: whether reported RSC 2025 SCL-involving correlations fall inside the envelope produced by predefined SCL correlation-only proxy variants;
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
| RSC 2025 SCL proxy-envelope inclusion | Pearson r | 4 | 3 | 0.750 | only SCL-involving reported pairs receive proxy envelopes |
| RSC 2025 SCL proxy-envelope inclusion | Spearman rho | 4 | 4 | 1.000 | selected-proxy Spearman pair MAE is 0.183 |
| Juretic batch-flow ordering | same energy-density bins | 4 | 4 | 1.000 | batch OH/TA exceeds continuous-flow OH/TA in all matched bins |
| Juretic residence-time ordering | same-amplitude flow pairs | 24 | 24 | 1.000 | lower flow rate / longer residence proxy gives higher OH/TA |

The population-prior ensemble contains 2160 worlds and 144 operating conditions, with 15 nuisance samples per condition. The median 10th-90th percentile nuisance-band widths are 5.34, 3.42, 3.15 and 2.89 log10 units for SL, OH, H2O2 and KI, respectively. For state fractions, the corresponding median band widths are 0.179 for `s0`, 0.0558 for `s1`, 0.0671 for `s2`, 0.0684 for `s3` and 0.00044 for `s4`.

These diagnostics should be cited as model-check inclusion or ordering diagnostics. They should not be described as calibrated uncertainty coverage unless future experiments provide calibrated uncertainty models for pressure, nuclei, optics and chemistry.

## S10. Supplementary Figure Captions

**Figure S1. High-fidelity residual-corrected OH and H2O2 phase maps.**
Low-fidelity OH/H2O2 proxies are compared with residual-corrected maps derived from the reduced air-chemistry representative set. The corrected maps are used as a mechanism-sensitivity stress test rather than as absolute chemical yield predictions. Peak locations shift in most frequency groups, supporting the decision to treat chemical mechanism sensitivity explicitly.

File: `figures/draft/Fig2_phase_maps_corrected.png`

**Figure S2. High-fidelity chemistry sensitivity.**
The high-fidelity representative set compares low-fidelity proxy outputs with reduced air-chemistry outputs in selected radical-producing, SL-active, over-hot and boundary regimes. The large residual range motivates a residual-correction model and cautions against interpreting the low-fidelity chemical proxies as quantitative yields.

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
Digitized Juretic 2015 flow-rate data are used to test whether the OH/TA response is more consistent with a residence-time-distribution head than with an amplitude-only no-RTD head. The reduced-order head uses a mean residence proxy derived from inverse flow rate and integrates the cumulative unit-rate OH/TA response over a normalized RTD. It gives a monotonic ordering consistent with all same-amplitude flow-rate pairings in the digitized set. This is a proxy validation of the flow head, not a calibrated RTD reconstruction of the Juretic reactor.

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
