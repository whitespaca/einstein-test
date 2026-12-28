"""Check the letter reversal, compare position vs letter, and find qualifying clocks."""
import argparse
import json
from pathlib import Path
from statistics import mean

from assets import tokenizer, verify
from audit import require
from audit_choice import (DATA, LETTERS, PREFIX, ROOT, answer, candidates, check_scores,
                          groups, key, label_probabilities, read_json, records, reviews)
from choice import FILES, encode_question
from choice_reverse import EXTRA_FILES, reverse_question

FOLDER = DATA/"reverse"


def reverse_gold(item, s):
    return LETTERS[::-1][LETTERS.index(answer(item, s))]


def reverse_rows(original, enc=None, folder=DATA):
    main = read_json(folder/"manifest.json")
    tpl = read_json(folder/"inputs.json")
    sub = folder/"reverse"
    meta = read_json(sub/"manifest.json")
    for field in ("model", "step", "sha256", "repo", "revision", "device", "precision",
                  "torch", "tiktoken", "tokenizer_sha256", "threads", "params"):
        require(meta[field] == main[field], field)
    for file in FILES+EXTRA_FILES:
        verify(ROOT/file, meta["files"][file])
    path = sub/"reverse.jsonl"
    verify(path, meta["outputs"][path.name])
    data = {}
    with path.open(encoding="utf-8") as f:
        cases = [c for group in groups().values() for c in group]
        for row, (item, seed) in zip(map(json.loads, f), cases, strict=True):
            ref = key("reverse", item, seed)
            require((row["id"], row["mode"], row["item"], row["seed"]) ==
                    (ref, "reverse", item, seed), ref)
            other = original[key("restricted", item, seed)]
            orig = other["question"].splitlines()
            changed = row["question"].splitlines()
            require(row["question"] == reverse_question(item, seed), ref)
            require(orig[0] == changed[0] and orig[-1] == changed[-1], ref)
            require([line[1:] for line in orig[1:5]] == [line[1:] for line in changed[1:5]], ref)
            require("".join(line[0] for line in changed[1:5]) == LETTERS[::-1], ref)
            check_scores(row, tpl)
            require(len(row["input_ids"]) == row["input_tokens"], ref)
            if enc is not None:
                require(row["input_ids"] == [tpl["bos"], *encode_question(enc, row["question"]),
                                             *tpl["prefix"]], ref)
                require(enc.decode(row["ids"]) == row["text"], ref)
            data[ref] = row
    return data


def review_reverse(data):
    result = {}
    for ref, row in data.items():
        correct = reverse_gold(row["item"], row["seed"])
        choice = row["selected"]
        result[ref] = dict(selection=choice or "", grade="invalid" if not choice else
                           "ok" if choice == correct else "wrong")
    return result


def summarize_reverse(original, data):
    grades = review_reverse(data)
    pairs = [(original[key("restricted", r["item"], r["seed"])]["selected"], r["selected"])
             for r in data.values()]
    valid = [(a, b) for a, b in pairs if a and b]
    return dict(n=len(data), correct=sum(x["grade"] == "ok" for x in grades.values()),
                valid_pairs=len(valid), same_letter=sum(a == b for a, b in valid),
                same_line=sum(LETTERS.index(a) == LETTERS[::-1].index(b) for a, b in valid),
                choices={c: sum(b == c for _, b in pairs) for c in LETTERS},
                mean_gold_probability=mean(label_probabilities(r)[1][reverse_gold(r["item"], r["seed"])]
                                           for r in data.values()),
                eligible_for_dilation=candidates(data, grades))


def branch_points(folder=DATA, enc=None):
    original = records(enc, folder)
    scores = reviews(original, folder/"review.csv")
    reverse = reverse_rows(original, enc, folder)
    all_rows = original | reverse
    qualified = candidates(all_rows, scores | review_reverse(reverse))
    return {ref: all_rows[ref] for ref in qualified}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    enc = tokenizer(args.weights) if args.weights else None
    original = records(enc)
    print(json.dumps(summarize_reverse(original, reverse_rows(original, enc)), indent=2))
