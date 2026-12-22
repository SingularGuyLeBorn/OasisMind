"""Minimal PyTorch demonstration of a Joint-Embedding Predictive Architecture (JEPA).

Purpose: verify context/target encoder shapes, stop-gradient isolation, frozen target-encoder
parameter invariance during backward()/step(), and explicit EMA update mathematics.
Note: this is a toy mechanism-verification script using synthetic tensors,
NOT a reproduction of I-JEPA, V-JEPA, or LLM-JEPA benchmarks.
"""

from __future__ import annotations

import copy
import torch
import torch.nn as nn
import torch.nn.functional as F


class ToyPatchEncoder(nn.Module):
    """Lightweight Transformer encoder operating on sequence tokens of dim d_model."""

    def __init__(self, d_model: int = 64, n_heads: int = 4, d_ff: int = 128, n_layers: int = 2) -> None:
        super().__init__()
        layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=n_heads,
            dim_feedforward=d_ff,
            dropout=0.0,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.net = nn.TransformerEncoder(layer, num_layers=n_layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.norm(self.net(x))


class ToyPredictor(nn.Module):
    """Predicts target embeddings conditioned on context embeddings and target position queries."""

    def __init__(self, d_model: int = 64, d_pred: int = 32, n_heads: int = 4, max_patches: int = 16) -> None:
        super().__init__()
        self.in_proj = nn.Linear(d_model, d_pred, bias=False)
        self.mask_token = nn.Parameter(torch.randn(1, 1, d_pred) * 0.02)
        self.pos_emb = nn.Embedding(max_patches, d_pred)
        layer = nn.TransformerEncoderLayer(
            d_model=d_pred,
            nhead=n_heads,
            dim_feedforward=2 * d_pred,
            dropout=0.0,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.net = nn.TransformerEncoder(layer, num_layers=1, enable_nested_tensor=False)
        self.out_proj = nn.Linear(d_pred, d_model, bias=False)

    def forward(self, ctx_emb: torch.Tensor, target_idx: torch.Tensor) -> torch.Tensor:
        bsz, n_tgt = target_idx.shape
        ctx = self.in_proj(ctx_emb)
        queries = self.mask_token.expand(bsz, n_tgt, -1) + self.pos_emb(target_idx)
        seq = torch.cat([ctx, queries], dim=1)
        out = self.net(seq)
        pred_tgt = out[:, -n_tgt:, :]
        return self.out_proj(pred_tgt)


class MinimalJEPA(nn.Module):
    """I-JEPA-style dual-encoder skeleton with EMA target encoder and stop-gradient."""

    def __init__(self, d_model: int = 64, max_patches: int = 16) -> None:
        super().__init__()
        self.context_encoder = ToyPatchEncoder(d_model=d_model)
        self.target_encoder = copy.deepcopy(self.context_encoder)
        self.predictor = ToyPredictor(d_model=d_model, max_patches=max_patches)

        # Freeze target encoder: it receives NO gradients and is updated ONLY by EMA.
        for p in self.target_encoder.parameters():
            p.requires_grad_(False)
        self.target_encoder.eval()

    @torch.no_grad()
    def ema_update(self, momentum: float) -> float:
        max_delta = 0.0
        for p_t, p_c in zip(self.target_encoder.parameters(), self.context_encoder.parameters()):
            prev = p_t.detach().clone()
            p_t.data.mul_(momentum).add_(p_c.detach(), alpha=1.0 - momentum)
            expected = momentum * prev + (1.0 - momentum) * p_c.detach()
            diff = (p_t.detach() - expected).abs().max().item()
            assert diff < 1e-6, f"EMA mismatch: {diff}"
            max_delta = max(max_delta, (p_t.detach() - prev).abs().max().item())
        return max_delta


def main() -> None:
    torch.manual_seed(7)
    bsz, n_patches, d_model = 4, 16, 64
    ctx_idx = torch.tensor([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], dtype=torch.long)
    tgt_idx = torch.tensor([[10, 11, 12, 13]] * bsz, dtype=torch.long)
    momentum = 0.99

    patches = torch.randn(bsz, n_patches, d_model)
    model = MinimalJEPA(d_model=d_model, max_patches=n_patches)
    # Manual SGD step keeps the demo independent of torch._dynamo/ONNX imports.
    lr = 1e-2
    trainable_params = list(model.context_encoder.parameters()) + list(model.predictor.parameters())
    trainable_ids = {id(p) for p in trainable_params}

    # Snapshot target encoder weights BEFORE forward/backward/step.
    tgt_before = [p.detach().clone() for p in model.target_encoder.parameters()]
    ctx_before = [p.detach().clone() for p in model.context_encoder.parameters()]

    # Verify target encoder is excluded from trainable parameters.
    for p in model.target_encoder.parameters():
        assert not p.requires_grad, "target_encoder param must have requires_grad=False"
        assert id(p) not in trainable_ids, "target_encoder must not be in trainable_params"

    # Forward: stop-gradient around target encoder.
    with torch.no_grad():
        all_tgt_emb = model.target_encoder(patches)
        gather_idx = tgt_idx.unsqueeze(-1).expand(-1, -1, d_model)
        s_y = torch.gather(all_tgt_emb, dim=1, index=gather_idx)  # (B, N_tgt, D)

    s_x = model.context_encoder(patches[:, ctx_idx, :])  # (B, N_ctx, D)
    s_hat = model.predictor(s_x, tgt_idx)                # (B, N_tgt, D)

    assert s_x.shape == (bsz, len(ctx_idx), d_model)
    assert s_y.shape == (bsz, tgt_idx.shape[1], d_model)
    assert s_hat.shape == s_y.shape
    assert not s_y.requires_grad, "s_y must be detached (stop-gradient)"

    # Smooth-L1 prediction loss + monitoring cosine similarity & representation std.
    loss = F.smooth_l1_loss(s_hat, s_y)
    cos_sim = F.cosine_similarity(s_hat, s_y, dim=-1).mean().item()
    tgt_std = s_y.std(dim=(0, 1)).mean().item()
    ctx_std = s_x.std(dim=(0, 1)).mean().item()

    for p in trainable_params:
        p.grad = None
    loss.backward()

    # Check gradients: target_encoder MUST stay None; context & predictor MUST be finite & non-zero.
    for p in model.target_encoder.parameters():
        assert p.grad is None, "target_encoder received gradient!"
    ctx_grad_norm = sum(p.grad.pow(2).sum().item() for p in model.context_encoder.parameters() if p.grad is not None) ** 0.5
    pred_grad_norm = sum(p.grad.pow(2).sum().item() for p in model.predictor.parameters() if p.grad is not None) ** 0.5
    assert ctx_grad_norm > 0.0 and pred_grad_norm > 0.0

    with torch.no_grad():
        for p in trainable_params:
            p.add_(p.grad, alpha=-lr)

    # Confirm target_encoder weights are BIT-IDENTICAL after optimizer.step().
    for p_after, p_orig in zip(model.target_encoder.parameters(), tgt_before):
        assert torch.equal(p_after, p_orig), "target_encoder changed during optimizer.step()!"
    ctx_step_delta = max((pa - pb).abs().max().item() for pa, pb in zip(model.context_encoder.parameters(), ctx_before))
    assert ctx_step_delta > 0.0, "context_encoder did not update!"

    # Explicit EMA update.
    ema_delta = model.ema_update(momentum=momentum)
    assert ema_delta > 0.0, "EMA update did not move target_encoder!"

    print(
        f"Shapes: s_x={tuple(s_x.shape)}, s_y={tuple(s_y.shape)}, s_hat={tuple(s_hat.shape)}"
    )
    print(
        f"Step 1: smooth_l1={loss.item():.4f} | cos_sim={cos_sim:.4f} "
        f"| ctx_std={ctx_std:.4f} | tgt_std={tgt_std:.4f}"
    )
    print(
        f"Grads: ctx_norm={ctx_grad_norm:.4f} | pred_norm={pred_grad_norm:.4f} "
        f"| target_grad=None (frozen)"
    )
    print(
        f"Invariance: target_pre_ema_bit_equal=True | ctx_step_delta={ctx_step_delta:.6f} "
        f"| ema_max_delta(m={momentum})={ema_delta:.6f}"
    )
    print("ALL ASSERTIONS PASSED.")


if __name__ == "__main__":
    main()
