"""PyTorch baselines for the single-bubble surrogate S_phi."""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn


@dataclass(frozen=True)
class SurrogateArchitecture:
    input_dim: int
    output_dim: int
    hidden_dims: tuple[int, ...] = (256, 256, 128)
    dropout: float = 0.05
    fourier_features: int = 64
    fourier_scale: float = 1.0
    num_experts: int = 4
    gate_hidden_dims: tuple[int, ...] = (128,)


class MLPRegressor(nn.Module):
    """Plain MLP regressor for standardized inputs and targets."""

    def __init__(self, arch: SurrogateArchitecture):
        super().__init__()
        self.network = _make_mlp(arch.input_dim, arch.output_dim, arch.hidden_dims, arch.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class BinaryMLPClassifier(nn.Module):
    """Binary MLP classifier that returns logits."""

    def __init__(
        self,
        input_dim: int,
        hidden_dims: tuple[int, ...] = (128, 128, 64),
        dropout: float = 0.10,
    ):
        super().__init__()
        self.network = _make_mlp(input_dim, 1, hidden_dims, dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x).squeeze(-1)


class FourierFeatureMLPRegressor(nn.Module):
    """Random Fourier feature MLP for smooth but high-frequency response surfaces."""

    def __init__(self, arch: SurrogateArchitecture, seed: int = 0):
        super().__init__()
        if arch.fourier_features % 2 != 0:
            raise ValueError("fourier_features must be even")
        generator = torch.Generator()
        generator.manual_seed(seed)
        basis = torch.randn(
            arch.input_dim,
            arch.fourier_features // 2,
            generator=generator,
        ) * float(arch.fourier_scale)
        self.register_buffer("basis", basis)
        mlp_input_dim = arch.input_dim + arch.fourier_features
        self.network = _make_mlp(mlp_input_dim, arch.output_dim, arch.hidden_dims, arch.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        projected = 2.0 * torch.pi * x @ self.basis
        encoded = torch.cat([x, torch.sin(projected), torch.cos(projected)], dim=-1)
        return self.network(encoded)


class MixtureOfExpertsRegressor(nn.Module):
    """Soft-gated mixture of MLP experts for regime-dependent bubble responses."""

    def __init__(self, arch: SurrogateArchitecture):
        super().__init__()
        if arch.num_experts < 2:
            raise ValueError("num_experts must be at least 2")
        self.experts = nn.ModuleList(
            [
                _make_mlp(arch.input_dim, arch.output_dim, arch.hidden_dims, arch.dropout)
                for _ in range(arch.num_experts)
            ]
        )
        self.gate = _make_mlp(arch.input_dim, arch.num_experts, arch.gate_hidden_dims, dropout=0.0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        gate_weights = self.gate_weights(x)
        expert_outputs = torch.stack([expert(x) for expert in self.experts], dim=1)
        return torch.sum(expert_outputs * gate_weights.unsqueeze(-1), dim=1)

    def gate_weights(self, x: torch.Tensor) -> torch.Tensor:
        """Return soft expert weights for diagnostics."""

        return torch.softmax(self.gate(x), dim=-1)


def build_surrogate_model(
    model_type: str,
    arch: SurrogateArchitecture,
    seed: int = 0,
) -> nn.Module:
    """Build a supported surrogate baseline."""

    if model_type == "mlp":
        return MLPRegressor(arch)
    if model_type == "fourier_mlp":
        return FourierFeatureMLPRegressor(arch, seed=seed)
    if model_type == "moe_mlp":
        return MixtureOfExpertsRegressor(arch)
    raise ValueError(f"Unsupported model_type: {model_type}")


def _make_mlp(
    input_dim: int,
    output_dim: int,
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
    layers.append(nn.Linear(current_dim, output_dim))
    return nn.Sequential(*layers)
