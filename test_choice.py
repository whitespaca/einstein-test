import math
import unittest

from audit_choice import (ALL_MODES, DATA, answer, candidates, check, label_grade,
                          label_probabilities, read_json, summarize)
from basics import key as old_key, question, sampling_seed
from choice import (ITEMS, LETTERS, SEEDS, SPEC, ask, groups, key, options,
                    source, start, top_label)


class ComparisonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tpl = read_json(DATA/"inputs.json")
        cls.cases = [c for cs in groups().values() for c in cs]

    def test_distinct_questions_and_balanced_options(self):
        self.assertEqual(len(set(self.cases)), 36)
        self.assertEqual(len(set(old_key(source(*c)) for c in self.cases)), 36)
        self.assertEqual(set(SPEC["order"]), set(ITEMS))
        gold = ["4", "6", "4", "6", "d / v", "d / v", "2 * L / c", "2 * L / c", "2 * L / c"]
        for item, target in zip(SPEC["order"], gold, strict=True):
            self.assertCountEqual([answer(item, s) for s in SEEDS], LETTERS)
            for s in SEEDS:
                opts = options(item, s)
                self.assertEqual(len(set(opts)), 4)
                self.assertEqual(opts[LETTERS.index(answer(item, s))], target)
                free, mc = ask(item, s, "free"), ask(item, s, "mc")
                self.assertEqual(free, question(source(item, s)))
                self.assertEqual(free.rsplit(" Give ", 1)[0], mc.splitlines()[0])
                self.assertEqual(mc.splitlines()[1:-1], [f"{k}) {v}" for k, v in zip(LETTERS, opts)])

    def test_prefix_and_single_tokens(self):
        self.assertEqual(len(set(self.tpl["labels"].values())), 4)
        for q, s in self.cases:
            mc = start(self.tpl, q, s, "mc")
            r = start(self.tpl, q, s, "restricted")
            self.assertEqual(r["input_ids"], mc["input_ids"]+self.tpl["prefix"])
            self.assertEqual(mc["question"], r["question"])

    def test_restricted_score_and_ties(self):
        logits = dict(A=0, B=0, C=math.log(2), D=0)
        mass, probs = label_probabilities(dict(logits=logits, log_partition=math.log(100), id="x"))
        self.assertAlmostEqual(mass, .05)
        self.assertAlmostEqual(probs["C"], .4)
        self.assertEqual(top_label(logits), "C")
        self.assertIsNone(top_label(dict.fromkeys(LETTERS, 1)))

    def test_tampered_seed_label_or_prompt(self):
        item, seed = self.cases[0]
        row = start(self.tpl, item, seed, "mc")
        row.update(ids=[65], tokens=1, stop="assistant_end", text="A",
                   sampling_seed=sampling_seed(source(item, seed)))
        check(row, self.tpl, item, seed, "mc")
        for change in (dict(input_ids=row["input_ids"][1:]), dict(sampling_seed=0),
                       dict(question=""), dict(stop="boundary")):
            with self.assertRaises(ValueError):
                check(row | change, self.tpl, item, seed, "mc")
        r = start(self.tpl, item, seed, "restricted")
        r.update(prefix=SPEC["prefix"], logits=dict(A=1, B=2, C=0, D=0), log_partition=7.0,
                 ids=[self.tpl["labels"]["B"]], stop="restricted", selected="B", tokens=1, text=" B")
        check(r, self.tpl, item, seed, "restricted")
        with self.assertRaises(ValueError):
            check(r | {"selected": "A"}, self.tpl, item, seed, "restricted")

    def test_fixed_letter_and_no_spurious_free_advance(self):
        rows = {}
        grades = {}
        for mode in ALL_MODES:
            for q, s in self.cases:
                ref = key(mode, q, s)
                rows[ref] = dict(item=q, seed=s, mode=mode, id=ref, tokens=1, text="A",
                                 logits=dict(A=1, B=0, C=0, D=0), log_partition=8, stop="assistant_end")
                selection = "A" if mode == "restricted" else ""
                grades[ref] = dict(selection=selection, grade=label_grade(rows[ref], selection))
        out = summarize(rows, grades)
        restricted = out["modes"]["restricted"]["total"]
        self.assertEqual(restricted["correct"], 9)
        self.assertEqual(restricted["all_four_correct"], 0)
        self.assertAlmostEqual(restricted["mean_gold_probability"], .25)
        self.assertEqual(out["modes"]["mc"]["total"]["valid"], 0)
        self.assertEqual(len(candidates(rows, grades)), 2)
        grades["free-clock-2003"]["grade"] = "ok"
        grades["free-carriage-2003"]["grade"] = "ok"
        self.assertEqual(len(candidates(rows, grades)), 3)


if __name__ == "__main__":
    unittest.main()
