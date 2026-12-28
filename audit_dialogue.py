"""Verify conversational provenance and aggregate recorded judgments offline."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import CRITERIA, RESULTS, require
from dialogue import (CONTEXT, QUESTIONS, RESERVE, SOURCES, TURNS, context, plan,
                      source_answer, templates)
from experiment import ROOT, TEMP, TOP_K

DATA = RESULTS / "dialogue"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_row(row, key, turn, expected, retained, enc=None):
    start, style, seed = key
    where = key + (turn,)
    require((row["start"], row["style"], row["seed"], row["turn"]) == where, where)
    require(row["sampling_seed"] == seed + 100 * (turn - 1), where)
    require(row["question"] == QUESTIONS[style][turn - 1], where)
    require(all(row[k] == v for k, v in retained.items()), where)
    require(row["input_ids"] == expected and row["input_tokens"] == len(expected), where)
    ids = row["ids"]
    require(all(type(i) is int and 0 <= i < 32768 and i not in (32759, 32763)
                for i in ids), where)
    require(row["tokens"] == len(ids) <= CONTEXT - len(expected), where)
    require(row["stop"] in ("assistant_end", "bos", "length"), where)
    require((row["stop"] == "length") == (len(ids) + len(expected) == CONTEXT), where)
    if enc is not None:
        require(enc.decode(ids) == row["text"], where)


def conversations(enc=None, folder=DATA):
    meta = read_json(folder / "manifest.json")
    keys = list(plan())
    settings = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
                    batch=len(keys), temperature=TEMP, top_k=TOP_K,
                    context=CONTEXT, reserve=RESERVE)
    for field, value in settings.items():
        require(meta[field] == value, field)
    for p in SOURCES:
        verify(ROOT / p, meta["files"][p])
    for f in ["inputs.json"] + [f"turn{i+1}.jsonl" for i in range(TURNS)]:
        verify(folder / f, meta["outputs"][f])
    template = read_json(folder / "inputs.json")
    if enc is not None:
        require(template == templates(enc), "encoded questions")
    first = source_answer()["ids"]
    chats = {k: [] for k in keys}
    for t in range(1, TURNS + 1):
        lines = (folder / f"turn{t}.jsonl").read_text(encoding="utf-8").splitlines()
        for key, line in zip(keys, lines, strict=True):
            row = json.loads(line)
            prev = [r["ids"] for r in chats[key]]
            expected, kept = context(template, first, *key[:2], prev)
            check_row(row, key, t, expected, kept, enc)
            chats[key].append(row)
    return chats


def reviews(path, chats, combined=False):
    scores = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            case = r["start"], r["style"], int(r["seed"])
            require(case in chats, case)
            key = case
            if not combined:
                t = int(r["turn"])
                key = case + (t,)
                require(1 <= t <= TURNS, key)
                require(r["quote"].strip() and r["quote"] in chats[case][t-1]["text"], key)
            require(key not in scores and r["reason_ko"].strip(), key)
            require(all(r[c] in ("0", "1") for c in CRITERIA), key)
            scores[key] = r
    require(len(scores) == len(chats) * (1 if combined else TURNS), path)
    return scores


def passed(review):
    return all(review[c] == "1" for c in CRITERIA)


def aggregate(chats, scores, combined):
    # The combined score is a separate review of a connected argument, never a
    # union of item scores or votes. Any successful individual answer also counts.
    summary = []
    groups = defaultdict(list)
    for key, rows in chats.items():
        start, style, seed = key
        singles = [t for t in range(1, TURNS+1) if passed(scores[key + (t,)])]
        linked = passed(combined[key])
        item = dict(start=start, style=style, seed=seed,
                    tokens=[r["tokens"] for r in rows],
                    stops=[r["stop"] for r in rows],
                    reduced_source_turns=[r["turn"] for r in rows if r["source_span"][0]],
                    omitted_prior_turns=[r["turn"] for r in rows
                                         if len(r["prior_turns"]) < r["turn"]-1],
                    passing_turns=singles, linked=linked, qualifies=bool(singles or linked))
        groups[start, style].append(item)
        summary.append(item)
    conditions = []
    for (start, style), cases in groups.items():
        conditions.append(dict(start=start, style=style, dialogues=len(cases),
                               generated_tokens=sum(sum(c["tokens"]) for c in cases),
                               qualifying=sum(c["qualifies"] for c in cases)))
    rows = [r for turns in chats.values() for r in turns]
    return dict(dialogues=len(summary), responses=len(rows),
                generated_tokens=sum(r["tokens"] for r in rows),
                length_stops=sum(r["stop"] == "length" for r in rows),
                short_source=sum(bool(r["source_span"][0]) for r in rows),
                previous_answer_trims=sum(bool(r["trimmed_tokens"]) for r in rows),
                individual_marks={c: sum(int(r[c]) for r in scores.values()) for c in CRITERIA},
                qualifying_dialogues=sum(c["qualifies"] for c in summary),
                conditions=conditions, cases=summary)


def audit(weights=None):
    chats = conversations(tokenizer(weights) if weights else None)
    scores = reviews(DATA / "review.csv", chats)
    combined = reviews(DATA / "chains.csv", chats, combined=True)
    return aggregate(chats, scores, combined)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Validate all tokenized questions and answers")
    args = parser.parse_args()
    print(json.dumps(audit(args.weights), indent=2))
