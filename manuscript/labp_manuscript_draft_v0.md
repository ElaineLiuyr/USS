# A physics-constrained latent active bubble population model for multi-observable sonochemical activity

Draft status: manuscript skeleton v0. This document converts the current simulation, ablation and literature-check results into a paper structure. Text is not final copy.

## Core Claim

Sonochemical observables are not direct functions of ultrasound frequency and power, nor interchangeable readings of a single activity scalar. They are state-dependent integrals over latent subpopulations of cavitation bubbles with different radius distributions, collapse severities, reaction locations and chemical pathways.

## Highlights

- A latent bubble-population closure explains non-equivalent dosimetry signals.
- Bubble states are constrained by Keller-Miksis single-bubble phase maps.
- LABP predicts observables and radius-state distributions in simulated reactors.
- Ablations reject a single scalar cavitation-activity explanation.
- Literature checks use trends and correlations without fitting experimental data.

## Abstract

Sonochemical activity is commonly inferred from sonoluminescence, sono(chemi)luminescence, radical probes, hydrogen peroxide accumulation and iodide oxidation. These signals are often treated as related cavitation-activity indicators, but they need not represent the same bubble states or reaction locations. This work proposes a simulation-trained, physics-constrained latent active bubble population (LABP) closure for explaining why multiple sonochemical observables can be correlated in some regimes and non-equivalent in others. Keller-Miksis single-bubble simulations over frequency, pressure and ambient radius define soft physical activity states, including low-activity, interfacial-ROS, radical-producing, SL-active and over-hot consuming bubbles. Population-prior virtual reactors then combine idealized uniform, standing-wave and horn near-field acoustic representations with uncertain nuclei distributions, acoustic coupling, shielding, energy-budget and threshold constraints. The LABP model learns a radius- and state-resolved latent population and maps it to SL, OH/TA, H2O2 and KI/I3- observable heads; SCL is retained as a correlation-only external diagnostic. On held-out virtual worlds, the radius-binned LABP closure achieves a mean observable log10 MAE of 0.533 and a radius-state fraction MAE of 0.00149. A single-scalar activity ablation degrades the mean observable log10 MAE to 1.381 and the correlation-structure distance to 0.938, while fixed-distribution, no-shielding, no-energy and threshold-gate ablations isolate distinct mechanistic roles. External checks against Kanthale, RSC 2025 and Juretic data use normalized trends, reported correlations and batch-flow/residence ordering without fitting literature measurements. The results support treating sonochemical dosimetry signals as state-dependent integrals over latent bubble subpopulations rather than as interchangeable readings of one universal activity scalar.

## Keywords

Acoustic cavitation; sonochemistry; latent bubble population; Keller-Miksis; sonoluminescence; dosimetry; reduced-order model.

## Evidence Map

| Claim | Current evidence | Figure / file | Status |
|---|---|---|---|
| Single-bubble physics defines activity regimes | 100k low-fidelity dataset; multi-frequency phase maps; s0-s4 prior | `figures/draft/Fig2_phase_maps_submission_v2.png`, `figures/draft/Fig3_state_partition_submission_v2.png` | submission-readable |
| LABP predicts latent state and observable response in simulated prior worlds | 2160 virtual worlds; LABP v1 test observable log10 MAE 0.634; state-fraction MAE 0.0107 | `results/ablations/labp_closure_v1_summary/summary.md`, `figures/draft/Fig4_radius_binned_latent_population_v2.png` | draft-ready |
| A single scalar activity is insufficient | single-scalar ablation mean log10 MAE 1.381 and correlation distance 0.938 | `figures/draft/Fig6_internal_validation_submission_v2.png` | submission-readable |
| Dynamic radius distribution matters | fixed distribution changes radius-frequency slope from -0.519 to 0.010 | `results/ablations/mechanism_v1/summary.md` | draft-ready |
| Shielding is mechanistically active | no-shielding shifts high attenuation/high pressure observables upward | `results/ablations/mechanism_v1/summary.md` | draft-ready |
| Energy and threshold constraints affect different model aspects | no-energy cap active in 19.17% of virtual worlds; budget-active SL/OH/H2O2 median log10 shifts 0.623/0.623/0.549; threshold gate state-fraction MAE 0.049 | `results/ablations/no_energy/summary.md`, `results/ablations/threshold_constraint/summary.md`, `figures/draft/Fig6_internal_validation_ablation_v3.png` | draft-ready |
| Literature checks support trend and correlation plausibility | Kanthale, Zhu et al. 2025 and Juretic qualitative checks without fitting | `figures/draft/Fig7_external_literature_checks_submission_v2.png`, `results/literature/summary.md` | submission-readable with caveats |
| Reduced-chemistry sensitivity tests chemical-mechanism sensitivity | 1084 reduced air-chemistry points; residual correction shifts OH/H2O2 peak locations in 80% of frequency groups | `docs/work/2026-05-12_high_fidelity_chemistry_v0.md`, `figures/draft/Fig2_phase_maps_corrected.png` | draft-ready as sensitivity/stress test |

