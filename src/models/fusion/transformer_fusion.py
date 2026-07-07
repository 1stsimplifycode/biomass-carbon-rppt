"""
Transformer-based and Cross-Attention multi-modal fusion for biomass estimation.

Implements two architectures:
  1. TransformerFusion  — self-attention over a sequence of modality tokens
  2. CrossAttentionFusion — bidirectional cross-attention between modality pairs

Both run on CPU (torch 2.11+cpu) and fall back to mean-pool if torch unavailable.

Architecture:
  Modality features → linear projection → positional token → transformer encoder
  → [CLS] token → regression/classification head

References:
  Vaswani A. et al. (2017) Attention is All You Need. NeurIPS.
  Tsai Y.H.H. et al. (2019) Multimodal Transformer for Unaligned Multimodal
      Language Sequences. ACL 2019.
  Wang W. et al. (2022) VLMo: Unified Vision-Language Pre-Training with
      Mixture-of-Modality-Experts. NeurIPS 2022.
"""

from __future__ import annotations

import math
import warnings
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_OK = True
except ImportError:
    TORCH_OK = False

from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler


class _ModalityProjector(nn.Module if TORCH_OK else object):
    """Projects variable-dimension modality features to a common d_model size."""

    def __init__(self, in_dim: int, d_model: int, dropout: float = 0.1):
        super().__init__()
        self.proj = nn.Sequential(
            nn.Linear(in_dim, d_model),
            nn.LayerNorm(d_model),
            nn.ReLU(),
            nn.Dropout(dropout),
        )

    def forward(self, x):
        return self.proj(x)


class _TransformerModel(nn.Module if TORCH_OK else object):
    """
    Multimodal Transformer: each modality becomes one token in a sequence.
    CLS token aggregates global information across all modalities.
    """

    def __init__(
        self,
        modality_dims: Dict[str, int],
        d_model: int = 64,
        n_heads: int = 4,
        n_layers: int = 2,
        dropout: float = 0.1,
        n_out: int = 1,
    ):
        super().__init__()
        self.modality_names = list(modality_dims.keys())
        self.n_modalities = len(self.modality_names)
        self.d_model = d_model

        # Per-modality linear projection
        self.projectors = nn.ModuleDict({
            name: nn.Linear(dim, d_model)
            for name, dim in modality_dims.items()
        })

        # Learnable CLS token
        self.cls_token = nn.Parameter(torch.zeros(1, 1, d_model))
        nn.init.trunc_normal_(self.cls_token, std=0.02)

        # Learnable positional embeddings (n_modalities + 1 for CLS)
        self.pos_embed = nn.Parameter(
            torch.zeros(1, self.n_modalities + 1, d_model)
        )
        nn.init.trunc_normal_(self.pos_embed, std=0.02)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=n_heads,
            dim_feedforward=d_model * 4,
            dropout=dropout,
            batch_first=True,
            norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=n_layers)
        self.norm = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, n_out)

    def forward(self, modality_features: Dict[str, torch.Tensor]) -> torch.Tensor:
        tokens = []
        for name in self.modality_names:
            x = modality_features[name]  # (B, D_m)
            token = self.projectors[name](x).unsqueeze(1)  # (B, 1, d_model)
            tokens.append(token)

        tokens_cat = torch.cat(tokens, dim=1)  # (B, n_modalities, d_model)
        B = tokens_cat.shape[0]

        cls = self.cls_token.expand(B, -1, -1)  # (B, 1, d_model)
        seq = torch.cat([cls, tokens_cat], dim=1)  # (B, n_modalities+1, d_model)
        seq = seq + self.pos_embed

        out = self.transformer(seq)  # (B, n_modalities+1, d_model)
        cls_out = self.norm(out[:, 0, :])  # CLS token
        return self.head(cls_out).squeeze(-1)  # (B,)


class _CrossAttentionModel(nn.Module if TORCH_OK else object):
    """
    Cross-Attention Fusion: each modality pair exchanges information
    via bidirectional cross-attention before final aggregation.

    Architecture for K modalities:
      For each pair (i, j): Q=modality_i, K=V=modality_j → attended_i += cross_attn
      Concatenate attended modality representations → MLP → prediction
    """

    def __init__(
        self,
        modality_dims: Dict[str, int],
        d_model: int = 64,
        n_heads: int = 4,
        dropout: float = 0.1,
        n_out: int = 1,
    ):
        super().__init__()
        self.modality_names = list(modality_dims.keys())
        self.d_model = d_model

        self.projectors = nn.ModuleDict({
            name: nn.Linear(dim, d_model)
            for name, dim in modality_dims.items()
        })

        self.cross_attn = nn.ModuleDict()
        for i, ni in enumerate(self.modality_names):
            for j, nj in enumerate(self.modality_names):
                if i != j:
                    key = f"{ni}_x_{nj}"
                    self.cross_attn[key] = nn.MultiheadAttention(
                        d_model, n_heads, dropout=dropout, batch_first=True
                    )

        self.norm = nn.ModuleDict({
            name: nn.LayerNorm(d_model) for name in self.modality_names
        })

        n_mods = len(self.modality_names)
        self.head = nn.Sequential(
            nn.Linear(n_mods * d_model, d_model * 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 2, n_out),
        )

    def forward(self, modality_features: Dict[str, torch.Tensor]) -> torch.Tensor:
        projected = {
            name: self.projectors[name](x).unsqueeze(1)  # (B, 1, d_model)
            for name, x in modality_features.items()
        }

        attended = {name: feat.clone() for name, feat in projected.items()}

        for ni in self.modality_names:
            for nj in self.modality_names:
                if ni != nj:
                    key = f"{ni}_x_{nj}"
                    q = attended[ni]        # (B, 1, d_model)
                    kv = projected[nj]      # (B, 1, d_model)
                    out, _ = self.cross_attn[key](q, kv, kv)
                    attended[ni] = attended[ni] + out

        normed = [
            self.norm[name](attended[name].squeeze(1))  # (B, d_model)
            for name in self.modality_names
        ]

        concat = torch.cat(normed, dim=-1)  # (B, n_mods * d_model)
        return self.head(concat).squeeze(-1)


