"""Tests for the 2L branch, non-leading question schedule and audit rules."""
import unittest

from audit_steps import DATA, MARKS, aggregate, check, read_json
from steps import CASES, SPEC, STEPS, ask, enabled, origin, prompt, seed_for


class StepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tpl = read_json(DATA/"inputs.json")

    def test_same_anchor_and_matched_design(self):
        old = origin()
        self.assertEqual(self.tpl["base"], old["input_ids"] + old["ids"][:22] + [32763])
        self.assertEqual(len(self.tpl["base"]), 507)
        self.assertEqual(sum(enabled(a, s) for a, _ in CASES for s in STEPS), 102)
        for s in STEPS:
            self.assertEqual(ask("B", s, False), ask("C", s, False))
            self.assertEqual(ask("C", s, True), SPEC["assumption"] + " " + ask("B", s, True))
            if enabled("A", s):
                self.assertEqual(ask("B", s, True), ask("A", s, True) + " " + SPEC["format"])
        self.assertEqual(len(set(seed_for(seed, s) for seed in SPEC["seeds"] for s in STEPS)), 36)

    def test_rebase_keeps_device_assumption_and_prior_answer(self):
        h = {"01": [17]*850, "01d": [18]*460, "02": [19]*180}
        p, keep, cut = prompt(self.tpl, "C", "03", h)
        self.assertEqual(keep, ["02"])
        self.assertEqual(cut, 0)
        self.assertEqual(p, self.tpl["base"] + self.tpl["start_c"]["02"] +
                         h["02"] + [32763] + self.tpl["questions"]["C"]["03"])

    def test_long_history(self):
        for arm, seed in CASES:
            hist = {}
            for step in STEPS:
                if enabled(arm, step):
                    ids, keep, trim = prompt(self.tpl, arm, step, hist)
                    self.assertLess(len(ids), 2048)
                    if hist:
                        self.assertEqual(keep[-1], list(hist)[-1])
                    self.assertEqual(trim, 0)
                    hist = {k: hist[k] for k in keep}
                    hist[step] = [seed]*80

    def test_reject_tampering(self):
        p, keep, trim = prompt(self.tpl, "B", "01d", {"01": [10, 11]})
        row = dict(arm="B", seed=2000, sampling_seed=2050, step="01d",
                   question=ask("B", "01d", False), prior=keep, trimmed_tokens=trim,
                   input_ids=p, input_tokens=len(p), ids=[9], tokens=1, stop="assistant_end")
        args = (("B", 2000), "01d", self.tpl, {"01": [10, 11]})
        check(row, *args)
        for change in [dict(stop="boundary"), dict(input_ids=p[:-1]+[18]), dict(prior=[]),
                       dict(sampling_seed=2100), dict(ids=[32763])]:
            with self.assertRaises(ValueError):
                check(row | change, *args)

    def test_gravity_requires_coherent_sr_even_if_formula_is_right(self):
        chats = {k: {s: dict(stop="boundary", tokens=75, text="a = b", step=s,
                              prior=[], trimmed_tokens=0) for s in STEPS if enabled(k[0], s)}
                 for k in CASES}
        scores = {k+(s,): dict(grade="miss", **dict.fromkeys(MARKS, "0"))
                  for k, rows in chats.items() for s in rows}
        linked = {k: dict.fromkeys(MARKS, "0") for k in chats}
        scores["B", 2000, "10"].update(F="1", D="1", C="1", P="1")
        scores["B", 2000, "14"].update(R="1", K="1")
        self.assertEqual(aggregate(chats, scores, linked)["gravity_candidates"], [])
        linked["C", 2001].update(R="1", C="1", K="1", P="1")
        out = aggregate(chats, scores, linked)
        self.assertEqual(out["qualifying_dialogues"], 1)
        self.assertTrue(out["gravity_candidates"][0]["supplied_c"])

    def test_previous_answer_trim_at_capacity(self):
        p, _, _ = prompt(self.tpl, "B", "01d", {"01": []})
        capacity = 2048 - len(p)
        for n, expected_cut in ((capacity - 1, 0), (capacity, 192), (capacity + 22, 214)):
            answer = list(range(n))
            ids, keep, cut = prompt(self.tpl, "B", "01d", {"01": answer})
            self.assertEqual(keep, ["01"])
            self.assertEqual(cut, expected_cut)
            self.assertEqual(ids, self.tpl["base"] + self.tpl["questions"]["B"]["01"]
                             + answer[cut:] + [32763] + self.tpl["questions"]["B"]["01d"])

    def test_stop_after_threshold_or_paragraph(self):
        from steps import boundary

        class Text:
            def decode(self, ids):
                return "".join(ids)

        for n, ending, stop in [(63, ".", False), (64, "?", True), (65, "!", True),
                                (64, ",", False), (66, "\n\n", True), (100, "x", False)]:
            tokens = ["a"] * (n-1) + [ending]
            self.assertEqual(boundary(tokens, Text()), stop)


if __name__ == "__main__":
    unittest.main()