## 1. Introduction

### 1.1 Sonochemical activity is not a single scalar

Acoustic cavitation couples processes that occur on very different length and time scales: bubble growth and collapse, gas heating, radical formation, interfacial reaction, acoustic shielding, light emission and transport of oxidants into the liquid phase. Sonochemical activity is therefore commonly monitored through several experimental signals, including sonoluminescence (SL), sono(chemi)luminescence (SCL), terephthalic-acid OH dosimetry, H2O2 accumulation and KI/I3- oxidation. These observables are experimentally convenient, but they are not equivalent measurements of one physical quantity. SL is weighted toward light-emitting hot collapses, SCL depends on luminol chemistry and interfacial reaction, OH/TA probes radicals that escape into the liquid, H2O2 reflects formation and recombination pathways, and KI/I3- is a net oxidation outcome that can be affected by competing reducing species.

This distinction matters when frequency, pressure, power density and reactor geometry are varied. A recent multi-dosimetry study by Zhu et al. examined SL, SCL, KI dosimetry, ROS and H2O2 over a broad range of ultrasound conditions and found correlation patterns that do not collapse onto a universal activity ranking [@zhu2025rscCorrelation]. In particular, signals associated with light emission, chemiluminescence and bulk oxidation can agree in some regimes but diverge in others. Such behavior is difficult to interpret if each observable is treated only as a direct function of operating parameters. It suggests a closure problem: the measured signal is a macroscopic integral over a hidden cavitation population, and different observables may emphasize different parts of that population.

### 1.2 Existing models motivate, but do not close, the latent population

The idea that active bubble populations control macroscopic sonochemical response is well established. Kanthale et al. combined multibubble sonoluminescence, H2O2 production and bubble-dynamics arguments to interpret frequency and power effects [@kanthale2008frequencyPower]. Merouani and co-workers estimated active bubble numbers and active radius ranges in sonochemical reactors [@merouani2015activeBubbles; @merouani2013activeBubbleSize], and Dehane et al. proposed a number-density method for acoustic cavitation bubbles [@dehane2022numberDensity]. These studies make clear that a single-bubble response alone is insufficient for macroscopic prediction. However, active-bubble number or density is usually treated as a scalar or weakly resolved quantity, and it is not designed to explain why SL, SCL, OH, H2O2 and KI can have different correlation structures.

Direct data-driven models provide a complementary route. Recent work has used dimensional inputs, physically derived dimensionless groups and tree-based machine learning to predict sonochemical outputs [@zhu2025catboostPi; @zhu2025dimensionlessRegression]. These approaches are valuable baselines for interpolation and external prediction, but they map operating descriptors directly to observables. They do not introduce an explicit intermediate representation that can be interrogated as a bubble radius distribution, activity-state distribution or state-dependent observable decomposition. As a result, high predictive accuracy alone does not explain whether two dosimetry signals differ because of optics, chemistry, reaction location, radical escape, shielding or the underlying bubble population.

The present work addresses this gap by treating the active bubble population as a latent but physically constrained closure variable. The intended contribution is not to claim the first use of active bubble populations, nor to recover the unique true bubble distribution in an experiment without imaging or acoustic calibration. Instead, the model asks whether a state-resolved latent population, constrained by single-bubble physics and reactor-level priors, can provide an interpretable bridge between single-bubble chemo-dynamics and multiple non-equivalent macroscopic observables.

