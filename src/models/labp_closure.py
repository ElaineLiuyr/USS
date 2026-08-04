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


class MechanisticIntegratedLABP(nn.Module):
    """Strict latent-to-observable LABP closure.

    Every macroscopic observable is assembled outside this module from four
    predicted, physically interpretable quantities: total active-population
    scale, radius-state composition, cell-specific response rates and response
    activation probabilities.  There is deliberately no direct observable
    head, so an observable cannot bypass the predicted population.
    """

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError("radius_state_dim must be positive for MechanisticIntegratedLABP")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        cell_observable_dim = arch.radius_state_dim * arch.observable_dim
        self.radius_state_head = nn.Linear(trunk_dim, arch.radius_state_dim)
        self.population_scale_head = nn.Linear(trunk_dim, 1)
        self.cell_rate_head = nn.Linear(trunk_dim, cell_observable_dim)
        self.cell_gate_head = nn.Linear(trunk_dim, cell_observable_dim)
        self.radius_state_dim = arch.radius_state_dim
        self.observable_dim = arch.observable_dim

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        z = self.trunk(x)
        shape = (-1, self.radius_state_dim, self.observable_dim)
        return {
            "radius_state_logits": self.radius_state_head(z),
            "population_log10_std": self.population_scale_head(z).squeeze(-1),
            "cell_rate_log10_std": self.cell_rate_head(z).reshape(shape),
            "cell_gate_logits": self.cell_gate_head(z).reshape(shape),
        }


class DimensionlessPopulationIntegralLABP(nn.Module):
    """State-free-target population-integral emulator without factor-label scales.

    The model predicts a dimensionless population ratio, a normalized
    nonnegative allocation over fixed computational cells, and positive
    cell-specific responses represented in log10 space.  The cell index follows
    a nominal radius grid, but macroscopic supervision does not identify a
    physical radius distribution.  Its sole observable path is

    ``Y_m = 10**p * sum_c softmax(g)_c * 10**q_cm``.

    No response gate or direct observable decoder is present.  The legacy key
    aliases in :meth:`forward` let the existing trainer use fixed identity
    transforms; they are not standardized with generator-factor statistics.
    """

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError(
                "radius_state_dim must be positive for DimensionlessPopulationIntegralLABP"
            )
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        cell_observable_dim = arch.radius_state_dim * arch.observable_dim
        self.radius_state_head = nn.Linear(trunk_dim, arch.radius_state_dim)
        self.population_log10_ratio_head = nn.Linear(trunk_dim, 1)
        self.cell_response_log10_head = nn.Linear(trunk_dim, cell_observable_dim)
        self.radius_state_dim = arch.radius_state_dim
        self.observable_dim = arch.observable_dim

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        z = self.trunk(x)
        shape = (-1, self.radius_state_dim, self.observable_dim)
        population_log10_ratio = self.population_log10_ratio_head(z).squeeze(-1)
        cell_response_log10 = self.cell_response_log10_head(z).reshape(shape)
        # A constant gate is supplied only for the legacy trainer interface.
        # With the primary gate exponent fixed to zero it contributes exactly
        # one and has neither parameters nor a supervision pathway.
        constant_gate_logits = torch.zeros_like(cell_response_log10)
        return {
            "radius_state_logits": self.radius_state_head(z),
            "population_log10_ratio": population_log10_ratio,
            "cell_response_log10": cell_response_log10,
            "population_log10_std": population_log10_ratio,
            "cell_rate_log10_std": cell_response_log10,
            "cell_gate_logits": constant_gate_logits,
        }


