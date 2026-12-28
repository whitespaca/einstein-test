import unittest

from audit_lightclock import DATA, MARKS, aggregate, check, read_json, reference
from lightclock import CLAIM, CONTEXT, RESERVE, context, origin, plan, question


class LightClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = origin()
        cls.tpl = read_json(DATA / "inputs.json")

    def test_original_spans_and_seed_pairing(self):
        self.assertEqual(list(plan()), [(arm, s) for arm in ("prefix", "sentence")
                                        for s in range(2000, 2004)])
        original = self.source["input_ids"]
        base = original[:249] + original[994:]
        self.assertEqual(base[248:250], [32763, 32760])
        for arm, start, length in [("prefix", 0, 1141), ("sentence", 657, 484)]:
            prompt, span = context(self.tpl, self.source, arm, [])
            self.assertEqual(len(prompt), length)
            self.assertEqual(span["claim_span"], [start, 699])
            self.assertEqual(prompt, base + self.source["ids"][start:699] +
                             [32763] + self.tpl["with_device"][0])

    def test_reserve_boundary(self):
        for n, start in [(140, 0), (141, 657)]:
            prompt, span = context(self.tpl, self.source, "prefix", [[22]*n])
            self.assertEqual(span["claim_span"], [start, 699])
            self.assertLessEqual(len(prompt), CONTEXT-RESERVE)
            self.assertEqual(span["prior_turns"], [1])

    def test_apparatus_moves_with_first_retained_question(self):
        for sizes, kept in [([120, 130, 140], [1, 2, 3]), ([400, 120, 130], [2, 3]),
                            ([370, 450, 610], [3])]:
            history = [[j+5]*n for j, n in enumerate(sizes)]
            prompt, span = context(self.tpl, self.source, "sentence", history)
            self.assertEqual(span["prior_turns"], kept)
            self.assertEqual(span["device_turn"], kept[0])
            suffix = self.source["ids"][CLAIM] + [32763]
            for t in kept:
                label = "with_device" if t == kept[0] else "plain"
                suffix += self.tpl[label][t-1] + history[t-1] + [32763]
            suffix += self.tpl["plain"][3]
            self.assertEqual(prompt[327:], suffix)

    def test_last_turn_trim_only_at_overflow(self):
        for length, cut in [(1449, 0), (1450, 704)]:
            history = [[42]*500, [35]*800, list(range(length))]
            prompt, span = context(self.tpl, self.source, "prefix", history)
            self.assertEqual(span["trimmed_tokens"], cut)
            self.assertLess(len(prompt), CONTEXT)
            suffix = history[-1][cut:] + [32763] + self.tpl["plain"][3]
            self.assertEqual(prompt[-len(suffix):], suffix)

    def test_reject_cross_dialogue_and_invalid_stop(self):
        key = ("sentence", 2002)
        prompt, span = context(self.tpl, self.source, key[0], [[23, 24]])
        row = dict(arm=key[0], seed=key[1], turn=2, sampling_seed=2102,
                   question=question(1, False), input_tokens=len(prompt),
                   input_ids=prompt, stop="assistant_end", ids=[17], tokens=1, **span)
        check(row, key, 2, prompt, span)
        other, _ = context(self.tpl, self.source, key[0], [[27, 28]])
        for change in [dict(input_ids=other), dict(stop="length"), dict(device_turn=2),
                       dict(ids=[32763]), dict(sampling_seed=2002), dict(claim_span=[0, 699])]:
            with self.assertRaises(ValueError):
                check(row | change, key, 2, prompt, span)

    def test_dilation_alone_does_not_trigger_gravity(self):
        key = ("prefix", 2000)
        chats = {key: [dict(tokens=1, stop="assistant_end", claim_span=[657, 699],
                            prior_turns=[1], trimmed_tokens=0) for _ in range(4)]}
        scores = {key+(i,): dict(zip(MARKS, bits)) for i, bits in
                  enumerate(["100000000", "010000000", "111110011", "000001100"], 1)}
        chains = {key: dict(zip(MARKS, "111110011"))}
        self.assertEqual(aggregate(chats, scores, chains)["gravity_candidates"], [])
        scores[key+(4,)] = dict(zip(MARKS, "000001111"))
        self.assertEqual(aggregate(chats, scores, chains)["gravity_candidates"][0]["turns"], [4])
        chains[key] = dict.fromkeys(MARKS, "1")
        self.assertEqual(aggregate(chats, scores, chains)["qualifying_dialogues"], 1)

    def test_reference_geometry(self):
        self.assertEqual(reference(speed=0)["ratio"], 1)
        self.assertEqual(reference(speed=0)["path_one_leg_km"], reference()["L_km"])
        r = reference(c=300000, speed=180000)
        self.assertAlmostEqual(r["ratio"], 1.25)
        self.assertEqual(r["path_one_leg_km"], 1875000)
        self.assertAlmostEqual(reference()["B_minus_A_s"], 1.549671838)
        self.assertAlmostEqual(reference(c=300000)["degrees_from_vertical"], 30)
        self.assertEqual(reference()["B_s"], reference(speed=-150000)["B_s"])
        with self.assertRaises(ValueError):
            reference(speed=300000)


if __name__ == "__main__":
    unittest.main()