### 1.3 Present work

We propose a physics-constrained latent active bubble population (LABP) closure:

```text
operating conditions -> acoustic field -> single-bubble response -> latent bubble population -> observables
```

Keller-Miksis single-bubble simulations define phase maps over frequency, pressure amplitude and ambient radius. These maps are used to construct soft physical activity states rather than arbitrary learned labels: low-activity, interfacial-ROS, radical-producing, SL-active and over-hot consuming bubbles. Idealized acoustic fields and nuisance-variable priors then generate simulated reactor worlds with uncertain nuclei distributions, acoustic coupling, shielding, energy-budget limits, threshold gating, spatial weighting and fragmentation/survival behavior. The LABP model is trained only on these simulated prior worlds. Literature data are withheld from training and are used only for external model checking through normalized trends, ordering tests and reported correlation matrices.

The specific contributions are:

1. A multiscale simulation workflow that links idealized acoustic fields, Keller-Miksis single-bubble response maps, reduced-chemistry sensitivity correction and population-prior virtual reactors.
2. A physics-defined state prior over five bubble activity classes, so that latent labels remain tied to collapse severity, interfacial flux, radical generation, light emission and over-hot consumption.
3. A state- and radius-resolved LABP closure that predicts both macroscopic SL/OH/H2O2/KI responses and an interpretable radius-state latent decomposition.
4. A set of mechanism ablations showing that single-scalar activity, fixed radius distributions, no-shielding, no-energy and threshold-gated variants affect distinct aspects of the modeled response.
5. External model checks against Kanthale, RSC 2025 and Juretic data without fitting literature measurements, with SCL retained as a correlation-only diagnostic.

## 2. Methods

### 2.1 Study design

The model was developed as a simulation-trained reduced-order closure rather than as a literature-fitted regression model. Training data were generated from single-bubble simulations and simulated population-prior worlds. Literature measurements were reserved for external model checking after training. The workflow is shown in Fig. 1 and consists of five stages: idealized acoustic fields, single-bubble chemo-dynamics, physics-defined activity states, a latent active bubble population closure and observable-specific heads.

The operating descriptor is denoted by `xi` and includes frequency, imposed pressure amplitude, reactor type and fluid settings. Unknown experimental factors are represented by nuisance variables `u`, including nuclei distribution, acoustic coupling efficiency, attenuation strength, spatial focusing and fragmentation/survival behavior. The inferred latent population should therefore be interpreted as a constrained closure over plausible worlds, not as the uniquely recovered true bubble population.

### 2.2 Acoustic fields and shielding

Three idealized acoustic-field representations were used: a uniform pressure field, a one-dimensional standing-wave field and a semi-empirical horn near-field. The horn representation is not a calibrated simulation of a particular probe; it is used to test whether the closure can represent a low-frequency, spatially concentrated field relevant to OH/TA flow experiments.

The unattenuated field was written as

```math
P_a^0(x;\xi)=P_\mathrm{drive}h_r(x),
```

where `h_r(x)` is the normalized pressure shape for reactor type `r`. Cavitation shielding was represented with a path-integrated mean-field attenuation,

```math
P_a^\mathrm{eff}(x_i)=P_a^0(x_i)\exp[-\lambda_u C_u(x_i)],
```

where `lambda_u` is the attenuation-strength nuisance variable and `C_u(x_i)` is a normalized cumulative density proxy along the path coordinate. `lambda_u` was treated as a bounded sensitivity parameter over the population-prior ensemble, not as a calibrated acoustic absorption coefficient. The effective local pressure `P_a^eff` was passed to the single-bubble response model.

### 2.3 Single-bubble response and activity-state priors

Single-bubble dynamics were computed with a Keller-Miksis-type solver over ambient radius, pressure amplitude, frequency and material parameters. The formal low-fidelity dataset contains 100000 sampled cases, with 99830 valid rows and 170 solver failures. Failures were retained as explicit metadata. The current chemical layer uses low-fidelity smooth proxies for OH, H2O2, SL, interfacial ROS and reducing/consuming channels. These proxies are not claimed to be quantitative chemical yields; they define phase-map structure, activity-state priors and surrogate targets.

