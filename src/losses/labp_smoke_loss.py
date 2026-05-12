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


def state_prior_kl_from_probabilities(
    pi_theta: torch.Tensor,
    pi_phys: torch.Tensor,
    eps: float = 1.0e-8,
) -> torch.Tensor:
    """Formal KL(pi_theta || pi_phys) for state-prior regularization."""

    pred = torch.clamp(pi_theta, min=eps)
    pred = pred / pred.sum(dim=-1, keepdim=True).clamp_min(eps)
    prior = torch.clamp(pi_phys, min=eps)
    prior = prior / prior.sum(dim=-1, keepdim=True).clamp_min(eps)
    return torch.sum(pred * (torch.log(pred) - torch.log(prior)), dim=-1).mean()


def state_prior_kl_from_logits(
    state_logits: torch.Tensor,
    pi_phys: torch.Tensor,
    eps: float = 1.0e-8,
) -> torch.Tensor:
    """Formal KL(pi_theta || pi_phys) when pi_theta is represented by logits."""

    return state_prior_kl_from_probabilities(torch.softmax(state_logits, dim=-1), pi_phys, eps=eps)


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


def labp_formal_loss(
    observable_pred_std: torch.Tensor,
    observable_target_std: torch.Tensor,
    pi_theta: torch.Tensor,
    state_target_fractions: torch.Tensor,
    pi_phys: torch.Tensor,
    observable_weight: float = 1.0,
    state_supervision_weight: float = 1.0,
    state_prior_weight: float = 0.1,
    energy_penalty: torch.Tensor | None = None,
    threshold_penalty: torch.Tensor | None = None,
    smoothness_penalty: torch.Tensor | None = None,
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Formal LABP loss with explicit state-prior KL and optional constraints."""

    obs_loss = F.mse_loss(observable_pred_std, observable_target_std)
    state_supervision = state_prior_kl_from_probabilities(state_target_fractions, pi_theta)
    prior_kl = state_prior_kl_from_probabilities(pi_theta, pi_phys)
    terms = {
        "observable_mse": obs_loss,
        "state_supervision_kl": state_supervision,
        "state_prior_kl": prior_kl,
        "energy_penalty": torch.zeros((), device=observable_pred_std.device)
        if energy_penalty is None
        else energy_penalty.mean(),
        "threshold_penalty": torch.zeros((), device=observable_pred_std.device)
        if threshold_penalty is None
        else threshold_penalty.mean(),
        "smoothness_penalty": torch.zeros((), device=observable_pred_std.device)
        if smoothness_penalty is None
        else smoothness_penalty.mean(),
    }
    total = (
        float(observable_weight) * terms["observable_mse"]
        + float(state_supervision_weight) * terms["state_supervision_kl"]
        + float(state_prior_weight) * terms["state_prior_kl"]
        + terms["energy_penalty"]
        + terms["threshold_penalty"]
        + terms["smoothness_penalty"]
    )
    terms["total"] = total
    return total, terms
