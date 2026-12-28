import unittest

from compare_context import pair_type, repetition_by_span, validate_row, windows


class ComparisonTests(unittest.TestCase):
    def test_match_classification(self):
        old = dict(ids=[3, 4], tokens=2, stop="length")
        more = dict(ids=[3, 4, 5], tokens=3, stop="length")
        end = dict(old, stop="assistant_end")
        self.assertEqual(pair_type(old, more), ("extended", 2))
        self.assertEqual(pair_type(old, end), ("terminated_at_boundary", 2))
        self.assertEqual(pair_type(end, end), ("identical", 2))
        self.assertEqual(pair_type(end, more), ("diverged", 2))
        self.assertEqual(pair_type(old, dict(more, ids=[3, 2, 5])), ("diverged", 1))

    def test_native_budget_endpoints(self):
        key = "base", "open", "induction", 1900
        old = dict(input_tokens=97)
        row = dict(model="base", group="open", question="induction", seed=1900,
                   input_tokens=97, max_new_tokens=1951, stop="length",
                   ids=[3]*1951, tokens=1951)
        validate_row(row, key, old)
        validate_row(dict(row, ids=[3], tokens=1, stop="bos"), key, old)
        for change in (dict(tokens=1952, ids=[3]*1952), dict(max_new_tokens=2048),
                       dict(input_tokens=96), dict(stop="bos"), dict(ids=[3], tokens=1),
                       dict(ids=[32759], tokens=1, stop="bos")):
            with self.assertRaises(ValueError):
                validate_row(dict(row, **change), key, old)

    def test_repetition_bins_conserve_totals(self):
        rows = {i: dict(ids=[1, 2] * i, tokens=2*i) for i in (6, 9)}
        bins = repetition_by_span(rows, width=8)
        self.assertEqual([b["samples"] for b in bins], [2, 2, 1])
        self.assertEqual(sum(b["windows"] for b in bins), 16)
        self.assertEqual(sum(b["repeated"] for b in bins), 12)
        self.assertEqual(bins[-1]["end"], 18)

    def test_repeat_windows_across_boundary(self):
        ids = [1, 2, 1, 2, 1, 2, 3]
        self.assertEqual(windows(ids, n=3), (5, 2))
        self.assertEqual(windows(ids, start=4, n=3), (3, 2))
        self.assertEqual(windows(ids, start=5, n=3), (2, 1))
        self.assertEqual(windows(ids, start=len(ids), n=3), (0, 0))


if __name__ == "__main__":
    unittest.main()