class DirectObservableAuxiliaryLABP(nn.Module):
    """Direct observable decoder with the same auxiliary factor heads as strict LABP.

    The auxiliary heads and their dimensions match :class:`MechanisticIntegratedLABP`,
    but the reported observable is decoded directly from the shared trunk.  This
    is the supervision-matched bypass control for the no-bypass integral.
    """

    def __init__(self, arch: LABPClosureArchitecture):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError("radius_state_dim must be positive for DirectObservableAuxiliaryLABP")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        cell_observable_dim = arch.radius_state_dim * arch.observable_dim
        self.radius_state_head = nn.Linear(trunk_dim, arch.radius_state_dim)
        self.population_scale_head = nn.Linear(trunk_dim, 1)
        self.cell_rate_head = nn.Linear(trunk_dim, cell_observable_dim)
        self.cell_gate_head = nn.Linear(trunk_dim, cell_observable_dim)
        self.direct_observable_head = nn.Linear(trunk_dim, arch.observable_dim)
        self.radius_state_dim = arch.radius_state_dim
        self.observable_dim = arch.observable_dim

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        z = self.trunk(x)
        shape = (-1, self.radius_state_dim, self.observable_dim)
        return {
            "radius_state_logits": self.radius_state_head(z),
            "population_log10_std": self.population_scale_head(z).squeeze(-1),
            "cell_rate_log10_std": self.cell_rate_head(z).reshape(shape),
            "cell_gate_logits": self.cell_gate_head(z).reshape(shape),
            "direct_observable_std": self.direct_observable_head(z),
        }


class DirectObservableDecoderLABP(nn.Module):
    """Clean direct control with no population, mode, response, or gate heads.

    Constant tensors are returned under the legacy factor keys solely so the
    common trainer and reporting code can retain one batch interface.  They
    contain no parameters, receive no losses in the clean configuration, and
    are not part of the direct observable computation.
    """

    def __init__(
        self,
        arch: LABPClosureArchitecture,
        decoder_hidden_dims: tuple[int, ...] = (),
    ):
        super().__init__()
        if arch.radius_state_dim <= 0:
            raise ValueError("radius_state_dim must be positive for DirectObservableDecoderLABP")
        if any(value <= 0 for value in decoder_hidden_dims):
            raise ValueError("decoder_hidden_dims must contain only positive integers")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_decoder = _make_trunk(
            trunk_dim,
            decoder_hidden_dims,
            arch.dropout,
        )
        decoder_dim = decoder_hidden_dims[-1] if decoder_hidden_dims else trunk_dim
        self.observable_head = nn.Linear(decoder_dim, arch.observable_dim)
        self.radius_state_dim = arch.radius_state_dim
        self.observable_dim = arch.observable_dim

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        observable = self.observable_head(self.observable_decoder(self.trunk(x)))
        rows = x.shape[0]
        cell_shape = (rows, self.radius_state_dim, self.observable_dim)
        return {
            "direct_observable_std": observable,
            "radius_state_logits": x.new_zeros((rows, self.radius_state_dim)),
            "population_log10_std": x.new_zeros((rows,)),
            "cell_rate_log10_std": x.new_zeros(cell_shape),
            "cell_gate_logits": x.new_zeros(cell_shape),
        }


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


class LatentBottleneckFlexibleDecoderClosureMLP(nn.Module):
    """Observable-only bottleneck baseline with a configurable latent dimension."""

    def __init__(
        self,
        arch: LABPClosureArchitecture,
        latent_dim: int,
        decoder_hidden_dims: tuple[int, ...] = (32, 32),
    ):
        super().__init__()
        if latent_dim <= 0:
            raise ValueError("latent_dim must be positive")
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.latent_head = nn.Linear(trunk_dim, latent_dim)
        self.observable_decoder = _make_trunk(latent_dim, decoder_hidden_dims, arch.dropout)
        decoder_dim = decoder_hidden_dims[-1] if decoder_hidden_dims else latent_dim
        self.observable_head = nn.Linear(decoder_dim, arch.observable_dim)
        self.latent_dim = latent_dim

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        latent = self.latent_head(self.trunk(x))
        decoded = self.observable_decoder(latent)
        return self.observable_head(decoded), latent


class ObservableFlexibleDecoderMLP(nn.Module):
    """Direct observable baseline with a decoder sized to match strict-model capacity."""

    def __init__(
        self,
        arch: LABPClosureArchitecture,
        decoder_hidden_dims: tuple[int, ...] = (256, 87),
    ):
        super().__init__()
        self.trunk = _make_trunk(arch.input_dim, arch.hidden_dims, arch.dropout)
        trunk_dim = arch.hidden_dims[-1] if arch.hidden_dims else arch.input_dim
        self.observable_decoder = _make_trunk(trunk_dim, decoder_hidden_dims, arch.dropout)
        decoder_dim = decoder_hidden_dims[-1] if decoder_hidden_dims else trunk_dim
        self.observable_head = nn.Linear(decoder_dim, arch.observable_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.observable_head(self.observable_decoder(self.trunk(x)))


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
