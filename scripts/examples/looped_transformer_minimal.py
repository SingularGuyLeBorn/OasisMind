"""Minimal PyTorch demonstration of a Looped / Recurrent-Depth Transformer.

Purpose: verify parameter reuse, output shapes, effective depth vs. static parameter count,
and gradient accumulation across loop counts R in {1, 2, 4, 8}.
Note: this is a toy mechanism-verification script, NOT a reproduction of any paper result.
"""

from __future__ import annotations

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class CausalSelfAttentionBlock(nn.Module):
    """A minimal Pre-LN causal Transformer block."""

    def __init__(self, d_model: int, n_heads: int, d_ff: int) -> None:
        super().__init__()
        assert d_model % n_heads == 0
        self.d_model = d_model
        self.n_heads = n_heads
        self.d_head = d_model // n_heads

        self.norm1 = nn.LayerNorm(d_model)
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model, bias=False)

        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff, bias=False),
            nn.GELU(),
            nn.Linear(d_ff, d_model, bias=False),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        h = self.norm1(x)
        qkv = self.qkv(h).view(bsz, seq_len, 3, self.n_heads, self.d_head)
        q, k, v = qkv.unbind(dim=2)
        q = q.transpose(1, 2)  # (B, H, T, Dh)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)
        attn_out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        attn_out = attn_out.transpose(1, 2).contiguous().view(bsz, seq_len, dim)
        x = x + self.proj(attn_out)
        x = x + self.ffn(self.norm2(x))
        return x


class MinimalLoopedTransformer(nn.Module):
    """Prelude -> shared K-block Core looped R times (with optional input re-injection) -> Coda."""

    def __init__(
        self,
        vocab_size: int = 256,
        d_model: int = 64,
        n_heads: int = 4,
        d_ff: int = 128,
        l_prelude: int = 1,
        k_core: int = 2,
        l_coda: int = 1,
        max_len: int = 64,
        reinject_input: bool = True,
    ) -> None:
        super().__init__()
        self.l_prelude = l_prelude
        self.k_core = k_core
        self.l_coda = l_coda
        self.reinject_input = reinject_input

        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(max_len, d_model)

        self.prelude = nn.ModuleList(
            [CausalSelfAttentionBlock(d_model, n_heads, d_ff) for _ in range(l_prelude)]
        )
        # Only K physical blocks are stored in memory regardless of R.
        self.core = nn.ModuleList(
            [CausalSelfAttentionBlock(d_model, n_heads, d_ff) for _ in range(k_core)]
        )
        self.adapter = nn.Linear(2 * d_model, d_model, bias=False) if reinject_input else None
        self.coda = nn.ModuleList(
            [CausalSelfAttentionBlock(d_model, n_heads, d_ff) for _ in range(l_coda)]
        )
        self.final_norm = nn.LayerNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)

    def forward(
        self,
        input_ids: torch.Tensor,
        num_loops: int = 4,
        truncate_bptt: int | None = None,
    ) -> tuple[torch.Tensor, int, list[int]]:
        bsz, seq_len = input_ids.shape
        pos = torch.arange(seq_len, device=input_ids.device)
        x = self.tok_emb(input_ids) + self.pos_emb(pos)[None, :, :]

        for blk in self.prelude:
            x = blk(x)
        e = x  # Prelude latent anchor
        state = torch.zeros_like(e) if self.reinject_input else e

        visited_param_ids: list[int] = []
        block_calls = self.l_prelude
        for r in range(num_loops):
            use_grad = truncate_bptt is None or r >= (num_loops - truncate_bptt)
            if not use_grad:
                with torch.no_grad():
                    step_in = self.adapter(torch.cat([state, e], dim=-1)) if self.reinject_input else state
                    for blk in self.core:
                        step_in = blk(step_in)
                        block_calls += 1
                    state = step_in
                state = state.detach()
            else:
                step_in = self.adapter(torch.cat([state, e], dim=-1)) if self.reinject_input else state
                for blk in self.core:
                    visited_param_ids.append(id(blk.qkv.weight))
                    step_in = blk(step_in)
                    block_calls += 1
                state = step_in

        h = state
        for blk in self.coda:
            h = blk(h)
            block_calls += 1
        logits = self.lm_head(self.final_norm(h))
        return logits, block_calls, visited_param_ids


