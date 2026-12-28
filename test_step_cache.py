import unittest
from unittest.mock import patch

import torch

from step_cache import Conversations


class RecordingDecoder:
    """Return every unmasked token, making stale cache entries visible."""
    def __init__(self, weights, padding, size):
        self.padding = padding
        self.cache = torch.full((2, 2, len(padding), 1, size, 1), -1, dtype=torch.long)

    def step(self, ids):
        end = self.offset + ids.shape[1]
        self.cache[..., self.offset:end, 0] = ids[:, None, :]
        result = torch.zeros((len(ids), self.cache.size(-2)))
        for i, p in enumerate(self.padding.tolist()):
            result[i, :end-p] = self.cache[0, 0, i, 0, p:end, 0]
        return result


class CacheTest(unittest.TestCase):
    @patch("step_cache.Decoder", RecordingDecoder)
    def test_padding_branches_and_skipped_checks(self):
        cache = Conversations(None, 4, 12)
        cache.prime([1, 2])
        expected = {}

        def verify(result):
            for i, logit in result.items():
                self.assertEqual(logit.tolist(), expected[i] + [0]*(12-len(expected[i])))
                self.assertEqual(cache.saved[i], expected[i])

        def start(rows):
            expected.update(rows)
            verify(cache.prompt(rows))

        def add(rows):
            for i, token in rows.items():
                expected[i] = expected[i]+[token]
            verify(cache.advance(rows))

        start({0: [1, 2, 3], 1: [1, 2, 4], 2: [1, 2, 5, 6], 3: [1, 2, 7, 6, 8]})
        add({0: 8, 1: 7, 2: 5, 3: 3})
        add({0: 9, 2: 6})
        start({2: expected[2]+[14, 15], 3: expected[3]+[12, 13]})
        add({3: 16})
        start({0: expected[0]+[13], 1: expected[1]+[21, 22, 23],
               2: expected[2]+[19, 20], 3: [1, 2, 99]})
        add({0: 29, 1: 28, 2: 27, 3: 26})
        add({0: 9, 1: 9, 2: 9, 3: 9})
        add({0: 8, 3: 7})
        start({0: [1, 2, 3], 3: [1, 2, 4]})


class CachedLogitsTest(unittest.TestCase):
    def test_compare_with_fresh_unpadded_forward(self):
        import model
        torch.set_num_threads(1)
        rng = torch.Generator().manual_seed(2001)

        def tensor(*size):
            return (torch.randn(size, generator=rng) * 0.08).bfloat16()

        w = {"resid_lambdas": torch.ones(2), "x0_lambdas": torch.full((2,), 0.1),
             "transformer.wte.weight": tensor(64, 32), "lm_head.weight": tensor(64, 32),
             "value_embeds.1.weight": tensor(64, 32),
             "transformer.h.1.attn.ve_gate.weight": tensor(2, 32)}
        for layer in range(2):
            p = f"transformer.h.{layer}."
            for suffix in ("c_q", "c_k", "c_v", "c_proj"):
                w[p+"attn."+suffix+".weight"] = tensor(32, 32)
            w[p+"mlp.c_fc.weight"] = tensor(128, 32)
            w[p+"mlp.c_proj.weight"] = tensor(32, 128)
        with patch.multiple(model, LAYERS=2, HEADS=2, DIM=16, WIDTH=32):
            engine = Conversations(w, 3, 32)
            engine.prime([1, 2, 3])
            prompts = {0: [1, 2, 3, 4], 1: [1, 2, 3, 5], 2: [1, 2, 3, 6, 7, 8]}
            engine.prompt(prompts)
            engine.advance({0: 9, 2: 10})
            engine.prompt({1: prompts[1]+[11, 12, 13], 2: prompts[2]+[10, 14]})
            final = {0: prompts[0]+[9, 25], 1: prompts[1]+[11, 12, 13, 16, 17],
                     2: [1, 2, 3, 6, 30, 16, 17]}
            actual = engine.prompt(final)
            for i, ids in final.items():
                decoder = model.Decoder(w, torch.tensor([0]), 32)
                expected = decoder.step(torch.tensor([ids]))[0]
                torch.testing.assert_close(actual[i], expected, rtol=0.02, atol=0.03)
