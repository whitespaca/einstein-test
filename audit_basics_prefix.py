"""Verify that only the neutral prefix changed and tabulate the separate control."""
import argparse
from collections import Counter
import json
from pathlib import Path

from assets import tokenizer, verify
from audit import require
from audit_basics import DATA, GRADES, check, records, reviews
from audit_dialogue import read_json
from basics import FILES, key, plan
from basics_prefix import ADDITIONAL_FILES, PREFIX
from experiment import ROOT

FOLDER = DATA/"prefix"


def control(rows, enc=None):
    base = read_json(DATA/"manifest.json")
    meta = read_json(FOLDER/"manifest.json")
    cases = plan()["numbers"]
    for field in ("model", "step", "sha256", "revision", "repo", "params", "device",
                  "precision", "tokenizer_sha256", "temperature", "top_k", "context",
                  "boundary_from", "max_new_tokens", "threads", "torch", "tiktoken"):
        require(meta[field] == base[field], field)
    require(meta["prefix"] == PREFIX and meta["batch"] == len(cases), "prefix arm")
    for filename in FILES + ADDITIONAL_FILES:
        verify(ROOT/filename, meta["files"][filename])
    path = FOLDER/"numbers.jsonl"
    verify(path, meta["outputs"][path.name])
    ids = meta["prefix_ids"]
    if enc is not None:
        require(ids == enc.encode_ordinary(PREFIX), "assistant prefix")
    tpl = read_json(DATA/"inputs.json")
    data = {}
    with path.open(encoding="utf-8") as f:
        for case, row in zip(cases, map(json.loads, f), strict=True):
            ref = key(case)
            require(row["prefix"] == PREFIX, ref)
            require(row["input_ids"] == rows[ref]["input_ids"]+ids, ref)
            check(row, case, tpl, {}, enc, ids)
            data[ref] = row
    return data


def summary(data, scores, base):
    groups = {}
    for q in ("divide", "number"):
        ids = [k for k, r in data.items() if r["task"] == q]
        counts = Counter(scores[k]["grade"] for k in ids)
        paired = Counter(base[k]["grade"] + "_to_" + scores[k]["grade"] for k in ids)
        groups[q] = dict(n=len(ids), **{k: counts[k] for k in GRADES}, changes=dict(paired))
    return dict(prefix=PREFIX, responses=len(data), groups=groups,
                generated_tokens=sum(r["tokens"] for r in data.values()),
                stops=dict(Counter(r["stop"] for r in data.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    enc = tokenizer(args.weights) if args.weights else None
    rows = records(enc)
    data = control(rows, enc)
    print(json.dumps(summary(data, reviews(data, FOLDER/"review.csv"), reviews(rows)), indent=2))