def count_unique_params(module: nn.Module) -> tuple[int, int]:
    unique = {id(p): p.numel() for p in module.parameters()}
    return len(unique), sum(unique.values())


def main() -> None:
    torch.manual_seed(42)
    vocab_size, bsz, seq_len = 256, 2, 16
    model = MinimalLoopedTransformer(
        vocab_size=vocab_size,
        d_model=64,
        n_heads=4,
        d_ff=128,
        l_prelude=1,
        k_core=2,
        l_coda=1,
        max_len=32,
        reinject_input=True,
    )
    tokens = torch.randint(0, vocab_size, (bsz, seq_len))
    targets = torch.randint(0, vocab_size, (bsz, seq_len))

    base_core_tensors, base_core_params = count_unique_params(model.core)
    base_total_tensors, base_total_params = count_unique_params(model)

    print(
        f"Static model: total_params={base_total_params:,} ({base_total_tensors} tensors), "
        f"core_params={base_core_params:,} ({base_core_tensors} tensors)"
    )

    loop_counts = [1, 2, 4, 8]
    for r in loop_counts:
        model.zero_grad(set_to_none=True)
        logits, block_calls, visited_ids = model(tokens, num_loops=r)

        assert logits.shape == (bsz, seq_len, vocab_size), f"Unexpected shape: {logits.shape}"
        assert block_calls == model.l_prelude + model.k_core * r + model.l_coda
        # Confirm every loop reuses the exact same K physical weight tensors.
        assert len(visited_ids) == model.k_core * r
        assert len(set(visited_ids)) == model.k_core

        cur_core_tensors, cur_core_params = count_unique_params(model.core)
        cur_total_tensors, cur_total_params = count_unique_params(model)
        assert cur_core_tensors == base_core_tensors and cur_core_params == base_core_params
        assert cur_total_tensors == base_total_tensors and cur_total_params == base_total_params

        loss = F.cross_entropy(logits.view(-1, vocab_size), targets.view(-1))
        loss.backward()

        core_grad_sq = 0.0
        for p in model.core.parameters():
            assert p.grad is not None, "Core parameter received no gradient"
            assert torch.isfinite(p.grad).all(), "Non-finite gradient detected"
            core_grad_sq += p.grad.pow(2).sum().item()
        core_grad_norm = math.sqrt(core_grad_sq)
        assert core_grad_norm > 0.0, "Zero core gradient norm"

        print(
            f"R={r} | eff_depth={block_calls:2d} | unique_qkv_ids={len(set(visited_ids))} "
            f"| calls={len(visited_ids):2d} | total_params={cur_total_params:,} "
            f"| loss={loss.item():.4f} | core_grad_norm={core_grad_norm:.4f}"
        )

    # Also verify truncated BPTT (R=8, backprop only through last 2 loops).
    model.zero_grad(set_to_none=True)
    logits_t, calls_t, visited_t = model(tokens, num_loops=8, truncate_bptt=2)
    assert calls_t == 1 + 2 * 8 + 1
    assert len(visited_t) == 2 * 2 and len(set(visited_t)) == 2
    loss_t = F.cross_entropy(logits_t.view(-1, vocab_size), targets.view(-1))
    loss_t.backward()
    prelude_grad = sum(p.grad.abs().sum().item() for p in model.prelude.parameters() if p.grad is not None)
    core_grad = sum(p.grad.abs().sum().item() for p in model.core.parameters() if p.grad is not None)
    assert core_grad > 0.0 and prelude_grad > 0.0
    print(
        f"Truncated BPTT (R=8, b=2) | eff_depth={calls_t} | grad_core_calls={len(visited_t)} "
        f"| loss={loss_t.item():.4f} | prelude_grad_l1={prelude_grad:.4f} (via re-injection e)"
    )
    print("ALL ASSERTIONS PASSED.")


if __name__ == "__main__":
    main()
