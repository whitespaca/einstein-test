"""Verify the matched inputs, letter readouts, source comparison and grading."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
from statistics import mean

import audit_basics
from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import RESULTS, require
from audit_dialogue import read_json
from basics import CONTEXT, LIMIT, MINIMUM, SEEDS, key as old_key, reason, sampling_seed
from choice import (CLOCKS, FILES, ITEMS, LETTERS, MODES, PREFIX, SPEC, groups, key, options,
                    source, start, templates, top_label)
from experiment import ROOT, TEMP, TOP_K

DATA = RESULTS/"choice"
ALL_MODES = (*MODES, "restricted")


def answer(item, seed):
    spec = ITEMS[item]
    correct = spec["options"][spec["key"]]
    return LETTERS[options(item, seed).index(correct)]


def label_probabilities(row):
    """Return the unconditioned mass and the four-way distribution at temperature 1."""
    scores = row["logits"]
    p = {k: math.exp(scores[k] - row["log_partition"]) for k in LETTERS}
    mass = sum(p.values())
    require(0 < mass <= 1, row["id"])
    return mass, {k: p[k]/mass for k in LETTERS}


def validate_output(row, tpl, enc=None):
    ref = row["id"]
    ids = row["ids"]
    require(len(ids) == row["tokens"] <= LIMIT, ref)
    require(all(type(t) is int and 0 <= t < 32768 and t not in (tpl["bos"], tpl["end"])
                for t in ids), ref)
    stop = row["stop"]
    require(stop in ("assistant_end", "bos", "boundary", "length"), ref)
    require(stop != "length" or len(ids) == LIMIT, ref)
    require(stop != "boundary" or len(ids) >= MINIMUM, ref)
    require(len(ids) < LIMIT or stop in ("length", "boundary"), ref)
    require(len(row["input_ids"]) == row["input_tokens"] <= CONTEXT-LIMIT, ref)
    if enc is not None:
        require(enc.decode(ids) == row["text"], ref)
        for n in range(MINIMUM, len(ids)):
            require(reason(ids[:n], enc) is None, ref)
        require(reason(ids, enc) == (stop if stop in ("boundary", "length") else None), ref)


def check_scores(row, tpl):
    ref = row['id']
    require(set(row["logits"]) == set(LETTERS) and row["prefix"] == PREFIX, ref)
    require(all(math.isfinite(z) for z in row["logits"].values()), ref)
    label_probabilities(row)
    choice = top_label(row["logits"])
    require(choice == row["selected"], ref)
    require(row["text"] == (" "+choice if choice else ""), ref)
    require(row["ids"] == ([tpl["labels"][choice]] if choice else []), ref)
    require(row["tokens"] == len(row["ids"]), ref)
    require(row["stop"] == ("restricted" if choice else "tie"), ref)


def check(row, tpl, item, seed, mode, enc=None):
    ref = key(mode, item, seed)
    expected = start(tpl, item, seed, mode)
    require(all(row[k] == v for k, v in expected.items()), ref)
    if mode == "restricted":
        check_scores(row, tpl)
    else:
        require(row["sampling_seed"] == sampling_seed(source(item, seed)), ref)
        validate_output(row, tpl, enc)
    if enc is not None:
        expected_text = ("<|bos|><|user_start|>" + row["question"]
                         + "<|user_end|><|assistant_start|>" + (PREFIX if mode == "restricted" else ""))
        require(enc.decode(row["input_ids"]) == expected_text, ref)
        require(enc.decode(row["ids"]) == row["text"], ref)


def records(enc=None, folder=DATA):
    meta = read_json(folder/"manifest.json")
    cfg = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
               device="cpu", precision="bfloat16", temperature=TEMP, top_k=TOP_K,
               context=CONTEXT, boundary_from=MINIMUM, max_new_tokens=LIMIT)
    for field, value in cfg.items():
        require(meta[field] == value, field)
    for filename in FILES:
        verify(ROOT/filename, meta["files"][filename])
    for filename in ("inputs.json", "restricted.jsonl", *(n+".jsonl" for n in groups())):
        verify(folder/filename, meta["outputs"][filename])
    tpl = read_json(folder/"inputs.json")
    if enc is not None:
        require(tpl == templates(enc), "choice templates")
    schedule = {n: [(q, s, m) for m in MODES for q, s in cases] for n, cases in groups().items()}
    schedule["restricted"] = [(q, s, "restricted") for g in groups().values() for q, s in g]
    rows = {}
    for name, cases in schedule.items():
        with (folder/(name+".jsonl")).open(encoding="utf-8") as f:
            for row, case in zip(map(json.loads, f), cases, strict=True):
                check(row, tpl, *case, enc=enc)
                require(row["id"] not in rows, row["id"])
                rows[row["id"]] = row
    return rows


def label_grade(row, selection):
    require(selection in ("", *LETTERS), row["id"])
    if not selection:
        return "invalid"
    return "ok" if selection == answer(row["item"], row["seed"]) else "wrong"


def reviews(rows, path=DATA/"review.csv"):
    grades = {}
    with path.open(encoding="utf-8", newline="") as f:
        for entry in csv.DictReader(f):
            ref = entry["id"]
            require(ref in rows and ref not in grades, ref)
            row = rows[ref]
            require(entry["quote"] in row["text"] and (entry["quote"].strip() or not row["text"]), ref)
            require(entry["reason_ko"].strip(), ref)
            if row["mode"] == "free":
                require(not entry["selection"] and entry["grade"] in ("ok", "partial", "miss"), ref)
            else:
                require(row["mode"] == "mc" and entry["grade"] == label_grade(row, entry["selection"]), ref)
                if row["text"].strip() in tuple(LETTERS):
                    require(row["text"].strip() == entry["selection"], ref)
            grades[ref] = entry
    for ref, row in rows.items():
        if row["mode"] == "restricted":
            choice = row["selected"] or ""
            grades[ref] = {"selection": choice, "grade": label_grade(row, choice)}
    require(grades.keys() == rows.keys(), "coverage")
    return grades


def candidates(rows, grades):
    return [ref for ref, row in rows.items()
            if row["item"] in CLOCKS and grades[ref]["grade"] == "ok"]


def summarize(rows, grades):
    result = {}
    for mode in ALL_MODES:
        refs = [k for k, r in rows.items() if r["mode"] == mode]

        def stats(ids):
            got = sum(grades[k]["grade"] == "ok" for k in ids)
            out = dict(n=len(ids), correct=got)
            if mode != "free":
                chosen = Counter(grades[k]["selection"] for k in ids)
                out.update(valid=len(ids)-chosen[""], choices={a: chosen[a] for a in LETTERS})
            if mode == "restricted":
                prob = [label_probabilities(rows[k]) for k in ids]
                out["mean_label_mass"] = mean(x[0] for x in prob)
                out["mean_gold_probability"] = mean(
                    p[answer(rows[k]["item"], rows[k]["seed"])] for k, (_, p) in zip(ids, prob, strict=True))
            return out

        by_item = {q: stats([key(mode, q, s) for s in SEEDS]) for q in SPEC["order"]}
        total = stats(refs)
        total["all_four_correct"] = sum(x["correct"] == len(SEEDS) for x in by_item.values())
        if mode != "restricted":
            total["tokens"] = sum(rows[k]["tokens"] for k in refs)
            total["stops"] = dict(Counter(rows[k]["stop"] for k in refs))
        if mode == "mc":
            total["single_letter"] = sum(rows[k]["text"].strip() in tuple(LETTERS) for k in refs)
        if mode != "free":
            total["by_gold_label"] = {a: stats([k for k in refs if answer(
                rows[k]["item"], rows[k]["seed"]) == a]) for a in LETTERS}
        result[mode] = dict(total=total, items=by_item)
    match = {}
    for mode in ("mc", "restricted"):
        cells = Counter()
        for q in ITEMS:
            for s in SEEDS:
                a = grades[key("free", q, s)]["grade"] == "ok"
                b = grades[key(mode, q, s)]["grade"] == "ok"
                cells["both" if a and b else "free_only" if a else "selection_only" if b else "neither"] += 1
        match[mode] = {k: cells[k] for k in ("both", "free_only", "selection_only", "neither")}
    return dict(modes=result, paired=match, eligible_for_dilation=candidates(rows, grades))


def compare_previous(rows):
    old = audit_basics.records()
    previous = audit_basics.reviews(old)
    matches = {}
    for ref, row in rows.items():
        if row["mode"] != "free":
            continue
        old_ref = old_key(source(row["item"], row["seed"]))
        before = old[old_ref]
        require(not before["prior"] and row["input_ids"] == before["input_ids"], ref)
        require(row["sampling_seed"] == before["sampling_seed"], ref)
        matches[ref] = dict(previous=old_ref, previous_grade=previous[old_ref]["grade"],
                            identical_output=row["ids"] == before["ids"])
    return dict(matched=len(matches), identical_outputs=sum(x["identical_output"] for x in matches.values()),
                previous_correct=sum(x["previous_grade"] == "ok" for x in matches.values()), rows=matches)


def audit(weights=None):
    rows = records(tokenizer(weights) if weights else None)
    return {**summarize(rows, reviews(rows)), "previous": compare_previous(rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.weights), indent=2))
