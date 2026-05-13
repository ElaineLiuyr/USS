"""Small amortized LABP closure models."""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn


@dataclass(frozen=True)
class LABPClosureArchitecture:
    input_dim: int
    observable_dim: int = 4
    state_dim: int = 5
    radius_state_dim: int = 0
    hidden_dims: tuple[int, ...] = (128, 128, 64)
    dropout: float = 0.05


class LABPClosureMLP(nn.Module):
    """Shared MLP with separate observable and latent-state heads.

    The smoke-test model predicts standardized log10 observables and logits for
    integrated latent state fractions. It is intentionally smaller than the
    final LABP closure, which will predict a radius/space-resolved population.
    """

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_head = nn.Linear(trunk_dim, arch.observable_dim)
        self.state_head = nn.Linear(trunk_dim, arch.state_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.trunk(x)
        return self.observable_head(z), self.state_head(z)

    def state_probabilities(self, x: torch.Tensor) -> torch.Tensor:
        _, state_logits = self.forward(x)
        return torch.softmax(state_logits, dim=-1)


class ObservableOnlyClosureMLP(nn.Module):
    """A no-state ablation that predicts observables directly from descriptors."""

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_head = nn.Linear(trunk_dim, arch.observable_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.observable_head(self.trunk(x))


class LABPClosureRadiusMLP(nn.Module):
    """State-resolved closure with an additional radius-binned state head."""

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError("radius_state_dim must be positive for LABPClosureRadiusMLP")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_head = nn.Linear(trunk_dim, arch.observable_dim)
        self.state_head = nn.Linear(trunk_dim, arch.state_dim)
        self.radius_state_head = nn.Linear(trunk_dim, arch.radius_state_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        z = self.trunk(x)
        return self.observable_head(z), self.state_head(z), self.radius_state_head(z)


class IntegratedHeadRadiusMLP(nn.Module):
    """Radius-state LABP prototype without a direct observable head.

    The model predicts logits for a discretized radius-state population
    distribution. Observable predictions are computed outside the module by
    passing the resulting fractions through fixed observable-head coefficients.
    This intentionally separates the mechanistic integrated-head prototype from
    the v1 joint amortized closure, which predicts observables and latents in
    parallel.
    """

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError("radius_state_dim must be positive for IntegratedHeadRadiusMLP")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.radius_state_head = nn.Linear(trunk_dim, arch.radius_state_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.radius_state_head(self.trunk(x))


class SingleScalarActivityClosureMLP(nn.Module):
    """A single-activity bottleneck ablation for non-equivalent observables."""

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.activity_head = nn.Linear(trunk_dim, 1)
        self.observable_head = nn.Linear(1, arch.observable_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        activity = self.activity_head(self.trunk(x))
        return self.observable_head(activity), activity


class SingleScalarFlexibleDecoderClosureMLP(nn.Module):
    """Single scalar bottleneck with a flexible nonlinear observable decoder."""

    def __init__(self, arch: LABPClosureArchitecture, decoder_hidden_dims: tuple[int, ...] = (32, 32)):
        super().__init__()
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.activity_head = nn.Linear(trunk_dim, 1)
        self.observable_decoder = _make_trunk(1, decoder_hidden_dims, arch.dropout)
        decoder_dim = decoder_hidden_dims[-1] if decoder_hidden_dims else 1
        self.observable_head = nn.Linear(decoder_dim, arch.observable_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        activity = self.activity_head(self.trunk(x))
        decoded = self.observable_decoder(activity)
        return self.observable_head(decoded), activity


class RadiusNoStateClosureMLP(nn.Module):
    """Capacity-matched no-state baseline with a radius-bin population head."""

    def __init__(self, arch: LABPClosureArchitecture, radius_dim: int):
        super().__init__()
        if radius_dim <= 0:
            raise ValueError("radius_dim must be positive for RadiusNoStateClosureMLP")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_head = nn.Linear(trunk_dim, arch.observable_dim)
        self.radius_head = nn.Linear(trunk_dim, radius_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.trunk(x)
        return self.observable_head(z), self.radius_head(z)


def _make_trunk(
    input_dim: int,
    hidden_dims: tuple[int, ...],
    dropout: float,
) -> nn.Sequential:
    layers: list[nn.Module] = []
    current_dim = input_dim
    for hidden_dim in hidden_dims:
        layers.extend(
            [
                nn.Linear(current_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.SiLU(),
            ]
        )
        if dropout > 0:
            layers.append(nn.Dropout(dropout))
        current_dim = hidden_dim
    if not layers:
        return nn.Sequential(nn.Identity())
    return nn.Sequential(*layers)
