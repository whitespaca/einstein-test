"""Boundary conditions for full-context generation, without checkpoint files."""
import unittest
from unittest.mock import patch

import torch

import full_context as full


class Encoding:
    def encode_single_token(self, name):
        return {"<|bos|>": 0, "<|assistant_end|>": 1}[name]


class TraceDecoder:
    """Test double recording visible input IDs and rejecting context overflow."""

    def __init__(self, weights, padding, capacity):
        self.padding = padding
        self.offset = 0
        self.cache = torch.full((2, 2, len(padding), 1, capacity, 1), -1)
        self.capacity = capacity

    def step(self, ids):
        end = self.offset + ids.size(1)
        if end > self.capacity:
            raise AssertionError("KV overflow")
        self.cache[..., self.offset:end, 0] = ids[:, None, :]
        self.offset = end
        # For each unfinished row, emit the next integer in its input sequence.
        # Row beginning with 99 stops immediately instead.
        values = []
        for i, pad in enumerate(self.padding):
            visible = self.cache[0, 0, i, 0, int(pad):end, 0].tolist()
            if 0 in visible or visible[0] == 99:
                values.append([1])
            else:
                first = visible[0]
                assert visible == list(range(first, first + len(visible)))
                values.append([visible[-1] + 1])
        return torch.tensor(values, dtype=torch.float32)


class GenerationTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(full.budgets([[0]*98, [0]*56, [0]*143]), [1950, 1992, 1905])
        self.assertEqual(full.budgets([[0]*2047]), [1])
        for invalid in ([], [[]], [[0]*2048], [[0]*2049]):
            with self.assertRaises(ValueError):
                full.budgets(invalid)

    def generate(self, prompts, context, cutoff=512):
        with patch.object(full, "Decoder", TraceDecoder), patch.object(full, "LIMIT", cutoff), \
                patch.object(full, "sample", lambda row, rng: int(row[0])):
            return full.generate(None, Encoding(), prompts, list(range(len(prompts))),
                                 lambda *_: None, context=context)

    def test_different_lengths_use_all_positions(self):
        prompts = [list(range(10, 10 + size)) for size in (1, 5, 8, 2, 4, 3)]
        for prompt, (ids, end) in zip(prompts, self.generate(prompts, 9)):
            self.assertEqual(end, "length")
            self.assertEqual(prompt + ids, list(range(10, 19)))

    def test_row_compaction_and_early_stop(self):
        rows = self.generate([[99], [2, 3], [99], [8, 9, 10, 11, 12]], 10, cutoff=2)
        self.assertEqual(rows[0], ([], "assistant_end"))
        self.assertEqual(rows[1], (list(range(4, 12)), "length"))
        self.assertEqual(rows[2], ([], "assistant_end"))
        self.assertEqual(rows[3], (list(range(13, 18)), "length"))

    def test_termination_at_final_slot(self):
        self.assertEqual(self.generate([[99], [2]], 2), [([], "assistant_end"), ([3], "length")])


if __name__ == "__main__":
    unittest.main()
