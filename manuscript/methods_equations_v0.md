# Methods Equations v0

This note records the formal equations corresponding to the current LABP v1 implementation. It separates the continuous manuscript formulation from the current discretized reduced-order implementation.

## 1. Notation

| Symbol | Meaning |
|---|---|
| `xi` | observed operating descriptors: frequency, pressure, reactor type, fluid settings |
| `u` | nuisance variables: nuclei mode, number density, acoustic coupling, attenuation, spatial focus, fragmentation |
| `x` | reactor spatial coordinate or quadrature point |
| `R0` | ambient bubble radius |
| `s` | latent activity state in `{s0, s1, s2, s3, s4}` |
| `q_phi` | single-bubble response vector from the surrogate |
| `n_theta` | latent active bubble population closure |
| `Y_m` | macroscopic observable for head `m` |

## 2. Acoustic Field and Mean-Field Shielding

The idealized unattenuated acoustic field is written as

```math
P_a^0(x; \xi) = P_\mathrm{drive} h_r(x),
```

where `h_r(x)` is the normalized pressure shape for the reactor type: uniform, standing wave or horn near-field.

The current shielding model applies a normalized path-integrated attenuation:

```math
P_a^\mathrm{eff}(x_i)
=
P_a^0(x_i)
\exp[-\lambda_u C_u(x_i)],
```

with

```math
C_u(x_i)
=
\frac{
\sum_{j:\ell_j \le \ell_i} \rho_u^\mathrm{proxy}(x_j) w_j
}{
\max_i \sum_{j:\ell_j \le \ell_i} \rho_u^\mathrm{proxy}(x_j) w_j
}.
```

Here `lambda_u` is the attenuation-strength nuisance variable, `ell_i` is the path coordinate, `w_j` is the spatial quadrature weight and `rho_u^proxy` is a cheap local density proxy computed from the population prior before attenuation. `lambda_u` is used as a bounded sensitivity parameter and is not interpreted as a calibrated reactor attenuation coefficient.

The spatial smoothness diagnostic is applied to the pointwise latent density

```math
N_\theta(x_i)=\int n_\theta(x_i,R_0)\,dR_0.
```

For graph edges `e=(i,j)`, the penalty is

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

The reactor weight `lambda_r` is set higher for standing-wave fields and lower for horn near-fields, where strong spatial gradients are expected.

## 3. Population-Prior Worlds

The Minnaert radius proxy is

```math
R_\mathrm{res}(f)
=
\frac{1}{2\pi f}
\left(
\frac{3\gamma P_0}{\rho}
\right)^{1/2}.
```

For each nuisance world, the radius prior is a mixture of lognormal components centered around multiples of `R_res`:

```math
p_R(R_0 \mid f,u)
=
\sum_{k=1}^{K_u}
a_{k,u}
\operatorname{LogNormal}
\left(
R_0;
\log(b_{k,u}R_\mathrm{res}),
\sigma_{k,u}
\right).
```

The spatial preference is

```math
\omega_x(x_i \mid u)
=
\frac{0.2 + h_r(x_i)^{\kappa_u}}
{\sum_j [0.2 + h_r(x_j)^{\kappa_u}] w_j}.
```

The survival/fragmentation factor is

```math
S(R_0,P_a^\mathrm{eff},f,u)
=
\operatorname{clip}
\left[
(0.15 + 0.85 A)
(1 - \chi_u H L),
0.03,
1
\right],
```

where

```math
A = \sigma\left(\frac{P_a^\mathrm{eff}-120000}{80000}\right),
\quad
H = \sigma\left(\frac{P_a^\mathrm{eff}-650000}{120000}\right),
\quad
L = \sigma\left(\frac{R_0/R_\mathrm{res}-1.8}{0.4}\right).
```

The current population-prior density is then

```math
n_u(x_i,R_j \mid \xi,u)
=
N_u
\omega_x(x_i \mid u)
p_R(R_j \mid f,u)
S(R_j,P_a^\mathrm{eff}(x_i),f,u).
```

This density is used to generate simulated prior worlds. It is not claimed to be the true population in a real reactor.

The formal threshold diagnostic applies a soft gate to strong states using

