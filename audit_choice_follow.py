"""Verify the exact continuation and distinguish a formula from its derivation."""
import argparse
import csv
import json
from pathlib import Path

from assets import tokenizer, verify
from audit import CRITERIA, require
from audit_choice import DATA, read_json, validate_output
from audit_choice_reverse import branch_points
from audit_dialogue import passed
from choice import FILES, ROOT, encode_question
from choice_follow import EXTRA, INPUTS, STAGES, following, next_seed, query

FOLDER = DATA/"follow"
MARKS = "FDN"+CRITERIA


def conversations(enc=None):
    roots = branch_points(DATA, enc)
    meta = read_json(FOLDER/"manifest.json")
    original = read_json(DATA/"manifest.json")
    for field in ("model", "repo", "step", "revision", "sha256", "precision", "device", "context",
                  "params", "threads", "torch", "tiktoken", "tokenizer_sha256", "temperature",
                  "top_k", "boundary_from", "max_new_tokens"):
        require(meta[field] == original[field], field)
    require(meta["branches"] == list(roots), "eligible branches")
    for f in FILES+EXTRA:
        verify(ROOT/f, meta["files"][f])
    for f in INPUTS:
        verify(DATA/f, meta["parents"][f])
    for f in ("questions.json", *(s+".jsonl" for s in STAGES)):
        verify(FOLDER/f, meta["outputs"][f])
    tpl = read_json(DATA/"inputs.json")
    questions = read_json(FOLDER/"questions.json")
    if enc is not None:
        require(questions == {s: encode_question(enc, query(s)) for s in STAGES}, "questions")
    prev = roots.copy()
    chats = {k: {} for k in roots}
    for stage in STAGES:
        with (FOLDER/(stage+".jsonl")).open(encoding="utf-8") as f:
            for row, k in zip(map(json.loads, f), roots, strict=True):
                ref = f"{k}-{stage}"
                require(row["id"] == ref and row["branch"] == k and row["stage"] == stage, ref)
                require(row["sampling_seed"] == next_seed(roots[k], stage), ref)
                require(row["question"] == query(stage), ref)
                require(row["input_ids"] == following(prev[k], tpl["end"], questions[stage]), ref)
                validate_output(row, tpl, enc)
                chats[k][stage] = prev[k] = row
    return chats


def reviews(chats):
    marks = {}
    source = {row["id"]: row for stages in chats.values() for row in stages.values()}
    with (FOLDER/"review.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            k = r["id"]
            require((k in source or k in chats) and k not in marks, k)
            require(r["reason_ko"].strip() and all(r[c] in ("0","1") for c in MARKS), k)
            require(int(r["D"]) <= int(r["F"]), k)
            if k in source:
                require(r["quote"].strip() and r["quote"] in source[k]["text"], k)
            else:
                require(not r["quote"], k)
            marks[k] = r
    require(marks.keys() == source.keys() | chats.keys(), "follow-up coverage")
    return marks


def aggregate(chats, marks):
    candidates = []
    per_chat = {}
    for k, stages in chats.items():
        judgements = [marks[k]] + [marks[r["id"]] for r in stages.values()]
        per_chat[k] = {c: int(any(r[c] == "1" for r in judgements)) for c in MARKS}
        # A complete single answer or one coherent argument confirmed by review.
        if any(passed(r) for r in judgements):
            candidates.append(k)
    all_rows = [r for stages in chats.values() for r in stages.values()]
    return dict(dialogues=len(chats), responses=len(all_rows), tokens=sum(r["tokens"] for r in all_rows),
                per_chat=per_chat, totals={c: sum(s[c] for s in per_chat.values()) for c in MARKS},
                gravity_candidates=candidates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    chats = conversations(tokenizer(args.weights) if args.weights else None)
    print(json.dumps(aggregate(chats, reviews(chats)), indent=2))