The single-bubble response vector is

```math
q_\phi=S_\phi(R_0,P_a^\mathrm{eff},f,\mathbf m),
```

where `S_phi` is the trained surrogate. The current strongest balanced surrogate is a mixture-of-experts MLP with test mean log10 MAE 1.184 and mean `R2_log10` 0.919 on the low-fidelity outputs.

Five activity states were defined from `q_phi`: `s0` low-activity/stable, `s1` interfacial ROS, `s2` radical-producing, `s3` SL-active and `s4` over-hot consuming. Their prior probabilities are softmax-normalized physical scores,

```math
\pi_s^\mathrm{phys}(q_\phi)
=
\frac{\exp[z_s(q_\phi)/\tau_s]}
{\sum_{s'}\exp[z_{s'}(q_\phi)/\tau_s]}.
```

The scores depend on collapse severity, maximum temperature, absorbed energy, SL proxy, interfacial flux, radical proxy and reducing/consumption proxy. Detailed score forms are provided in the Supplementary Information. This design constrains the latent labels with single-bubble physics instead of allowing arbitrary learned state names. Figures 2 and 3 show the resulting phase maps and state partition.

### 2.4 Population-prior worlds and LABP closure

Population-prior worlds were sampled from a family of physically plausible nuisance settings. The radius prior is a mixture of lognormal components centered around multiples of the Minnaert radius,

```math
p_R(R_0|f,u)=
\sum_k a_{k,u}\operatorname{LogNormal}
\left(R_0;\log(b_{k,u}R_\mathrm{res}),\sigma_{k,u}\right).
```

Together with spatial weighting and survival/fragmentation factors, this gives a simulated prior density,

```math
n_u(x_i,R_j|\xi,u)=
N_u\omega_x(x_i|u)p_R(R_j|f,u)
S(R_j,P_a^\mathrm{eff}(x_i),f,u).
```

Strong activity states are additionally regularized by a soft cavitation-threshold gate. The threshold is written as a function of radius and frequency around the Minnaert resonant radius, and the gate selectively suppresses `s2`, `s3` and `s4` before state renormalization when `P_a^\mathrm{eff}<P_\mathrm{th}(R_0,f)`. This threshold is used as an idealized virtual-world constraint, not as a calibrated threshold for a specific reactor.

A spatial smoothness penalty was also implemented for the pointwise latent population density `N_theta(x)=int n_theta(x,R0)dR0`. The penalty is evaluated on graph finite differences of log `N_theta(x)` with reactor-specific weights. Standing-wave fields use a stronger weight, whereas horn near-fields use a weaker weight to preserve the intended near-field localization.

The current population-prior dataset contains 2160 worlds, covering 3 reactor types, 8 frequencies, 6 pressure amplitudes and 15 nuisance worlds per condition.

At the manuscript level, the LABP closure is

```math
n_\theta(x,R_0,s|\xi,u)
=
n_\theta(x,R_0|\xi,u)\pi_\theta(s|x,R_0,\xi,u),
```

with a state correction constrained by the physical prior,

```math
\pi_\theta(s|\cdot)
\propto
\pi_s^\mathrm{phys}(q_\phi)\exp[r_{\theta,s}(\cdot)].
```

The implemented v1 closure is a discretized amortized version of this model. It predicts standardized log observables, integrated state fractions and, for the radius-binned model, a 12-bin by 5-state latent decomposition:

```math
\hat{\tilde{\mathbf y}}=f_\theta(\xi,u),
\quad
\hat{\mathbf f}=\operatorname{softmax}(\ell_{\theta,s}),
\quad
\hat{\mathbf g}_{b,s}=\operatorname{softmax}(\ell_{\theta,b,s}).
```

Figure 4 visualizes held-out radius-state predictions.

### 2.5 Observable heads

The four primary observable heads were SL, OH/TA, H2O2 and KI/I3-. Each head integrates state-weighted single-bubble contributions over the latent population,

