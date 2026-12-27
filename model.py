"""CPU inference for GPT-1900 d34, based on nanochat/gpt.py (LICENSE.upstream).

The two pinned checkpoints have identical full-context attention geometry.
Use BF16 as in the model cards. Keep the original table storage memory-mapped.
"""
import torch
import torch.nn.functional as F

LAYERS, HEADS, DIM = 34, 17, 128
WIDTH = HEADS * DIM
CONTEXT = 2048


def norm(x):
    return F.rms_norm(x, (x.size(-1),))


def rotary(x, cos, sin):
    a, b = x.chunk(2, dim=-1)
    return torch.cat((a * cos + b * sin, b * cos - a * sin), dim=-1)


def load_weights(path):
    state = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    weights = {}
    for key, value in state.items():
        key = key.removeprefix("_orig_mod.")
        weights[key] = value.bfloat16() if key.endswith(".weight") else value
    return weights


class Decoder:
    """One batch of left-padded prompts followed by single-token decoding."""

    def __init__(self, weights, padding, capacity):
        if capacity > CONTEXT:
            raise ValueError("Context overflow")
        self.w = weights
        self.offset = 0
        self.padding = padding
        self.cache = torch.empty(
            (LAYERS, 2, len(padding), HEADS, capacity, DIM), dtype=torch.bfloat16)
        positions = torch.arange(capacity)
        inv = 1.0 / (10000 ** (torch.arange(0, DIM, 2).float() / DIM))
        angle = torch.outer(positions, inv)
        self.cos, self.sin = angle.cos().bfloat16(), angle.sin().bfloat16()

    def step(self, ids):
        batch, count = ids.shape
        start = self.offset
        end = start + count
        # Padding is excluded both from attention and from rotary positions.
        query = torch.arange(start, end)
        pos = (query[None, :] - self.padding[:, None]).clamp_min(0)
        cos, sin = self.cos[pos].unsqueeze(2), self.sin[pos].unsqueeze(2)
        keys = torch.arange(end)
        valid = keys[None, :] >= self.padding[:, None]
        mask = valid[:, None, None, :] & (keys <= query[:, None])
        w = self.w
        x = x0 = norm(w["transformer.wte.weight"][ids])
        for i in range(LAYERS):
            prefix = f"transformer.h.{i}."
            attn = prefix + "attn."
            x = w["resid_lambdas"][i] * x + w["x0_lambdas"][i] * x0
            z = norm(x)
            q, k, v = (F.linear(z, w[attn + name + ".weight"]).view(batch, count, HEADS, DIM)
                       for name in ("c_q", "c_k", "c_v"))
            if i % 2 == 1:
                ve = w[f"value_embeds.{i}.weight"][ids].view_as(v)
                gate = 2 * torch.sigmoid(F.linear(z[..., :32], w[attn + "ve_gate.weight"]))
                v = v + gate.unsqueeze(-1) * ve
            q = norm(rotary(q, cos, sin)).transpose(1, 2)
            k = norm(rotary(k, cos, sin)).transpose(1, 2)
            kc, vc = self.cache[i]
            kc[:, :, start:end] = k
            vc[:, :, start:end] = v.transpose(1, 2)
            y = F.scaled_dot_product_attention(q, kc[:, :, :end], vc[:, :, :end], attn_mask=mask)
            y = y.transpose(1, 2).reshape(batch, count, WIDTH)
            x = x + F.linear(y, w[attn + "c_proj.weight"])
            h = F.linear(norm(x), w[prefix + "mlp.c_fc.weight"])
            x = x + F.linear(F.relu(h).square(), w[prefix + "mlp.c_proj.weight"])
        self.offset = end
        logits = F.linear(norm(x[:, -1]), w["lm_head.weight"]).float()
        return 15 * torch.tanh(logits / 15)
