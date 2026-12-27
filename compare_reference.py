"""Optional numerical cross-check against the hash-pinned author's GPT.forward.

The original model code must be supplied explicitly as a local file. Replace
its training imports and CUDA attention backend, leaving GPT.forward intact.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import torch
from torch.nn.functional import scaled_dot_product_attention

from assets import MODELS, tokenizer, verify
from model import CONTEXT, DIM, HEADS, LAYERS, WIDTH, Decoder, load_weights

SOURCE_SHA = "07e8c37380dfa141e045b8efad9bf540f5471dfcbc5739af94b8e85ca097456e"


def full_attention(q, k, v, causal, window_size):
    if not causal or window_size != (CONTEXT, 0):
        raise ValueError("Expected full causal attention")
    q, k, v = (x.transpose(1, 2) for x in (q, k, v))
    return scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2)


def reference(path, weights):
    verify(path, SOURCE_SHA)
    backend = SimpleNamespace(flash_attn_func=full_attention)
    stubs = {
        "nanochat.common": SimpleNamespace(get_dist_info=None, print0=print),
        "nanochat.optim": SimpleNamespace(MuonAdamW=None, DistMuonAdamW=None),
        "nanochat.flash_attention": SimpleNamespace(flash_attn=backend),
    }
    spec = importlib.util.spec_from_file_location("pinned_gpt", path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(module)
    config = module.GPTConfig(sequence_len=CONTEXT, n_layer=LAYERS, n_head=HEADS,
                              n_kv_head=HEADS, n_embd=WIDTH, vocab_size=32768,
                              window_pattern="L")
    with torch.device("meta"):
        model = module.GPT(config)
    model.load_state_dict(weights, strict=True, assign=True)
    model.cos, model.sin = model._precompute_rotary_embeddings(CONTEXT, DIM, device="cpu")
    return model.eval()


@torch.inference_mode()
def compare(name, folder, source):
    torch.set_num_threads(4)
    path = folder / (name + ".pt")
    verify(path, MODELS[name]["sha256"])
    w = load_weights(path)
    ref = reference(source, w)
    enc = tokenizer(folder)
    bos = enc.encode_single_token("<|bos|>")
    tokens = [bos] + enc.encode_ordinary("What is the velocity of sound in dry air?")
    prefix = tokens[:-1]
    # The second sample contains padding, and the next token is teacher-forced.
    decoder = Decoder(w, torch.tensor([0, 3]), len(tokens) + 3)
    pairs = [tokens[:3] + prefix, [bos] * 3 + prefix]
    prefill = decoder.step(torch.tensor(pairs))[1]
    cached = decoder.step(torch.tensor([[tokens[-1]], [tokens[-1]]]))[1]
    direct = ref(torch.tensor([tokens]))[0]
    report = {"model": name, "reference_sha256": SOURCE_SHA, "tokens": tokens}
    for key, actual, expected in (("prefill", prefill, direct[-2]),
                                  ("decode", cached, direct[-1])):
        report[key] = {
            "argmax": actual.argmax().item(),
            "reference_argmax": expected.argmax().item(),
            "max_abs_diff": (actual - expected).abs().max().item(),
            "mean_abs_diff": (actual - expected).abs().mean().item(),
            "cosine": torch.cosine_similarity(actual, expected, dim=0).item(),
        }
        if actual.argmax() != expected.argmax() or report[key]["cosine"] < 0.999:
            raise ValueError(report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    args = parser.parse_args()
    compare(args.model, args.weights, args.reference)
