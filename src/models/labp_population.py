"""Formal latent active bubble population parameterizations.

The trained v1 LABP closure predicts integrated and radius-binned latent
decompositions. This module provides the explicit mixture-lognormal population
closure used in the manuscript equations:

    n_theta(x, R0 | xi, u) = N_theta(x | xi, u)
        sum_k w_k(x | xi, u) LogNormal(R0; mu_k, sigma_k).

The module is intentionally small and reusable. It can be driven by a neural
head or by population-prior parameters.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F


LOG_EPS = 1.0e-30


@dataclass(frozen=True)
class MixtureLogNormalConfig:
    """Configuration for a mixture-lognormal radius population head."""

    n_components: int = 3
    radius_min_m: float = 1.0e-7
    radius_max_m: float = 3.0e-5
    sigma_min: float = 0.12
    sigma_max: float = 1.6
    density_scale_m3: float = 1.0e9


def lognormal_pdf_np(radii_m: np.ndarray, median_m: np.ndarray, sigma: np.ndarray) -> np.ndarray:
    """Vectorized lognormal PDF using median radius and log-width sigma."""

    radii = np.maximum(np.asarray(radii_m, dtype=float), 1.0e-300)
    median = np.maximum(np.asarray(median_m, dtype=float), 1.0e-300)
    sigma = np.maximum(np.asarray(sigma, dtype=float), 1.0e-12)
    return np.exp(-0.5 * ((np.log(radii) - np.log(median)) / sigma) ** 2) / (
        radii * sigma * np.sqrt(2.0 * np.pi)
    )


def mixture_lognormal_pdf_np(
    radii_m: np.ndarray,
    weights: np.ndarray,
    medians_m: np.ndarray,
    sigmas: np.ndarray,
) -> np.ndarray:
    """Return mixture PDF over `radii_m` for one or many rows."""

    radii = np.asarray(radii_m, dtype=float)
    weights = np.asarray(weights, dtype=float)
    medians = np.asarray(medians_m, dtype=float)
    sigmas = np.asarray(sigmas, dtype=float)
    if weights.ndim == 1:
        weights = weights[None, :]
        medians = medians[None, :]
        sigmas = sigmas[None, :]
    pdf = np.zeros((weights.shape[0], len(radii)), dtype=float)
    norm_weights = weights / np.clip(weights.sum(axis=1, keepdims=True), 1.0e-300, None)
    for k in range(norm_weights.shape[1]):
        pdf += norm_weights[:, [k]] * lognormal_pdf_np(radii[None, :], medians[:, [k]], sigmas[:, [k]])
    return pdf


class MixtureLogNormalPopulationHead(nn.Module):
    """Neural head that predicts nonnegative mixture-lognormal density."""

    def __init__(self, input_dim: int, config: MixtureLogNormalConfig | None = None):
        super().__init__()
        self.config = config or MixtureLogNormalConfig()
        k = self.config.n_components
        self.total_log_density = nn.Linear(input_dim, 1)
        self.component_logits = nn.Linear(input_dim, k)
        self.component_median_raw = nn.Linear(input_dim, k)
        self.component_sigma_raw = nn.Linear(input_dim, k)

    def forward(
        self,
        features: torch.Tensor,
        radii_m: torch.Tensor,
        spatial_weights: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        """Return population density over radius, optionally over space.

        Shapes:
        - features: [B, D]
        - radii_m: [R]
        - spatial_weights: optional [B, S], normalized internally
        - density_radius: [B, R]
        - density_space_radius: optional [B, S, R]
        """

        cfg = self.config
        total_density = F.softplus(self.total_log_density(features)).squeeze(-1) * cfg.density_scale_m3
        weights = torch.softmax(self.component_logits(features), dim=-1)
        log_min = torch.log(torch.as_tensor(cfg.radius_min_m, dtype=features.dtype, device=features.device))
        log_max = torch.log(torch.as_tensor(cfg.radius_max_m, dtype=features.dtype, device=features.device))
        medians = torch.exp(log_min + torch.sigmoid(self.component_median_raw(features)) * (log_max - log_min))
        sigmas = cfg.sigma_min + torch.sigmoid(self.component_sigma_raw(features)) * (cfg.sigma_max - cfg.sigma_min)
        pdf = mixture_lognormal_pdf_torch(radii_m.to(features.device, features.dtype), weights, medians, sigmas)
        density_radius = total_density[:, None] * pdf
        out = {
            "total_density_m3": total_density,
            "component_weights": weights,
            "component_medians_m": medians,
            "component_sigmas": sigmas,
            "radius_pdf": pdf,
            "density_radius_m3_m": density_radius,
        }
        if spatial_weights is not None:
            spatial = torch.clamp(spatial_weights.to(features.device, features.dtype), min=0.0)
            spatial = spatial / spatial.sum(dim=-1, keepdim=True).clamp_min(LOG_EPS)
            out["spatial_weights"] = spatial
            out["density_space_radius_m3_m"] = spatial[:, :, None] * density_radius[:, None, :]
        return out


def mixture_lognormal_pdf_torch(
    radii_m: torch.Tensor,
    weights: torch.Tensor,
    medians_m: torch.Tensor,
    sigmas: torch.Tensor,
) -> torch.Tensor:
    """Torch mixture-lognormal PDF with shape [B, R]."""

    radii = radii_m.clamp_min(LOG_EPS)[None, :]
    medians = medians_m.clamp_min(LOG_EPS)[:, :, None]
    sigmas = sigmas.clamp_min(LOG_EPS)[:, :, None]
    component_pdf = torch.exp(-0.5 * ((torch.log(radii) - torch.log(medians)) / sigmas) ** 2) / (
        radii * sigmas * np.sqrt(2.0 * np.pi)
    )
    return torch.sum(weights[:, :, None] * component_pdf, dim=1)


def integrate_density_trapezoid(density_radius: torch.Tensor, radii_m: torch.Tensor) -> torch.Tensor:
    """Integrate a radius density using the trapezoid rule."""

    return torch.trapezoid(density_radius, radii_m.to(density_radius.device, density_radius.dtype), dim=-1)
