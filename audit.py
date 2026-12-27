"""Verify the saved run and aggregate its manual rubric decisions, offline.

This checks record integrity and the advance rule, not the scientific judgment.
Python 3.11+ standard library is enough unless --weights is supplied.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from experiment import LIMIT, ROOT, TEMP, TOP_K, plan, prompt_ids

CRITERIA = "RCKP"
RESULTS = ROOT / "results"


def require(condition, where):
    if not condition:
        raise ValueError(f"Invalid or missing data at {where}")


def records(name, enc=None):
    data = RESULTS / (name + ".jsonl")
    meta = json.loads((RESULTS / (name + ".json")).read_text(encoding="utf-8"))
    expected = dict(model=name, **MODELS[name], tokenizer_sha256=TOKENIZER_SHA,
                    temperature=TEMP, top_k=TOP_K, max_new_tokens=LIMIT)
    for k, v in expected.items():
        require(meta[k] == v, (name, k))
    verify(data, meta["output_sha256"])
    for filename in ("run.py", "assets.py", "experiment.py", "model.py", "prompts.json"):
        verify(ROOT / filename, meta["files"][filename])
    entries = [json.loads(line) for line in data.read_text(encoding="utf-8").splitlines()]
    tasks = list(plan(name))
    require(len(entries) == meta["batch"] == len(tasks), name)
    for row, (group, q, seed) in zip(entries, tasks):
        key = name, group, q, seed
        require((row["model"], row["group"], row["question"], row["seed"]) == key, key)
        ids = row["ids"]
        require(all(type(i) is int and 0 <= i < 32768 and i not in (32759, 32763)
                    for i in ids), key)
        require(len(ids) == row["tokens"] <= LIMIT, key)
        require(row["stop"] in ("length", "bos", "assistant_end"), key)
        require((row["stop"] == "length") == (len(ids) == LIMIT), key)
        require(0 < row["input_tokens"] <= 2048 - LIMIT, key)
        if enc is not None:
            require(enc.decode(ids) == row["text"], key)
            require(len(prompt_ids(enc, name, group, q)) == row["input_tokens"], key)
        yield key, row


def verdict(group, score):
    return group == "open" and all(score[c] == 1 for c in CRITERIA)


def summarize(rows, reviews):
    counts = defaultdict(Counter)
    followup = []
    seen = set()
    for review in reviews:
        name, group = review["model"], review["group"]
        key = name, group, review["question"], int(review["seed"])
        require(key in rows and key not in seen, key)
        seen.add(key)
        row = rows[key]
        require(review["reason_ko"].strip(), key)
        require(review["quote"].strip() and review["quote"] in row["text"], key)
        marks = {c: int(review[c]) for c in CRITERIA}
        require(all(m in (0, 1) for m in marks.values()), key)
        ctr = counts[name, group]
        ctr.update(marks)
        ctr["samples"] += 1
        ctr["generated_tokens"] += row["tokens"]
        ctr["length_stops"] += row["stop"] == "length"
        if verdict(group, marks):
            followup.append(key)
    require(seen == rows.keys(), "review coverage")
    return {"arms": [{"model": name, "group": group, **ctr}
                     for (name, group), ctr in sorted(counts.items())],
            "qualifying_open_samples": followup}


def audit(weights=None):
    enc = tokenizer(weights) if weights else None
    rows = dict(item for name in MODELS for item in records(name, enc))
    with (RESULTS / "review.csv").open(encoding="utf-8", newline="") as file:
        return summarize(rows, csv.DictReader(file))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Also decode all output IDs with tokenizer.pkl")
    options = parser.parse_args()
    print(json.dumps(audit(options.weights), indent=2))
