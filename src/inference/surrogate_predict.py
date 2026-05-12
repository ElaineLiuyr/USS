"""Inference utilities for trained single-bubble surrogate checkpoints."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch

from src.models.single_bubble_surrogate import SurrogateArchitecture, build_surrogate_model
from src.population.priors import P_ATM, minnaert_radius


class SingleBubbleSurrogate:
    """Load a trained surrogate checkpoint and predict raw low-fidelity targets."""

    def __init__(self, checkpoint_path: str | Path, device: str = "auto"):
        self.path = Path(checkpoint_path)
        self.device = torch.device("cuda" if device == "auto" and torch.cuda.is_available() else device)
        checkpoint = torch.load(self.path, map_location=self.device, weights_only=False)
        self.transforms = checkpoint["transforms"]
        arch = SurrogateArchitecture(**checkpoint["architecture"])
        self.model = build_surrogate_model(checkpoint["model_type"], arch).to(self.device)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

    @torch.no_grad()
    def predict(self, frame: pd.DataFrame, batch_size: int = 8192) -> pd.DataFrame:
        x = build_surrogate_inputs(frame, self.transforms)
        chunks = []
        for start in range(0, len(x), batch_size):
            batch = torch.from_numpy(x[start : start + batch_size]).float().to(self.device)
            chunks.append(self.model(batch).detach().cpu().numpy())
        y_std = np.concatenate(chunks, axis=0)
        target_mean = np.asarray(self.transforms["target_log10_mean"], dtype=float)
        target_std = np.asarray(self.transforms["target_log10_std"], dtype=float)
        y_log10 = y_std * target_std + target_mean
        y_raw = np.power(10.0, y_log10)
        return pd.DataFrame(y_raw, columns=self.transforms["target_features"])


class FailureRiskModel:
    """sklearn failure-risk model sharing surrogate input transforms."""

    def __init__(self, checkpoint_path: str | Path):
        payload = joblib.load(checkpoint_path)
        self.model = payload["model"]
        self.transforms = payload["input_transforms"]
        self.threshold = float(payload["threshold"])

    def predict_probability(self, frame: pd.DataFrame) -> np.ndarray:
        x = build_surrogate_inputs(frame, self.transforms)
        return self.model.predict_proba(x)[:, 1]


def build_surrogate_inputs(frame: pd.DataFrame, transforms: dict) -> np.ndarray:
    features = _add_input_features(frame.copy())
    raw = features[transforms["input_features"]].to_numpy(dtype=float)
    mean = np.asarray(transforms["input_mean"], dtype=float)
    std = np.asarray(transforms["input_std"], dtype=float)
    return ((raw - mean) / std).astype(np.float32)


def _add_input_features(frame: pd.DataFrame) -> pd.DataFrame:
    frequency = np.maximum(frame["frequency_Hz"].to_numpy(dtype=float), 1.0e-30)
    pressure = np.maximum(frame["pressure_amplitude_Pa"].to_numpy(dtype=float), 0.0)
    r0 = np.maximum(frame["R0_m"].to_numpy(dtype=float), 1.0e-30)
    viscosity = np.maximum(frame["viscosity_Pa_s"].to_numpy(dtype=float), 1.0e-30)
    r_res = minnaert_radius(frequency)
    frame["log10_frequency_Hz"] = np.log10(frequency)
    frame["pressure_MPa"] = pressure / 1.0e6
    frame["log10_R0_m"] = np.log10(r0)
    frame["log10_viscosity_Pa_s"] = np.log10(viscosity)
    frame["log10_R0_over_minnaert"] = np.log10(np.maximum(r0 / r_res, 1.0e-30))
    frame["pressure_over_static"] = pressure / P_ATM
    frame["mechanical_index_proxy"] = pressure / np.sqrt(frequency)
    return frame