```math
P_\mathrm{th}(R_0,f)
=
P_{\mathrm{th},0}
\left[
1+a_\mathrm{th}
\left|\log\left(\frac{R_0}{R_\mathrm{res}}\right)\right|^2
\right],
```

```math
g_\mathrm{th}(R_0,x,f)
=
g_\mathrm{min}
+
(1-g_\mathrm{min})
\sigma\left(
\frac{P_a^\mathrm{eff}(x)-P_\mathrm{th}(R_0,f)}
{\Delta P_\mathrm{th}}
\right).
```

For `s in {s2,s3,s4}`, `pi_s` is multiplied by `g_th` and the five-state vector is renormalized. The v1 diagnostic uses `P_th,0=150 kPa`, `a_th=0.35`, `g_min=0.02` and `Delta P_th=45 kPa`.

## 4. Single-Bubble Response

The single-bubble simulator or surrogate maps local conditions to

```math
q_\phi
=
S_\phi(R_0,P_a^\mathrm{eff},f,\mathbf m)
=
[
R_\mathrm{max}/R_0,
T_\mathrm{max},
E_\mathrm{abs},
\Phi_\mathrm{OH},
\Phi_{\mathrm{H2O2}},
\Phi_\mathrm{SL},
\Phi_\mathrm{interface},
\Phi_\mathrm{red},
\Phi_\mathrm{consume},
\Phi_\mathrm{collapse}
].
```

The current chemical terms are low-fidelity proxy features used for state definition, observable heads and surrogate training.

## 5. Physics-Defined Activity-State Prior

The activity states are:

```text
s0: low activity / stable
s1: interfacial ROS
s2: radical producing
s3: SL-active
s4: over-hot consuming
```

The prior is a softmax over physically defined scores:

```math
\pi^\mathrm{phys}_s(q_\phi)
=
\frac{
\exp[z_s(q_\phi)/\tau_s]
}{
\sum_{s'}\exp[z_{s'}(q_\phi)/\tau_s]
}.
```

The current implementation uses `tau_s = 0.75`.

Define bounded features:

```math
A_T = \operatorname{clip}(T_\mathrm{max}/5000,0,1),
```

```math
A_R =
\operatorname{clip}
\left[
\frac{\log(1+\max(R_\mathrm{max}/R_0-1,0))}
{\log(1+8)},
0,1
\right],
```

```math
A_E = \operatorname{clip}[\log(1+E_\mathrm{abs}/10^{-8}),0,1],
```

```math
A_C = \operatorname{clip}[\log(1+\Phi_\mathrm{collapse}/10^{-5}),0,1],
```

and the over-hot gate

```math
G_H = \sigma[(T_\mathrm{max}-5000)/500].
```

Let `L_rad`, `L_int`, `L_SL` and `L_red` be percentile-scaled ranks of the log proxy strengths for radical, interfacial, SL and reducing/consuming channels. The current score forms are:

```math
z_0 =
2.0(1-A_R)
+1.4(1-A_T)
+1.0(1-A_E)
+1.0(1-A_\mathrm{chem})
-2.0F,
```

```math
z_1 =
1.8L_\mathrm{int}
+0.8A_R
+0.4(1-L_\mathrm{SL})
+0.3(1-G_H)
-1.5F,
```

```math
z_2 =
2.0L_\mathrm{rad}
+0.6A_T
+0.4A_C
+0.5(1-L_\mathrm{red})
+0.5(1-G_H)
-1.5F,
```

```math
z_3 =
2.2L_\mathrm{SL}
+0.9A_T
+0.7A_C
+0.2A_R
-1.2F,
```

```math
z_4 =
2.2G_H
+1.8L_\mathrm{red}G_H
+0.8A_TG_H
+0.4A_CG_H
+2.0G_H
-1.3(1-G_H)
-1.2F.
```

Here `F` is the solver-failure flag or risk indicator. These equations define state priors; they do not prove that the states are directly observed experimentally.

## 6. LABP Closure

The manuscript-level continuous closure is

```math
n_\theta(x,R_0,s \mid \xi,u)
=
n_\theta(x,R_0 \mid \xi,u)
\pi_\theta(s \mid x,R_0,\xi,u),
```

with

