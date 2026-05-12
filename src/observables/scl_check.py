"""SCL proxy used only for external correlation checks.

The first manuscript version does not treat SCL as a calibrated quantitative
head. This proxy summarizes interfacial-ROS state contributions so that RSC
2025 correlation structure can be checked without fitting SCL intensity.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


SCL_PROXY_STATE = "s1_interfacial_ros"
KEYS = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
DEFAULT_SCL_PROXY_VARIANT = "population_fraction_v2"


def derive_scl_proxy_from_state_decomposition(
    states: pd.DataFrame,
    macro: pd.DataFrame | None = None,
    radius: pd.DataFrame | None = None,
    variant: str = DEFAULT_SCL_PROXY_VARIANT,
) -> pd.DataFrame:
    """Return one SCL proxy value per virtual world row.

    This compatibility wrapper returns a single selected variant in a column
    named ``Y_SCL_proxy``. Use :func:`derive_scl_proxy_variants` when the
    comparison needs all diagnostic variants.
    """
    variants = derive_scl_proxy_variants(states=states, macro=macro, radius=radius)
    if variant not in variants.columns:
        available = [col for col in variants.columns if col not in KEYS]
        raise ValueError(f"Unknown SCL proxy variant {variant!r}; available variants: {available}")
    out = variants[KEYS + [variant]].copy()
    out = out.rename(columns={variant: "Y_SCL_proxy"})
    return out


def derive_scl_proxy_variants(
    states: pd.DataFrame,
    macro: pd.DataFrame | None = None,
    radius: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Return several pre-specified SCL proxies for sensitivity checks.

    Variants are diagnostic and not calibrated to SCL intensity:

    - ``flux_v1``: previous proxy, s1 OH + H2O2 contribution.
    - ``surface_window_v2``: s1 radius-binned surface area weighted by a
      moderate-pressure optical/chemistry window.
    - ``surface_saturating_v2``: s1 surface area with pressure activation and
      attenuation/fragmentation damping.
    - ``population_fraction_v2``: relative s1 population fraction.
    - ``surface_fraction_v2``: relative s1 surface-area fraction.
    - ``interface_contrast_v2``: interfacial flux normalized by bulk oxidant
      production, representing correlation-level SCL visibility rather than an
      absolute chemical yield.
    """
    required = {
        *KEYS,
        "state",
        "OH_contribution_proxy",
        "H2O2_contribution_proxy",
        "population_contribution",
    }
    missing = sorted(required.difference(states.columns))
    if missing:
        raise ValueError(f"state decomposition is missing columns: {missing}")

    s1 = states.loc[
        states["state"] == SCL_PROXY_STATE,
        KEYS + ["population_contribution", "OH_contribution_proxy", "H2O2_contribution_proxy"],
    ].copy()
    s1["flux_v1"] = s1["OH_contribution_proxy"].clip(lower=0.0) + s1["H2O2_contribution_proxy"].clip(lower=0.0)
    s1 = s1.rename(columns={"population_contribution": "s1_population"})
    out = s1[KEYS + ["flux_v1", "s1_population"]].copy()

    if radius is not None:
        out = out.merge(_surface_area_by_world(radius), on=KEYS, how="left")
    else:
        out["surface_area_s1"] = np.nan
        out["inverse_radius_s1"] = np.nan

    if macro is not None:
        macro_cols = [
            *KEYS,
            "Y_OH",
            "Y_H2O2",
            "Y_KI",
            "active_population_integral",
            "Pa_eff_mean",
            "attenuation_strength",
            "fragmentation_strength",
        ]
        missing_macro = sorted(set(macro_cols).difference(macro.columns))
        if missing_macro:
            raise ValueError(f"macro observables are missing columns: {missing_macro}")
        out = out.merge(macro[macro_cols], on=KEYS, how="left")
        out = _add_mechanistic_variants(out)
    else:
        out["surface_window_v2"] = out["surface_area_s1"]
        out["surface_saturating_v2"] = out["surface_area_s1"]
        out["population_fraction_v2"] = np.nan
        out["surface_fraction_v2"] = np.nan
        out["interface_contrast_v2"] = out["flux_v1"]

    variant_cols = [
        "flux_v1",
        "surface_window_v2",
        "surface_saturating_v2",
        "population_fraction_v2",
        "surface_fraction_v2",
        "interface_contrast_v2",
        "inverse_radius_v2",
    ]
    for col in variant_cols:
        if col in out.columns:
            out[col] = out[col].replace([np.inf, -np.inf], np.nan).fillna(0.0).clip(lower=0.0)
    return out[KEYS + [col for col in variant_cols if col in out.columns]]


def _surface_area_by_world(radius: pd.DataFrame) -> pd.DataFrame:
    required = {*KEYS, "state", "radius_center_m", "population_contribution"}
    missing = sorted(required.difference(radius.columns))
    if missing:
        raise ValueError(f"radius-state decomposition is missing columns: {missing}")

    s1_radius = radius[radius["state"] == SCL_PROXY_STATE].copy()
    population = s1_radius["population_contribution"].clip(lower=0.0)
    radius_center = s1_radius["radius_center_m"].clip(lower=1.0e-12)
    s1_radius["surface_area_s1"] = population * 4.0 * np.pi * radius_center**2
    s1_radius["inverse_radius_s1"] = population / radius_center
    return (
        s1_radius.groupby(KEYS, as_index=False)
        .agg(
            surface_area_s1=("surface_area_s1", "sum"),
            inverse_radius_s1=("inverse_radius_s1", "sum"),
        )
    )


def _add_mechanistic_variants(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    pressure = out["Pa_eff_mean"].clip(lower=1.0)
    pressure_activation = 1.0 - np.exp(-pressure / 250_000.0)
    pressure_window = np.exp(-0.5 * ((np.log10(pressure) - np.log10(350_000.0)) / 0.38) ** 2)
    optical_damping = np.exp(-0.35 * out["attenuation_strength"].clip(lower=0.0))
    survival_damping = np.exp(-0.40 * out["fragmentation_strength"].clip(lower=0.0))

    out["surface_window_v2"] = out["surface_area_s1"] * pressure_window * optical_damping * survival_damping
    out["surface_saturating_v2"] = out["surface_area_s1"] * pressure_activation * optical_damping * survival_damping

    active_population = out["active_population_integral"].clip(lower=1.0e-300)
    out["population_fraction_v2"] = out["s1_population"] / active_population
    out["surface_fraction_v2"] = out["surface_area_s1"] / active_population

    bulk_oxidants = out["Y_OH"].clip(lower=0.0) + out["Y_H2O2"].clip(lower=0.0)
    floor = _positive_floor(bulk_oxidants)
    out["interface_contrast_v2"] = out["flux_v1"] / (bulk_oxidants + floor)
    out["inverse_radius_v2"] = out["inverse_radius_s1"]
    return out


def _positive_floor(values: pd.Series) -> float:
    array = values.to_numpy(dtype=float)
    positive = array[np.isfinite(array) & (array > 0.0)]
    return max(float(positive.min()) * 0.1, 1.0e-300) if len(positive) else 1.0e-300
