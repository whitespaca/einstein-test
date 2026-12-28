import unittest

from audit_basics import DATA, aggregate, check, read_json
from basics import (LIMIT, MINIMUM, SEEDS, key, parents, plan, prompt, question, reason,
                    sampling_seed)


class BasicExperiments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tpl = read_json(DATA/"inputs.json")
        cls.cases = [case for cases in plan().values() for case in cases]

    def test_matched_seeds_and_questions(self):
        self.assertEqual(len(set(self.cases)), 60)
        self.assertEqual(len(self.cases), 60)
        for s in SEEDS:
            for g in ("a", "b"):
                self.assertEqual(sampling_seed(("divide", g, s)), sampling_seed(("number", g, s)))
                for q in ("symbol", "clock", "given"):
                    self.assertEqual(question((q, g, s)), question((q, "fresh", s)))
                    self.assertEqual(sampling_seed((q, g, s)), sampling_seed((q, "fresh", s)))
                self.assertEqual(parents(("clock", g, s)), parents(("given", g, s)))
                self.assertEqual(sampling_seed(("clock", g, s)), sampling_seed(("given", g, s)))
                extra = " The pulse travels a total distance 2 L in one tick."
                self.assertEqual(question(("given", g, s)).replace(extra, ""), question(("clock", g, s)))

    def test_forks_keep_every_token_but_never_see_each_other(self):
        history = {}
        tpl = self.tpl
        for i, case in enumerate(self.cases):
            ids = prompt(case, tpl, history)
            q, g, s = case
            before = [tpl["bos"]]
            if g != "fresh" and q in ("symbol", "clock", "given"):
                prior = ["number"] if q == "symbol" else ["number", "symbol"]
                for name in prior:
                    old = history[f"{name}-{g}-{s}"]
                    before += tpl["questions"][old["question"]] + old["ids"] + [tpl["end"]]
            self.assertEqual(ids, before + tpl["questions"][question(case)])
            self.assertLessEqual(len(ids)+LIMIT, 2048)
            history[key(case)] = dict(question=question(case), ids=[i+100]*LIMIT)

    def test_reply_boundary_and_repetition(self):
        class Text:
            def decode(self, ids):
                return "".join(ids)

        for n, last, expected in [(MINIMUM-1, ".", None), (MINIMUM, ".", "boundary"),
                                  (MINIMUM, "\n\n", "boundary"), (LIMIT-1, "·", None),
                                  (LIMIT, "·", "length"), (LIMIT, "?", "boundary")]:
            self.assertEqual(reason(["a"]*(n-1)+[last], Text()), expected)

    def test_wrong_parent_seed_or_end(self):
        case = ("symbol", "a", 2000)
        hist = {"number-a-2000": dict(question=question(("number", "a", 2000)), ids=[23])}
        ids = prompt(case, self.tpl, hist)
        row = dict(id=key(case), task="symbol", group="a", seed=2000, sampling_seed=2100,
                   question=question(case), prior=["number-a-2000"], input_ids=ids,
                   input_tokens=len(ids), ids=[13], tokens=1, stop="assistant_end")
        check(row, case, self.tpl, hist)
        for change in [dict(prior=["number-b-2000"]), dict(input_ids=ids[1:]),
                       dict(stop="boundary"), dict(sampling_seed=2000), dict(ids=[32763])]:
            with self.assertRaises(ValueError):
                check(row | change, case, self.tpl, hist)

    def test_progression_not_gated_by_carriage_or_given_answer(self):
        rows = {key(c): dict(task=c[0], group=c[1], text="No", tokens=1, stop="assistant_end")
                for c in self.cases}
        grades = {ref: {"grade": "miss"} for ref in rows}
        for name in ("clock-a-2000", "given-a-2001", "given-fresh-2002",
                     "symbol-a-2001", "number-a-2001", "carriage-fresh-2003"):
            grades[name]["grade"] = "ok"
        grades["clock-b-2002"]["grade"] = "partial"
        result = aggregate(rows, grades)
        self.assertEqual(result["complete_sequences"], {"clock": 0, "given": 1})
        self.assertEqual(result["groups"]["fresh_given"]["n"], 4)
        self.assertEqual(result["total"]["n"], 60)
        self.assertEqual(result["paired_comparisons"]["clock_vs_given"],
                         dict(both=0, first_only=1, second_only=1, neither=6))
        self.assertEqual(set(result["eligible_for_dilation"]),
                         {"clock-a-2000", "given-a-2001", "given-fresh-2002"})


    def test_check_assistant_prefix(self):
        case = ("divide", "a", 2000)
        ids = prompt(case, self.tpl, {})
        suffix = [324, 108]
        row = dict(id=key(case), task="divide", group="a", seed=2000, sampling_seed=2000,
                   question=question(case), prior=[], input_ids=ids+suffix,
                   input_tokens=len(ids)+2, ids=[13], tokens=1, stop="assistant_end")
        check(row, case, self.tpl, {}, prefix_ids=suffix)
        for bad in [[], [324], suffix[::-1]]:
            with self.assertRaises(ValueError):
                check(row, case, self.tpl, {}, prefix_ids=bad)

    def test_numeric_control_is_separate(self):
        from audit_basics_prefix import summary
        data = {key(c):dict(task=c[0], tokens=5, stop="boundary") for c in plan()["numbers"]}
        base = {k:dict(grade="miss") for k in data}
        new = {k:dict(grade="ok" if k.startswith("divide-") else "partial") for k in data}
        result = summary(data, new, base)
        self.assertEqual(result["responses"], 16)
        self.assertEqual(result["groups"]["divide"]["changes"], {"miss_to_ok": 8})
        self.assertEqual(result["groups"]["number"]["partial"], 8)
        self.assertTrue(all(x["grade"] == "miss" for x in base.values()))

if __name__ == "__main__":
    unittest.main()