```math
\hat Y_m =
C_m\int_\Omega\int
n_\theta(x,R_0|\xi,u)
\sum_s \pi_\theta(s|x,R_0,\xi,u)Q_{m,s}(q_\phi)
\,dR_0dx.
```

In the current discretized implementation, the SL and OH heads are

```math
Y_\mathrm{SL}
=
\sum_iW_i[p_{i,3}\Phi_{\mathrm{SL},i}
+0.65p_{i,4}\Phi_{\mathrm{SL},i}],
```

```math
Y_\mathrm{OH}
=
\sum_iW_i[0.65p_{i,1}+p_{i,2}+0.25p_{i,3}]
\Phi_{\mathrm{OH},i}.
```

The H2O2 head includes an over-hot consumption term, and the KI/I3- head uses a nonnegative net-oxidation proxy. Detailed head equations are provided in the Supplementary Information. SCL was not treated as a quantitative fitted target; it was used only as an external correlation diagnostic because absolute SCL intensity depends on luminol chemistry, pH, optical collection, exposure and interfacial enrichment. Figure 5 shows the observable-state decomposition.

### 2.6 Training losses, baselines and ablations

The closure was trained on standardized log10 observables and latent state fractions. The state-resolved loss was

```math
\mathcal L =
\operatorname{MSE}(\hat{\tilde{\mathbf y}},\tilde{\mathbf y})
+\lambda_sD_\mathrm{KL}(\mathbf f\|\hat{\mathbf f})
+\lambda_{sr}D_\mathrm{KL}(\hat{\mathbf f}\|\mathbf f)
+\lambda_rD_\mathrm{KL}(\mathbf g\|\hat{\mathbf g})
+\lambda_{rr}D_\mathrm{KL}(\hat{\mathbf g}\|\mathbf g).
```

Radius-state terms were used only for the radius-binned closure. The no-states direct MLP and single-scalar activity ablations remove the latent-fraction terms. Mechanism ablations were generated by disabling mean-field shielding, fixing the radius distribution independently of frequency, pressure and reactor type, or disabling the idealized energy-budget cap.

Simulation metrics included log10 MAE/RMSE, `R2_log10`, state-fraction MAE, radius-state MAE and correlation-matrix distance. Figure 6 summarizes the internal validation and ablations.

### 2.7 External model checking

External literature data were not used for fitting. Kanthale 2008 was used for normalized SL and H2O2 trend checks, RSC 2025 for multi-observable correlation-matrix checking, and Juretic 2015 for OH/TA batch-flow and flow-rate/residence proxy orderings. Metrics included Spearman correlation, normalized RMSE, one-point calibration diagnostics, correlation-matrix distance and ordering accuracy. Figure 7 shows the literature checks.

## 3. Results

### 3.1 Single-bubble phase maps define distinct activity regions

The multi-frequency phase maps show that thermal, radical, SL and over-hot response features occupy different regions in radius-pressure-frequency space. The low-fidelity dataset includes all five dominant activity states: 64262 `s0`, 15471 `s1`, 1106 `s2`, 18977 `s3` and 14 `s4` dominant cases in the valid formal 100k dataset. The small number of `s4` cases is expected because the over-hot condition is restricted to extreme high-temperature cases; no `s4` dominant case occurs below 5000 K.

Figure callout: Fig. 2 and Fig. 3.

### 3.2 LABP predicts latent radius-state populations

The radius-binned LABP closure predicts the latent radius-state decomposition on held-out virtual worlds. The test radius-state MAE is 0.00149, indicating that the closure can match the simulated prior-world latent decomposition without directly observing literature experiments.

Figure callout: Fig. 4.

### 3.3 Different observables are dominated by different state mixtures

Observable decomposition shows that SL, OH, H2O2 and KI draw on different state contributions. This supports the central hypothesis that a single activity scalar is an insufficient representation of sonochemical response. SCL is shown separately as a correlation diagnostic rather than a calibrated output.

Figure callout: Fig. 5.

### 3.4 Internal validation and ablations

