"""Loss terms for the LABP closure smoke test."""

from __future__ import annotations

import torch
import torch.nn.functional as F


def state_fraction_kl(
    state_logits: torch.Tensor,
    target_fractions: torch.Tensor,
    eps: float = 1.0e-8,
) -> torch.Tensor:
    """KL(target || predicted) for soft integrated state fractions."""

    target = torch.clamp(target_fractions, min=eps)
    target = target / target.sum(dim=-1, keepdim=True).clamp_min(eps)
    log_pred = F.log_softmax(state_logits, dim=-1)
    return torch.sum(target * (torch.log(target) - log_pred), dim=-1).mean()


def state_fraction_reverse_kl(
    state_logits: torch.Tensor,
    target_fractions: torch.Tensor,
    eps: float = 1.0e-8,
) -> torch.Tensor:
    """KL(predicted || target) to discourage mass on near-zero target states."""

    pred = torch.softmax(state_logits, dim=-1).clamp_min(eps)
    pred = pred / pred.sum(dim=-1, keepdim=True).clamp_min(eps)
    target = torch.clamp(target_fractions, min=eps)
    target = target / target.sum(dim=-1, keepdim=True).clamp_min(eps)
    return torch.sum(pred * (torch.log(pred) - torch.log(target)), dim=-1).mean()


def labp_smoke_loss(
    observable_pred_std: torch.Tensor,
    observable_target_std: torch.Tensor,
    state_logits: torch.Tensor,
    state_target_fractions: torch.Tensor,
    state_loss_weight: float,
    state_reverse_kl_weight: float = 0.0,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return total, observable MSE and state KL loss for the smoke model."""

    obs_loss = F.mse_loss(observable_pred_std, observable_target_std)
    state_loss = state_fraction_kl(state_logits, state_target_fractions)
    if state_reverse_kl_weight > 0.0:
        state_loss = state_loss + float(state_reverse_kl_weight) * state_fraction_reverse_kl(
            state_logits,
            state_target_fractions,
        )
    total = obs_loss + float(state_loss_weight) * state_loss
    return total, obs_loss, state_loss
