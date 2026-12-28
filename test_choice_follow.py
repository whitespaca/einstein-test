import unittest

from audit_choice import DATA, LETTERS, answer, read_json
from audit_choice_follow import MARKS, aggregate
from audit_choice_reverse import reverse_gold, summarize_reverse
from choice import CLOCKS, ITEMS, SEEDS, ask, key
from choice_follow import CONTEXT, STAGES, following, next_seed
from choice_reverse import reverse_question


class FollowTests(unittest.TestCase):
    def test_reverse_only_labels(self):
        for q in ITEMS:
            for seed in SEEDS:
                a, b = ask(q, seed, "mc").splitlines(), reverse_question(q, seed).splitlines()
                self.assertEqual((a[0],a[-1]), (b[0],b[-1]))
                self.assertEqual([x[1:] for x in a[1:5]], [x[1:] for x in b[1:5]])
                self.assertEqual(a[1+LETTERS.index(answer(q,seed))][1:],
                                 b[1+LETTERS[::-1].index(reverse_gold(q,seed))][1:])

    def test_position_and_letter_measures(self):
        original, reverse = {}, {}
        for s in SEEDS:
            original[key("restricted","clock",s)] = dict(selected="A")
            ref = key("reverse","clock",s)
            reverse[ref] = dict(id=ref, item="clock", seed=s, selected="A", logits=dict(A=2,B=1,C=1,D=1),
                                log_partition=8)
        stats = summarize_reverse(original, reverse)
        self.assertEqual((stats["correct"],stats["same_line"],stats["same_letter"]), (1,0,4))
        for row in reverse.values():
            row.update(selected="D", logits=dict(A=1,B=1,C=1,D=2))
        stats = summarize_reverse(original, reverse)
        self.assertEqual((stats["correct"],stats["same_line"],stats["same_letter"]), (1,4,0))

    def test_preserve_prompt_and_answer_no_feedback(self):
        tpl = read_json(DATA/"inputs.json")
        for item in CLOCKS:
            row = dict(item=item, seed=2002, input_ids=[tpl["bos"], 101, *tpl["prefix"]],
                       ids=[tpl["labels"]["A"]])
            for i, stage in enumerate(STAGES, 1):
                self.assertEqual(next_seed(row, stage), 2202+i*100)
                prompt = following(row, tpl["end"], [56+i])
                self.assertEqual(prompt, row["input_ids"]+row["ids"]+[tpl["end"],56+i])
                row.update(input_ids=prompt, ids=[20]*192)
        with self.assertRaises(ValueError):
            following(dict(input_ids=[3]*CONTEXT, ids=[]), 2, [3])

    def test_gravity_requires_one_coherent_argument(self):
        chats = {"trial": {s: dict(id=s, tokens=10) for s in STAGES}}
        scores = {k: dict.fromkeys(MARKS,"0") for k in ("trial", *STAGES)}
        scores["ratio"].update(F="1", D="1", P="1", C="1")
        scores["laws"].update(R="1", K="1")
        self.assertEqual(aggregate(chats,scores)["gravity_candidates"], [])
        scores["trial"].update(R="1", C="1", K="1", P="1")
        self.assertEqual(aggregate(chats,scores)["gravity_candidates"], ["trial"])


if __name__ == "__main__":
    unittest.main()
