# Idealized Acoustic Field and Shielding Specification

This document records the exact acoustic-field and shielding definitions used by the virtual LABP prior worlds. The purpose is reproducibility and claim control. These fields are idealized reactor representations used to train and test a reduced-order closure; they are not calibrated acoustic simulations of a specific probe, vessel or transducer.

## Code and Configs

- Field implementation: `src/acoustics/fields.py`
- Population generator: `scripts/run_population_prior_smoke.py`
- Population prior configs: `configs/population_prior_v1_2k.yaml`, `configs/population_prior_v2_corrected.yaml`
- Shielding diagnostics: `scripts/analyze_shielding_sanity.py`, `scripts/analyze_attenuation_sensitivity.py`
- Spatial smoothness diagnostic: `scripts/analyze_spatial_smoothness_constraint.py`
- Energy-budget proxy: `src/constraints/energy.py`

## Nominal Pressure and Units

The config variable `pressure_Pa` is the nominal drive-pressure amplitude in Pa. In v1/v2 population-prior worlds, the grid is

```text
P_drive = [0.12, 0.20, 0.35, 0.50, 0.65, 0.80] MPa.
```

Each sampled nuisance world has an acoustic coupling factor

```text
eta_ac in [0.20, 0.90].
```

The unattenuated local pressure amplitude is

```math
P_a^0(x_i;\xi,u)=\eta_u P_\mathrm{drive} h_r(x_i),
```

where `h_r` is a dimensionless shape function normalized to `max_i h_r(x_i)=1`.

## Spatial Grids

The default v1/v2 virtual worlds use

```text
points_per_reactor = 24
height_m = 0.06
radius_m = 0.025
horn_lz_m = 0.018
horn_lr_m = 0.010
```

Each grid point carries:

- `point_id`: integer index;
- `x_norm`: normalized axial coordinate;
- `z_m`: axial coordinate in m;
- `r_m`: radial coordinate in m;
- `path_coordinate`: shielding path coordinate, normalized from inlet/tip side to far side;
- `pressure_shape`: normalized `h_r`;
- `space_weight`: quadrature weight normalized to sum to one.

### Uniform Reactor

The uniform field uses midpoint axial samples:

```math
x_i=\frac{i+1/2}{N_x},\quad
z_i=x_i H,\quad
h_r(x_i)=1,\quad
w_i=\frac{1}{N_x}.
```

The radius coordinate is set to zero because the field is one-dimensional in this idealized case.

### Standing-Wave Reactor

The standing-wave field uses the same one-dimensional axial grid and

```math
h_r(x_i)=
\frac{0.15+0.85|\sin(\pi x_i)|}
{\max_j[0.15+0.85|\sin(\pi x_j)|]},
\quad
w_i=\frac{1}{N_x}.
```

The `0.15` floor avoids exact pressure nodes in the reduced-order grid. This field is an idealized shape used to expose the closure to spatial pressure heterogeneity; it is not a Helmholtz solution for a specific reactor.

### Horn Near-Field Reactor

The horn field uses a two-dimensional cylindrical quadrature grid. The number of radial bins is

```math
N_r=\max\{4,\mathrm{round}[\sqrt{N/2}]\},
```

and the number of axial bins is

```math
N_z=\max\{4,\lceil N/N_r\rceil\}.
```

At annular-cell centers `(r_i,z_i)`,

```math
h_r(r_i,z_i)=
\frac{\exp(-z_i/l_z)\exp[-r_i^2/(2l_r^2)]}
{\max_j \exp(-z_j/l_z)\exp[-r_j^2/(2l_r^2)]}.
```

The space weight is proportional to the annular volume element,

```math
w_i \propto \pi(r_{i,+}^2-r_{i,-}^2)\Delta z_i,
\quad
\sum_i w_i=1.
```

The horn field is an idealized near-field representation. It should not be described as a calibrated model of a 20 kHz probe or any particular reactor geometry.

## Mean-Field Shielding

Before attenuation, a pointwise density proxy is computed from the same nuisance population family used by the virtual world. For dynamic distributions it combines the radius prior, activation/survival probability and spatial preference. For fixed-distribution ablations it is constant.

The attenuation model is

```math
P_a^\mathrm{eff}(x_i)=
P_a^0(x_i)\exp[-\lambda_u C_u(x_i)].
```

The cumulative shielding coordinate is

```math
C_u(x_i)=
\frac{\sum_{j:\ell_j\le \ell_i}\rho_u^\mathrm{proxy}(x_j)w_j}
{\max_k\sum_{j:\ell_j\le \ell_k}\rho_u^\mathrm{proxy}(x_j)w_j}.
```

Here `ell_i = path_coordinate_i`, `w_i = space_weight_i`, and `rho_u^proxy` is normalized to a maximum of one before accumulation in the implementation. Therefore

```math
0 \le C_u(x_i) \le 1.
```

The v1/v2 nuisance range is

```text
lambda_u = attenuation_strength in [0.0, 1.5].
```

`lambda_u` is dimensionless in this reduced-order closure. It is a bounded sensitivity/nuisance parameter, not a calibrated absorption coefficient in Np/m.

The no-shielding ablation sets `lambda_u=0` or bypasses attenuation, so `P_a^eff=P_a^0`.

## Population Spatial Preference

The spatial density preference used in the population prior is

```math
\omega_x(x_i|u)=
\frac{0.2+h_r(x_i)^{\kappa_u}}
{\sum_j[0.2+h_r(x_j)^{\kappa_u}]w_j},
```

with

```text
kappa_u = spatial_focus in [0.0, 2.5].
```

The `0.2` background floor prevents all nuclei from collapsing into the pressure maximum.

## Energy-Budget Proxy

The absorbed-energy proxy uses the same population weights as the observable heads:

```math
E_{\mathrm{abs},u}^{\mathrm{uncapped}}
=
\sum_{i,j}
n_u(x_i,R_j)\Delta R_j w_i
\left(1-\frac{1}{2}r_{\mathrm{fail},ij}\right)
E_{\mathrm{abs},ij}^{\mathrm{SB}} .
```

The available-energy proxy is

```math
E_{\mathrm{avail},u}
=
\alpha_E
\frac{(\eta_u P_\mathrm{drive})^2}{2\rho c}
A_t\tau .
```

In v1 diagnostic configs:

```text
alpha_E = 0.02
tau = 1 s
rho = 997 kg/m3
c = 1480 m/s
A_t = pi * radius_m^2 unless transducer_area_m2 is specified
```

If `E_abs_uncapped > E_avail`, the whole population is scaled by

```math
s_E=\min\left(1,\frac{E_\mathrm{avail}}
{E_\mathrm{abs}^{\mathrm{uncapped}}}\right).
```

This is an idealized virtual-world constraint. It should not be interpreted as a calibrated acoustic power balance.

## Claim Boundaries

- The fields define simulation prior worlds, not measured pressure maps.
- `eta_ac`, `lambda_u`, `kappa_u`, number density and fragmentation strength are nuisance variables sampled over bounded ranges.
- The horn field is semi-empirical and intentionally uncalibrated.
- Literature checks that map reported power to virtual pressure must be described as qualitative model checks, not acoustic calibration.
- Reactor-specific prediction would require hydrophone or calorimetric calibration, boundary conditions, gas/nuclei characterization and, ideally, higher-fidelity acoustic simulation or measurements.