Figure 6 summarizes the internal validation tests used to separate predictive accuracy from mechanistic interpretability. On the held-out closure v1 test split, the state-resolved LABP gives a mean observable log10 MAE of 0.634 and a correlation-matrix distance of 0.094. The radius-binned LABP variant improves the observable log10 MAE to 0.533 while also predicting the 12-bin by 5-state radius-state decomposition. Its integrated state-fraction MAE is 0.0074 and its radius-state MAE is 0.00149, indicating that the closure can match the simulated latent decomposition as well as the macroscopic outputs.

A no-states direct MLP gives a similar observable log10 MAE of 0.648 and a similar correlation distance of 0.101. This result is important because it shows that direct prediction error alone is not enough to justify LABP. The direct MLP is a useful predictive baseline, but it has no state or radius-state decomposition and therefore cannot explain which hidden bubble subpopulations contribute to each observable. The best tree/Pi-like baseline gives a larger observable log10 MAE of 0.707 and no latent decomposition. A representative single-bubble baseline, based on a Minnaert-radius response at the maximum effective pressure with one train-split scale correction per observable, performs poorly in magnitude prediction with mean log10 MAE 3.660. This failure supports the need for population integration rather than a single representative radius.

The single-scalar activity ablation is the strongest test of the central hypothesis. It compresses the response through a one-dimensional activity bottleneck and then predicts the observables from that scalar. This variant degrades to mean observable log10 MAE 1.381 and correlation-matrix distance 0.938. The loss of correlation structure is much larger than for LABP, direct MLP or the tree baseline, supporting the claim that SL, OH, H2O2 and KI cannot be represented as simple monotonic readings of one universal cavitation activity scalar.

Mechanism ablations support the need for dynamic population structure and acoustic feedback. Removing shielding produces a mean paired observable log10 MAE of 1.178 relative to the full virtual-world generator. In the high-attenuation/high-pressure subset, the no-shielding shift is systematically positive, with median shifts of approximately 0.29 for SL, 0.26 for OH, 0.26 for H2O2 and 0.24 for KI. This behavior is consistent with shielding acting as a limiting mechanism in dense or strongly driven virtual populations, rather than as a decorative parameter.

Fixing the bubble-radius distribution independently of frequency, pressure and reactor type gives a mean paired observable log10 MAE of 0.711 relative to the full generator. More importantly, it changes the median radius-frequency slope from -0.519 in the full model to 0.010, effectively removing the expected frequency-dependent redistribution of active radii. The fixed-distribution ablation also has a larger state-fraction MAE than no-shielding (0.070 versus 0.025) and a larger radius-state fraction MAE (0.0177 versus 0.00239). This identifies dynamic radius redistribution as a mechanism-bearing part of the closure.

The energy-budget ablation has a different role. In the paired virtual worlds, the energy cap is active in 19.17% of cases. Disabling it increases budget-active observables, with median log10 shifts of 0.623 for SL, 0.623 for OH, 0.549 for H2O2 and 0.054 for KI. However, the state-fraction MAE is 4.94e-18 and the radius-state MAE is 4.23e-19 because the v1 energy cap scales the whole population density uniformly. Thus the energy budget should be interpreted as a magnitude-control constraint in this version of the model, not as a mechanism that changes state composition or as a calibrated acoustic power balance for a specific reactor.

The formal threshold constraint plays the complementary role. A Minnaert-aware soft gate applied to `s2`, `s3` and `s4` gives a paired state-fraction MAE of 0.049 and a radius-state fraction MAE of 0.0041 relative to the no-threshold prior worlds. The global fractions of `s2_radical_producing`, `s3_sl_active` and `s4_over_hot_consuming` decrease by 0.063, 0.050 and 0.0006, respectively, with mass redistributed mainly to low-activity and interfacial-ROS states after renormalization. On threshold-active rows, the median log10 shifts are -0.449 for SL, -0.102 for OH, -0.022 for H2O2 and -0.004 for KI. Unlike the energy cap, the threshold constraint therefore acts primarily on latent state composition rather than as a uniform magnitude scaler.