```math
\pi_\theta(s \mid x,R_0,\xi,u)
\propto
\pi^\mathrm{phys}_s(q_\phi)
\exp[r_{\theta,s}(x,R_0,\xi,u)].
```

The current reduced-order implementation uses an amortized MLP over reactor/world descriptors. It predicts standardized log observables and logits for integrated latent fractions:

```math
\hat{\tilde{\mathbf y}} = f_\theta(\xi,u),
\quad
\hat{\mathbf f}_s = \operatorname{softmax}(\ell_{\theta,s}),
```

and, for the radius-binned model,

```math
\hat{\mathbf g}_{b,s}
=
\operatorname{softmax}(\ell_{\theta,b,s}),
\quad
b=1,\ldots,B,\ s=0,\ldots,4.
```

Thus the current model is a discretized reduced-order closure over simulated prior worlds, not yet the full continuous `x-R0-s` neural density.

## 7. Observable Heads

For each quadrature cell `i = (x,R0)`, define the damped population weight

```math
W_i
=
n_i \Delta R_i w_i
(1-0.5r_i),
```

where `r_i` is the failure-risk proxy clipped to `[0,1]`. The current virtual observable heads are:

```math
Y_\mathrm{SL}
=
\sum_i
W_i
\left[
p_{i,3}\Phi_{\mathrm{SL},i}
+0.65p_{i,4}\Phi_{\mathrm{SL},i}
\right],
```

```math
Y_\mathrm{OH}
=
\sum_i
W_i
\left[
0.65p_{i,1}
+p_{i,2}
+0.25p_{i,3}
\right]
\Phi_{\mathrm{OH},i},
```

```math
H_i =
\Phi_{\mathrm{H2O2},i}
+0.15\Phi_{\mathrm{H2O2,recomb},i},
```

```math
Y_\mathrm{H2O2}
=
\sum_i
\max
\left\{
W_i(p_{i,1}+p_{i,2}+0.25p_{i,3})H_i
-
0.25W_ip_{i,4}\Phi_{\mathrm{consume},i},
0
\right\},
```

and

```math
\Phi_{\mathrm{KI},i}
=
\max
\left[
\Phi_{\mathrm{OH},i}
+\Phi_{\mathrm{H2O2},i}
-0.35\Phi_{\mathrm{red},i},
0
\right],
```

```math
Y_\mathrm{KI}
=
\sum_i
W_i(p_{i,1}+p_{i,2}+0.20p_{i,3})
\Phi_{\mathrm{KI},i}.
```

SCL is not a fitted quantitative head in the current manuscript. It is represented only through pre-specified correlation-only proxies derived from interfacial state and radius information.

## 8. Training Loss

Let `tilde y` be standardized log10 observables. The state-resolved closure loss is

```math
\mathcal L
=
\operatorname{MSE}(\hat{\tilde{\mathbf y}},\tilde{\mathbf y})
+\lambda_s
D_\mathrm{KL}
(\mathbf f \| \hat{\mathbf f})
+\lambda_{sr}
D_\mathrm{KL}
(\hat{\mathbf f} \| \mathbf f)
+\lambda_r
D_\mathrm{KL}
(\mathbf g \| \hat{\mathbf g})
+\lambda_{rr}
D_\mathrm{KL}
(\hat{\mathbf g} \| \mathbf g).
```

The radius terms are used only for the radius-binned closure. The no-states and single-scalar ablations remove the latent-fraction terms.

## 9. Validation Metrics

For simulation targets, log-space errors are reported:

```math
\operatorname{logMAE}
=
\frac{1}{N}
\sum_i
\left|
\log_{10}(\hat y_i+\epsilon)
-
\log_{10}(y_i+\epsilon)
\right|.
```

Correlation-structure distance is

```math
D_\mathrm{corr}
=
\left\|
\operatorname{Corr}(\hat{\mathbf Y})
-
\operatorname{Corr}(\mathbf Y)
\right\|_F.
```

For literature checks, one-point calibration uses

```math
a_m =
\frac{Y^\mathrm{exp}_{m,1}}
{\hat Y^\mathrm{model}_{m,1}},
\quad
\hat Y^\mathrm{cal}_{m,j}=a_m\hat Y^\mathrm{model}_{m,j}.
```

These literature metrics are external model-checking diagnostics and are not used for training.
