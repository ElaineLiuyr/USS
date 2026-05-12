"""State correction layer for physics-constrained LABP states."""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn
import torch.nn.functional as F


@dataclass(frozen=True)
class StateCorrectionConfig:
    """Configuration for pi_theta(s) proportional to pi_phys(s) exp(r_theta,s)."""

    state_dim: int = 5
    residual_clip: float = 4.0
    eps: float = 1.0e-8


class StateCorrectionHead(nn.Module):
    """Predict residual logits around a fixed physics-defined state prior."""

    def __init__(self, input_dim: int, config: StateCorrectionConfig | None = None):
        super().__init__()
        self.config = config or StateCorrectionConfig()
        self.residual_logits = nn.Linear(input_dim, self.config.state_dim)

    def forward(self, features: torch.Tensor, pi_phys: torch.Tensor) -> dict[str, torch.Tensor]:
        residual = self.residual_logits(features)
        pi_theta = corrected_state_probabilities(pi_phys, residual, self.config)
        return {
            "pi_theta": pi_theta,
            "state_residual_logits": residual.clamp(-self.config.residual_clip, self.config.residual_clip),
        }


def corrected_state_probabilities(
    pi_phys: torch.Tensor,
    residual_logits: torch.Tensor,
    config: StateCorrectionConfig | None = None,
) -> torch.Tensor:
    """Apply pi_theta ∝ pi_phys * exp(r_theta)."""

    config = config or StateCorrectionConfig(state_dim=pi_phys.shape[-1])
    prior = torch.clamp(pi_phys, min=config.eps)
    prior = prior / prior.sum(dim=-1, keepdim=True).clamp_min(config.eps)
    residual = residual_logits.clamp(-config.residual_clip, config.residual_clip)
    logits = torch.log(prior) + residual
    return torch.softmax(logits, dim=-1)


def state_prior_kl(
    pi_theta: torch.Tensor,
    pi_phys: torch.Tensor,
    eps: float = 1.0e-8,
) -> torch.Tensor:
    """KL(pi_theta || pi_phys), used to keep learned states near physics priors."""

    pred = torch.clamp(pi_theta, min=eps)
    pred = pred / pred.sum(dim=-1, keepdim=True).clamp_min(eps)
    prior = torch.clamp(pi_phys, min=eps)
    prior = prior / prior.sum(dim=-1, keepdim=True).clamp_min(eps)
    return torch.sum(pred * (torch.log(pred) - torch.log(prior)), dim=-1).mean()


def population_state_fractions(
    population_density: torch.Tensor,
    state_probabilities: torch.Tensor,
    radius_widths: torch.Tensor | None = None,
    eps: float = 1.0e-12,
) -> torch.Tensor:
    """Integrate n(R0) pi(s|R0) into state fractions.

    Shapes:
    - population_density: [B, R] or [B, Sx, R]
    - state_probabilities: [B, R, K] or [B, Sx, R, K]
    - radius_widths: optional [R]
    """

    density = population_density
    pi = state_probabilities
    if radius_widths is not None:
        widths = radius_widths.to(density.device, density.dtype)
        while widths.ndim < density.ndim:
            widths = widths.unsqueeze(0)
        density = density * widths
    contribution = density.unsqueeze(-1) * pi
    reduce_dims = tuple(range(1, contribution.ndim - 1))
    state_mass = contribution.sum(dim=reduce_dims)
    return state_mass / state_mass.sum(dim=-1, keepdim=True).clamp_min(eps)


def state_prior_logits(pi_phys: torch.Tensor, eps: float = 1.0e-8) -> torch.Tensor:
    """Return log prior probabilities for diagnostics or initialized heads."""

    prior = F.normalize(torch.clamp(pi_phys, min=eps), p=1, dim=-1)
    return torch.log(prior)