Taken together, these internal tests support a specific interpretation of LABP. Direct ML baselines can approximate observables in the simulated world but do not provide the mechanistic intermediate layer. A single scalar activity bottleneck loses multi-observable structure. A single representative bubble cannot reproduce population-level magnitude variation. Shielding, radius redistribution, energy-budget scaling and threshold gating each affect different aspects of the virtual-world response. The state-resolved LABP therefore adds value primarily by coupling observable prediction to an interpretable latent decomposition, rather than by merely increasing predictive model complexity.

Figure callout: Fig. 6.

### 3.5 Literature model checking

Kanthale 2008: normalized trend checks give global Spearman correlations of 0.963 for SL and 0.898 for H2O2 under the current idealized pressure mapping.

RSC 2025: the reported multi-observable correlation matrix is compared with model-derived proxies. The selected `population_fraction_v2` SCL proxy gives Spearman pair MAE 0.183 and matrix Frobenius distance 0.962. The old flux-like SCL proxy over-couples SCL to bulk oxidant observables, which supports treating SCL as a separate interfacial/correlation diagnostic.

Juretic 2015: Fig. 9 digitization shows batch 2-HTA/OH exceeds continuous flow in 4/4 comparable energy-density bins. Fig. 6 digitization gives flow rate vs OH Spearman -0.916, residence proxy `1 / flow_rate` vs OH Spearman 0.916, and formal reduced-order RTD-head score vs OH Spearman 0.960; lower-flow/higher-residence points exceed higher-flow points in 24/24 same-amplitude comparisons.

Figure callout: Fig. 7 and supplementary Juretic flow-rate proxy figure.

## 4. Discussion

### 4.1 Why maximum SL need not imply maximum H2O2 or KI

The state-resolved decomposition separates hot collapse/light-emitting states from radical-producing and net-oxidation states. Over-hot bubbles may contribute to light emission while reducing net oxidant accumulation through consumption pathways. This is consistent with theoretical discussions that oxidant yield can have an optimum rather than monotonically increasing with collapse temperature [@yasui2021mbslTheory].

### 4.2 Why SCL is not treated as a strong quantitative target

SCL depends on luminol chemistry, interfacial enrichment, pH, exposure, optical collection and image analysis. The RSC 2025 correlation mismatch motivates using SCL as a correlation-only external diagnostic rather than a calibrated training head in the first version of the model.

### 4.3 What the LABP closure does and does not identify

The inferred latent population should not be interpreted as the uniquely recovered true bubble distribution. It is a physically constrained closure consistent with single-bubble chemo-dynamics, population-prior ensembles, shielding, state priors and multi-observable constraints.

## 5. Limitations

- The reduced air-chemistry residual correction is used as a mechanism-sensitivity and stress-test layer; it is not a calibrated absolute-yield chemistry model.
- The acoustic fields are idealized; the horn near-field map is not a calibrated probe simulation.
- Literature validation is limited to trends, correlations and orderings because true pressure amplitude, nuclei distribution, optical calibration and gas saturation are usually unavailable.
- The inferred latent population is not a direct experimental reconstruction.
- SCL is not modeled as an absolute quantitative signal.
- Radius OOD surrogate behavior remains weaker than frequency OOD behavior.

## 6. Conclusions v0

This work supports a reduced-order closure view of sonochemical activity: macroscopic dosimetry signals are state-dependent integrals over hidden bubble subpopulations. A physics-defined, state-resolved LABP model explains why SL, OH, H2O2, KI and SCL cannot be reduced to one universal activity scalar. The current simulation-only training and literature-only checking protocol provides a defensible first manuscript, with calibrated chemistry, acoustic measurements and targeted experiments as the main next steps.

## Current Writing Gaps

- Tighten the reduced-chemistry residual-correction wording so it is clearly presented as sensitivity analysis rather than calibrated absolute chemistry.
- Convert the expanded internal validation text into final journal style after figure layout is frozen.
- Polish journal-ready captions in `manuscript/figure_captions_v0.md` after figure layout is finalized.
- Replace approximate digitization caveats with final WebPlotDigitizer exports if higher precision is required.
- Polish `manuscript/supplementary_information_draft_v0.md` and add supplementary table captions.