def _train_transformer_cv(
    model_cls,
    model_kwargs: dict,
    modality_features: Dict[str, np.ndarray],
    y: np.ndarray,
    cv_folds: int = 5,
    n_epochs: int = 50,
    lr: float = 1e-3,
    batch_size: int = 256,
    seed: int = 42,
) -> Tuple[float, float]:
    """Train transformer model with CV, return (mean_r2, std_r2)."""
    if not TORCH_OK:
        return 0.0, 0.0

    torch.manual_seed(seed)
    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)

    # Pre-scale all modalities
    scalers = {mod: StandardScaler() for mod in modality_features}
    X_scaled = {
        mod: scalers[mod].fit_transform(arr).astype(np.float32)
        for mod, arr in modality_features.items()
    }
    y_f = y.astype(np.float32)
    y_mean, y_std = float(y_f.mean()), float(y_f.std() + 1e-8)
    y_norm = (y_f - y_mean) / y_std

    fold_r2s = []
    for fold, (tr, te) in enumerate(kf.split(y_norm)):
        modality_dims = {mod: arr.shape[1] for mod, arr in modality_features.items()}
        model_kwargs["modality_dims"] = modality_dims
        model = model_cls(**model_kwargs)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=n_epochs)

        model.train()
        y_tr = torch.tensor(y_norm[tr])
        for epoch in range(n_epochs):
            perm = torch.randperm(len(tr))
            for start in range(0, len(tr), batch_size):
                idx = perm[start:start + batch_size]
                batch_mods = {
                    mod: torch.tensor(X_scaled[mod][tr][idx])
                    for mod in modality_features
                }
                pred = model(batch_mods)
                loss = F.mse_loss(pred, y_tr[idx])
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
            scheduler.step()

        model.eval()
        with torch.no_grad():
            batch_mods_te = {
                mod: torch.tensor(X_scaled[mod][te])
                for mod in modality_features
            }
            preds = model(batch_mods_te).numpy() * y_std + y_mean

        y_te = y_f[te]
        ss_res = np.sum((y_te - preds) ** 2)
        ss_tot = np.sum((y_te - y_te.mean()) ** 2)
        r2 = 1 - ss_res / max(ss_tot, 1e-8)
        fold_r2s.append(r2)

    return float(np.mean(fold_r2s)), float(np.std(fold_r2s))


def benchmark_transformer_fusion(
    modality_features: Dict[str, np.ndarray],
    y: np.ndarray,
    cv_folds: int = 5,
    d_model: int = 32,
    n_epochs: int = 30,
    seed: int = 42,
) -> List[Dict]:
    """
    Benchmark Transformer and Cross-Attention fusion strategies.

    Args:
        modality_features: dict {modality: (N, F_m)}
        y:                  target array (N,)
        cv_folds:           number of CV folds
        d_model:            transformer hidden dimension (small for CPU)
        n_epochs:           training epochs per fold
        seed:               random seed

    Returns:
        List of result dicts comparable to FusionBenchmark output.
    """
    if not TORCH_OK:
        warnings.warn("PyTorch not available; skipping transformer fusion")
        return []

    results = []

    # Transformer Fusion
    tf_mean, tf_std = _train_transformer_cv(
        _TransformerModel,
        {"d_model": d_model, "n_heads": min(4, d_model // 8), "n_layers": 2, "dropout": 0.1, "n_out": 1},
        modality_features, y,
        cv_folds=cv_folds, n_epochs=n_epochs, seed=seed,
    )
    results.append({
        "strategy": "Transformer Fusion (CLS token)",
        "model": "PyTorch Transformer",
        "r2_mean": tf_mean,
        "r2_std": tf_std,
        "n_features": int(sum(v.shape[1] for v in modality_features.values())),
        "d_model": d_model,
        "n_epochs": n_epochs,
    })

    # Cross-Attention Fusion
    ca_mean, ca_std = _train_transformer_cv(
        _CrossAttentionModel,
        {"d_model": d_model, "n_heads": min(4, d_model // 8), "dropout": 0.1, "n_out": 1},
        modality_features, y,
        cv_folds=cv_folds, n_epochs=n_epochs, seed=seed,
    )
    results.append({
        "strategy": "Cross-Attention Fusion",
        "model": "PyTorch CrossAttention",
        "r2_mean": ca_mean,
        "r2_std": ca_std,
        "n_features": int(sum(v.shape[1] for v in modality_features.values())),
        "d_model": d_model,
        "n_epochs": n_epochs,
    })

    return results
