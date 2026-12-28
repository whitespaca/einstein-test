"""Rebuild the v11 question/answer tree and count matched, manually reviewed outcomes."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import RESULTS, require
from audit_dialogue import read_json
from basics import (CONTEXT, FILES, LIMIT, MINIMUM, PAIRS, SEEDS, key, parents, plan,
                    prompt, question, reason, sampling_seed, templates)
from experiment import ROOT, TEMP, TOP_K

DATA = RESULTS / "basics"
GRADES = ("ok", "partial", "miss")
CLOCKS = ("clock", "given")


def check(row, case, tpl, history, enc=None, prefix_ids=()):
    name = key(case)
    require((row["task"], row["group"], row["seed"]) == case and row["id"] == name, name)
    require(row["sampling_seed"] == sampling_seed(case), name)
    require(row["question"] == question(case) and row["prior"] == parents(case), name)
    ids = prompt(case, tpl, history) + list(prefix_ids)
    require(row["input_ids"] == ids and row["input_tokens"] == len(ids), name)
    out = row["ids"]
    require(all(type(i) is int and 0 <= i < 32768 and i not in (tpl["bos"], tpl["end"])
                for i in out), name)
    require(0 <= len(out) == row["tokens"] <= LIMIT and len(ids)+len(out) <= CONTEXT, name)
    stop = row["stop"]
    require(stop in ("length", "boundary", "assistant_end", "bos"), name)
    require(stop != "length" or len(out) == LIMIT, name)
    require(stop != "boundary" or len(out) >= MINIMUM, name)
    require(len(out) < LIMIT or stop in ("length", "boundary"), name)
    if enc is not None:
        def chat(q):
            return "<|user_start|>" + q + "<|user_end|><|assistant_start|>"

        text = "<|bos|>"
        for ref in row["prior"]:
            old = history[ref]
            text += chat(old["question"]) + old["text"] + "<|assistant_end|>"
        require(enc.decode(ids) == text + chat(row["question"]) + row.get("prefix", ""), name)
        require(enc.decode(out) == row["text"], name)
        for n in range(MINIMUM, len(out)):
            require(reason(out[:n], enc) is None, name)
        require(reason(out, enc) == (stop if stop in ("length", "boundary") else None), name)


def records(enc=None, folder=DATA):
    meta = read_json(folder/"manifest.json")
    config = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
                  precision="bfloat16", device="cpu", temperature=TEMP, top_k=TOP_K,
                  context=CONTEXT, boundary_from=MINIMUM, max_new_tokens=LIMIT,
                  batches={name: len(cases) for name, cases in plan().items()})
    for field, value in config.items():
        require(meta[field] == value, field)
    for path in FILES:
        verify(ROOT/path, meta["files"][path])
    for name in ["inputs.json", *(f"{s}.jsonl" for s in plan())]:
        verify(folder/name, meta["outputs"][name])
    tpl = read_json(folder/"inputs.json")
    if enc is not None:
        require(tpl == templates(enc), "question tokenizer")
    history = {}
    for batch, cases in plan().items():
        with (folder/f"{batch}.jsonl").open(encoding="utf-8") as f:
            for row, case in zip(map(json.loads, f), cases, strict=True):
                require(key(case) not in history, case)
                check(row, case, tpl, history, enc)
                history[key(case)] = row
    return history


def reviews(rows, path=DATA/"review.csv"):
    grades = {}
    with path.open(encoding="utf-8", newline="") as f:
        for entry in csv.DictReader(f):
            name = entry["id"]
            require(name in rows and name not in grades, name)
            require(entry["grade"] in GRADES and entry["reason_ko"].strip(), name)
            quote = entry["quote"]
            require(quote in rows[name]["text"] and (quote.strip() or not rows[name]["text"]), name)
            grades[name] = entry
    require(grades.keys() == rows.keys(), "complete coverage")
    return grades


def aggregate(rows, reviews):
    def grade(q, g, s):
        return reviews[key((q, g, s))]["grade"]

    def totals(ids):
        scores = Counter(reviews[k]["grade"] for k in ids)
        return dict(n=len(ids), **{k: scores[k] for k in GRADES},
                    tokens=sum(rows[k]["tokens"] for k in ids),
                    stops=dict(Counter(rows[k]["stop"] for k in ids)))

    groups = {}
    for ref, row in rows.items():
        scope = "fresh" if row["group"] == "fresh" else "paired"
        groups.setdefault(scope+"_"+row["task"], []).append(ref)
    paired = [(g, s) for g in PAIRS for s in SEEDS]
    fresh = [("fresh", s) for s in SEEDS]

    def match(first, second, cases, reset_second=False):
        counts = Counter()
        for g, s in cases:
            a = grade(first, g, s) == "ok"
            b = grade(second, "fresh" if reset_second else g, s) == "ok"
            counts["both" if a and b else "first_only" if a else "second_only" if b else "neither"] += 1
        return {k: counts[k] for k in ("both", "first_only", "second_only", "neither")}

    comparisons = {
        "divide_vs_number": match("divide", "number", paired),
        "number_vs_symbol": match("number", "symbol", paired),
        "symbol_vs_clock": match("symbol", "clock", paired),
        "clock_vs_given": match("clock", "given", paired),
        "fresh_algebra_vs_symbol": match("algebra", "symbol", fresh),
        "fresh_symbol_vs_carriage": match("symbol", "carriage", fresh),
        "fresh_carriage_vs_given": match("carriage", "given", fresh),
        "fresh_clock_vs_given": match("clock", "given", fresh),
    }
    for g in PAIRS:
        for q in ("symbol", *CLOCKS):
            comparisons[f"{g}_vs_fresh_{q}"] = match(q, q, [(g, s) for s in SEEDS], True)

    # The first two responses of each path belong to both forks, and count once.
    paths = {}
    complete = {q: 0 for q in CLOCKS}
    for g, s in paired:
        marks = {q: grade(q, g, s) for q in ("number", "symbol", *CLOCKS)}
        paths[f"{g}-{s}"] = marks
        for q in CLOCKS:
            complete[q] += int(all(marks[x] == "ok" for x in ("number", "symbol", q)))
    eligible = [k for k, r in rows.items() if r["task"] in CLOCKS and reviews[k]["grade"] == "ok"]
    return dict(total=totals(list(rows)),
                starts_with_you_have_touched=sum(r["text"].startswith("You have touched") for r in rows.values()),
                groups={name: totals(ids) for name, ids in groups.items()},
                paired_comparisons=comparisons, sequences=paths, complete_sequences=complete,
                eligible_for_dilation=eligible)


def audit(weights=None):
    rows = records(tokenizer(weights) if weights else None)
    return aggregate(rows, reviews(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Verify all role markers, decoded text and stopping points")
    args = parser.parse_args()
    print(json.dumps(audit(args.weights), indent=2))
