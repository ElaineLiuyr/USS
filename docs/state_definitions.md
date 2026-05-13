# Physics-Defined Bubble Activity States

The LABP model uses five activity states, but these states are not free neural-network labels. They are soft physics priors derived from single-bubble chemo-dynamic features `q_phi`.

For one bubble trajectory, the low-fidelity feature vector is:

```text
q_phi = [
  Rmax_over_R0,
  Rmin_over_R0,
  Tmax_K,
  E_abs_proxy_J,
  Phi_OH_low,
  Phi_H2O2_low,
  Phi_SL_low,
  Phi_interface_low,
  Phi_red_low,
  Phi_consume_low,
  Phi_collapse_work_low,
  failure
]
```

The physical state prior is:

```text
pi_phys(s | q_phi) = softmax(score_s(q_phi) / tau)
```

where `tau` controls softness. The LABP model may later apply a constrained residual:

```text
pi_theta(s | q_phi, xi, u) proportional to pi_phys(s | q_phi) exp(r_theta,s)
```

and is penalized by `D_KL(pi_theta || pi_phys)`.

## s0: Low-Activity / Stable

Definition: bubbles with weak expansion, low temperature rise and low absorbed-energy proxy.

Main indicators:

* low `Rmax_over_R0`;
* low `Tmax_K`;
* low `E_abs_proxy_J`;
* low collapse work;
* no strong OH, H2O2, SL or red/consume proxy.

Role in observables: background population; weak direct sonochemical contribution.

## s1: Interfacial ROS

Definition: bubbles with relatively strong surface/interface activity but without the strongest hot-collapse signature.

Main indicators:

* high `Phi_interface_low`;
* moderate expansion or oscillation;
* lower relative `Phi_SL_low`;
* OH escape can be nonzero but is not necessarily maximal.

Role in observables: SCL correlation check and part of bulk OH contribution.

## s2: Radical-Producing

Definition: bubbles in the productive OH/H2O2 window.

Main indicators:

* high `Phi_OH_low`;
* high `Phi_H2O2_low`;
* moderate-to-high `Tmax_K`;
* not dominated by the over-hot reducing/consume proxy.

Role in observables: main contribution to OH/TA, H2O2 and KI net oxidation.

## s3: SL-Active

Definition: high-collapse-severity bubbles with strong sonoluminescence proxy.

Main indicators:

* high `Phi_SL_low`;
* high `Tmax_K`;
* high collapse work or wall velocity;
* may also produce radicals, but light emission is the dominant marker.

Role in observables: main contribution to SL; can also contribute to ROS depending on chemistry.

## s4: Over-Hot Consuming

Definition: bubbles whose collapse conditions are hot enough that oxidant destruction, reducing species or NOx-related pathways may reduce net oxidant yield.

Main indicators:

* high `Tmax_K`;
* high `Phi_red_low` or `Phi_consume_low`;
* strong collapse work;
* radical production may be high locally but net OH/H2O2 contribution is penalized.

Role in observables: can contribute to SL while depressing net OH/H2O2/KI response.

## Implementation Notes

The current implementation is in `src/models/state_prior.py`. It uses transparent feature scores rather than learned clustering. The over-hot prior uses a calibrated low-fidelity setting (`T_mid = 5000 K`, `T_width = 500 K`, `s4_boost = 2.0`) selected from `results/states/state_sensitivity_overhot_focused_v2/`; this produces only a small number of high-temperature `s4` cases and no low-temperature `s4` cases in the preview datasets. These thresholds remain provisional until reduced-chemistry residual correction is available.

The state labels are interpretable closure variables, not claims of uniquely recovered true bubble populations.
