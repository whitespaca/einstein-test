import copy
import unittest

from audit_dialogue import DATA, aggregate, check_row, read_json
from dialogue import CONTEXT, QUESTIONS, SENTENCE, context, plan, source_answer


class ConversationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = read_json(DATA / "inputs.json")
        cls.source = source_answer()["ids"]

    def test_pairing_and_anchor(self):
        self.assertEqual(len(set(plan())), 8)
        for start, style, seed in plan():
            ids, trace = context(self.template, self.source, start, style, [])
            n = 561 if start == "anchor" else 654
            self.assertEqual(ids[143:143+n], self.source[:n])
            self.assertEqual(ids[143+n:143+n+2], [32763, 32760])
            self.assertEqual(ids[-2:], [32761, 32762])
            self.assertEqual(trace["source_span"], [0, n])
            self.assertEqual(len(ids), n + (192 if style == "focused" else 162))

    def test_full_history_when_it_fits(self):
        history = [[17, 18], [19, 20]]
        ids, trace = context(self.template, self.source, "anchor", "focused", history)
        expected = self.template["initial"] + self.source[:561] + [32763]
        for question, answer in zip(self.template["turns"]["focused"], history):
            expected += question + answer + [32763]
        self.assertEqual(ids, expected + self.template["turns"]["focused"][2])
        self.assertEqual(trace["prior_turns"], [1, 2])

    def test_context_reduction_preserves_last_reply(self):
        history = [[23]*640, [24]*680]
        ids, trace = context(self.template, self.source, "complete", "focused", history)
        self.assertLess(len(ids), CONTEXT)
        self.assertEqual(trace["source_span"], [528, 561])
        self.assertEqual(ids[143:176], self.source[SENTENCE])
        self.assertEqual(trace["prior_turns"], [2])
        suffix = history[-1] + [32763] + self.template["turns"]["focused"][2]
        self.assertEqual(ids[-len(suffix):], suffix)
        self.assertEqual(trace["trimmed_tokens"], 0)

    def test_rejects_misattributed_input(self):
        key = ("anchor", "generic", 1901)
        ids, keep = context(self.template, self.source, *key[:2], [])
        row = dict(start=key[0], style=key[1], seed=1901, turn=1, sampling_seed=1901,
                   question=QUESTIONS[key[1]][0], **keep, input_tokens=len(ids), input_ids=ids,
                   tokens=1, ids=[18], stop="assistant_end")
        check_row(row, key, 1, ids, keep)
        bad = copy.deepcopy(row)
        bad["input_ids"][200] += 1
        with self.assertRaises(ValueError):
            check_row(bad, key, 1, ids, keep)

    def test_no_automatic_combination(self):
        key = ("anchor", "generic", 1901)
        chats = {key: [dict(tokens=1, turn=t, prior_turns=list(range(1, t)),
                            stop="assistant_end", source_span=[0, 561], trimmed_tokens=0)
                       for t in (1, 2, 3)]}
        separate = {key + (t,): dict(zip("RCKP", flags))
                    for t, flags in enumerate(("1100", "0011", "0000"), 1)}
        combined = {key: dict.fromkeys("RCKP", "0")}
        self.assertEqual(aggregate(chats, separate, combined)["qualifying_dialogues"], 0)
        combined[key] = dict.fromkeys("RCKP", "1")
        self.assertEqual(aggregate(chats, separate, combined)["qualifying_dialogues"], 1)
        combined[key] = dict.fromkeys("RCKP", "0")
        separate[key+(2,)] = dict.fromkeys("RCKP", "1")
        self.assertEqual(aggregate(chats, separate, combined)["qualifying_dialogues"], 1)


if __name__ == "__main__":
    unittest.main()
