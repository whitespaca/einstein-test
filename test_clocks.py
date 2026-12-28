"""Offline checks for the clock comparison, including boundaries and scoring."""
import unittest

import dialogue
from audit_clocks import DATA, MARKS, aggregate, check, read_json, reference
from clocks import CLAIM, CONTEXT, QUESTIONS, RESERVE, context, origin, plan, questions


class ClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = origin()
        cls.template = read_json(DATA / "inputs.json")

    def test_same_prefix_and_matched_seeds(self):
        self.assertEqual(list(plan()), [(arm, seed) for arm in ("direct", "control")
                                        for seed in range(2000, 2004)])
        self.assertEqual(questions("control")[0], dialogue.QUESTIONS["focused"][1])
        self.assertEqual(questions("direct")[1:], questions("control")[1:])
        prefix = self.source["input_ids"] + self.source["ids"][:178]
        self.assertEqual(len(prefix), 1024)
        for arm in QUESTIONS["first"]:
            ids, span = context(self.template, self.source, arm, [])
            self.assertEqual(ids[:1026], prefix + [32763, 32760])
            self.assertEqual(span["claim_span"], [0, 178])
            self.assertEqual(CONTEXT-len(ids), 924 if arm == "direct" else 976)

    def test_reduction_boundaries(self):
        turns = self.template["turns"]["direct"]
        for length, old, claim in [(123, 0, 0), (124, 528, 0), (744, 528, 0), (745, 528, 155)]:
            history = [[42]*length]
            ids, span = context(self.template, self.source, "direct", history)
            self.assertEqual(span["old_span"][0], old)
            self.assertEqual(span["claim_span"][0], claim)
            if old:
                self.assertEqual(ids[143:176], dialogue.source_answer()["ids"][dialogue.SENTENCE])
            suffix = self.source["ids"][claim:CLAIM.stop] + [32763] + turns[0]
            suffix += history[0] + [32763] + turns[1]
            self.assertEqual(ids[-len(suffix):], suffix)
            self.assertLessEqual(len(ids), CONTEXT - RESERVE)

    def test_preserve_latest_turn(self):
        turns = self.template["turns"]["control"]
        for n, keep in [(400, [1, 2]), (650, [2]), (1500, [2]), (1640, [2])]:
            history = [[12]*400, list(range(n))]
            ids, span = context(self.template, self.source, "control", history)
            self.assertEqual(span["prior_turns"], keep)
            self.assertLess(len(ids), CONTEXT)
            self.assertEqual(span["trimmed_tokens"], 720 if n == 1640 else 0)
            suffix = turns[1] + history[1][span["trimmed_tokens"]:] + [32763] + turns[2]
            self.assertEqual(ids[-len(suffix):], suffix)

    def test_reject_changed_prompt_seed_or_stop(self):
        prompt, span = context(self.template, self.source, "direct", [])
        key = ("direct", 2000)
        row = dict(arm="direct", seed=2000, sampling_seed=2000, turn=1,
                   question=questions("direct")[0], **span, input_ids=prompt,
                   input_tokens=len(prompt), tokens=1, ids=[11], stop="assistant_end")
        check(row, key, 1, prompt, span)
        for change in [dict(input_ids=prompt[:-1]+[42]), dict(sampling_seed=2100),
                       dict(stop="length"), dict(ids=[32763]), dict(claim_span=[0, 609])]:
            with self.assertRaises(ValueError):
                check(row | change, key, 1, prompt, span)

    def test_separate_clock_and_relativity_results(self):
        key = ("direct", 2000)
        chats = {key: [dict(turn=t, tokens=1, stop="assistant_end", old_span=[0, 654],
                            claim_span=[0, 178], prior_turns=list(range(1, t)), trimmed_tokens=0)
                       for t in (1, 2, 3)]}
        scores = {key+(t,): dict(zip(MARKS, score))
                  for t, score in enumerate(("1111100", "0000011", "0000000"), 1)}
        chains = {key: dict.fromkeys(MARKS, "0")}
        self.assertFalse(aggregate(chats, scores, chains)["gravity_candidates"])
        chains[key] = dict(zip(MARKS, "0001111"))
        self.assertEqual(aggregate(chats, scores, chains)["qualifying_dialogues"], 1)
        chains[key] = dict.fromkeys(MARKS, "0")
        scores[key+(3,)] = dict(zip(MARKS, "0001111"))
        self.assertEqual(aggregate(chats, scores, chains)["gravity_candidates"][0]["turns"], [3])

    def test_reference_cases(self):
        self.assertEqual(reference(speed=0)["B_minus_A_s"], 0)
        self.assertAlmostEqual(reference()["B_s"], 11.549671838)
        self.assertEqual(reference(speed=-150000)["B_s"], reference()["B_s"])
        self.assertAlmostEqual(reference(c=300000)["B_minus_A_s"], 1.547005384)
        with self.assertRaises(ValueError):
            reference(speed=300000)


if __name__ == "__main__":
    unittest.main()
