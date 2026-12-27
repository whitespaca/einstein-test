import unittest
from unittest.mock import patch

from audit import CRITERIA, summarize, verdict
from experiment import PROMPTS, plan, prompt_ids


class ProtocolTest(unittest.TestCase):
    def test_design(self):
        self.assertEqual(len(set(plan("base"))), 16)
        self.assertEqual(len(set(plan("v11"))), 16)
        self.assertEqual(sum(g == "open" for g, *_ in plan("base")), 16)
        self.assertEqual(sum(g == "open" for g, *_ in plan("v11")), 8)
        self.assertTrue(all(g != "followup" for n in ("base", "v11") for g, *_ in plan(n)))

    def test_prompt_scope(self):
        class Encoder:
            def encode_single_token(self, name):
                return name

            def encode_ordinary(self, text):
                return [text]

        text = PROMPTS["open"]["wave"]
        self.assertEqual(prompt_ids(Encoder(), "base", "open", "wave"),
                         ["<|bos|>", "Question.—" + text + "\n\nAnswer.—"])
        self.assertEqual(prompt_ids(Encoder(), "v11", "open", "wave"),
                         ["<|bos|>", "<|user_start|>", text, "<|user_end|>", "<|assistant_start|>"])

    def test_gate_excludes_hinted_answers_and_partial_results(self):
        passed = dict.fromkeys(CRITERIA, 1)
        self.assertTrue(verdict("open", passed))
        self.assertFalse(verdict("guided", passed))
        for c in CRITERIA:
            self.assertFalse(verdict("open", {**passed, c: 0}))

    def test_review_coverage_and_quotes(self):
        keys = [("base", "open", "optics", s) for s in (1900, 1901)]
        rows = {key: dict(text="example", tokens=1, stop="bos") for key in keys}
        reviews = [dict(model=k[0], group=k[1], question=k[2], seed=k[3], quote="example",
                        reason_ko="테스트", R=i, C=i, K=1-i, P=1-i) for i, k in enumerate(keys)]
        self.assertFalse(summarize(rows, reviews)["qualifying_open_samples"])
        for bad in (reviews[:1], reviews * 2, [dict(reviews[0], quote="missing"), reviews[1]]):
            with self.assertRaises(ValueError):
                summarize(rows, bad)


class InferenceTest(unittest.TestCase):
    def test_padding_and_incremental_decode(self):
        import torch
        import model

        torch.set_num_threads(1)
        gen = torch.Generator().manual_seed(7)

        def tensor(*shape):
            return (torch.randn(shape, generator=gen) * 0.1).bfloat16()

        weights = {"resid_lambdas": torch.ones(2), "x0_lambdas": torch.full((2,), 0.1),
                   "transformer.wte.weight": tensor(64, 32), "lm_head.weight": tensor(64, 32),
                   "value_embeds.1.weight": tensor(64, 32),
                   "transformer.h.1.attn.ve_gate.weight": tensor(2, 32)}
        for i in range(2):
            p = f"transformer.h.{i}."
            for name in ("c_q", "c_k", "c_v", "c_proj"):
                weights[p + "attn." + name + ".weight"] = tensor(32, 32)
            weights[p + "mlp.c_fc.weight"] = tensor(128, 32)
            weights[p + "mlp.c_proj.weight"] = tensor(32, 128)
        with patch.multiple(model, LAYERS=2, HEADS=2, DIM=16, WIDTH=32):
            dec = model.Decoder(weights, torch.tensor([0, 2]), 6)
            first = dec.step(torch.tensor([[1, 2, 3, 4], [8, 9, 1, 2]]))[1]
            second = dec.step(torch.tensor([[5], [3]]))[1]
            for actual, prefix in ((first, [1, 2]), (second, [1, 2, 3])):
                full = model.Decoder(weights, torch.tensor([0]), 6)
                expected = full.step(torch.tensor([prefix]))[0]
                torch.testing.assert_close(actual, expected, rtol=0.02, atol=0.03)

    def test_sampler_repeatability(self):
        import torch
        from run import sample
        logits = torch.arange(128, dtype=torch.float32) / 50

        def draw():
            rng = torch.Generator().manual_seed(1900)
            return [sample(logits, rng) for _ in range(100)]

        self.assertEqual(draw(), draw())
        self.assertGreaterEqual(min(draw()), len(logits) - 50)


if __name__ == "__main__":
    unittest.main()
