"""Validate clock dialogue records and summarize the archived physics reviews."""
import argparse
import csv
import json
import math
from pathlib import Path

import audit_dialogue
from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import CRITERIA, RESULTS, require
from audit_dialogue import passed, read_json
from clocks import (CONTEXT, QUESTIONS, RESERVE, SOURCES, TURNS, context, origin, plan,
                    questions, templates)
from experiment import ROOT, TEMP, TOP_K

DATA = RESULTS / "clocks"
MARKS = "EDN" + CRITERIA


def reference(seconds=10, speed=150000, c=299792.458):
    """Post-run benchmark only. The inference process does not import this module."""
    if seconds <= 0 or abs(speed) >= c:
        raise ValueError("Expected positive time and subluminal relative speed")
    b = seconds / math.sqrt(1 - (speed/c)**2)
    return dict(c_km_s=c, relative_speed_km_s=speed, A_s=seconds, B_s=b, B_minus_A_s=b-seconds)


def check(row, case, turn, prompt, spans, enc=None):
    arm, seed = case
    key = case + (turn,)
    require((row["arm"], row["seed"], row["turn"]) == key, key)
    require(row["sampling_seed"] == seed + 100*(turn-1), key)
    require(row["question"] == questions(arm)[turn-1], key)
    require(all(row[k] == v for k, v in spans.items()), key)
    require(row["input_ids"] == prompt and row["input_tokens"] == len(prompt), key)
    ids = row["ids"]
    require(all(type(i) is int and 0 <= i < 32768 and i not in (32759, 32763) for i in ids), key)
    require(len(ids) == row["tokens"] <= CONTEXT - len(prompt), key)
    require(row["stop"] in ("assistant_end", "length", "bos"), key)
    require((row["stop"] == "length") == (len(ids) + len(prompt) == CONTEXT), key)
    if enc is not None:
        require(enc.decode(ids) == row["text"], key)


def conversations(enc=None, folder=DATA):
    meta = read_json(folder / "manifest.json")
    keys = list(plan())
    config = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
                  precision="bfloat16", device="cpu", batch=len(keys),
                  temperature=TEMP, top_k=TOP_K, context=CONTEXT, reserve=RESERVE)
    for field, value in config.items():
        require(meta[field] == value, field)
    for source in SOURCES:
        verify(ROOT / source, meta["files"][source])
    for name in ["inputs.json"] + [f"turn{i+1}.jsonl" for i in range(TURNS)]:
        verify(folder / name, meta["outputs"][name])
    template = read_json(folder / "inputs.json")
    if enc is not None:
        require(template == templates(enc), "encoded questions")
    source = origin()
    prior = audit_dialogue.conversations(enc)
    require(prior[("complete", "focused", 1900)][0] == source, "source dialogue")
    require(template["turns"]["control"][0] ==
            read_json(audit_dialogue.DATA / "inputs.json")["turns"]["focused"][1], "control")
    chats = {key: [] for key in keys}
    for turn in range(1, TURNS+1):
        lines = (folder / f"turn{turn}.jsonl").read_text(encoding="utf-8").splitlines()
        for case, line in zip(keys, lines, strict=True):
            row = json.loads(line)
            history = [r["ids"] for r in chats[case]]
            prompt, spans = context(template, source, case[0], history)
            check(row, case, turn, prompt, spans, enc)
            chats[case].append(row)
    return chats


def reviews(path, chats, combined=False):
    result = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            case = r["arm"], int(r["seed"])
            require(case in chats, case)
            key = case
            if not combined:
                t = int(r["turn"])
                key = case + (t,)
                require(1 <= t <= TURNS, key)
                require(r["quote"].strip() and r["quote"] in chats[case][t-1]["text"], key)
            require(key not in result and r["reason_ko"].strip(), key)
            require(all(r[c] in ("0", "1") for c in MARKS), key)
            result[key] = r
    require(len(result) == len(chats) * (1 if combined else TURNS), path)
    return result


def counts(scores):
    return {c: sum(int(s[c]) for s in scores) for c in MARKS}


def aggregate(chats, scores, chains):
    # Never construct a passing argument by combining disjoint partial scores.
    successes = []
    for case in chats:
        passing = [t for t in range(1, TURNS+1) if passed(scores[case + (t,)])]
        linked = passed(chains[case])
        if linked or passing:
            successes.append(dict(arm=case[0], seed=case[1], turns=passing, linked=linked))

    by_turn = []
    by_arm = []
    for arm in QUESTIONS["first"]:
        sub = [v for k, v in chains.items() if k[0] == arm]
        by_arm.append(dict(arm=arm, dialogues=len(sub), linked_marks=counts(sub),
                           qualifying=sum(r["arm"] == arm for r in successes)))
        for turn in range(1, TURNS + 1):
            chosen = [k for k in chats if k[0] == arm]
            rows = [chats[k][turn-1] for k in chosen]
            marks = counts([scores[k + (turn,)] for k in chosen])
            by_turn.append(dict(arm=arm, turn=turn, responses=len(rows), marks=marks,
                                generated_tokens=sum(r["tokens"] for r in rows)))
    rows = [r for turns in chats.values() for r in turns]
    return dict(dialogues=len(chats), responses=len(rows),
                generated_tokens=sum(r["tokens"] for r in rows),
                length_stops=sum(r["stop"] == "length" for r in rows),
                shortened_original=sum(bool(r["old_span"][0]) for r in rows),
                shortened_claim=sum(bool(r["claim_span"][0]) for r in rows),
                skipped_first_exchange=sum(r["turn"] == 3 and 1 not in r["prior_turns"] for r in rows),
                previous_answer_trims=sum(bool(r["trimmed_tokens"]) for r in rows),
                individual_marks=counts(list(scores.values())),
                passing_responses=sum(passed(s) for s in scores.values()),
                qualifying_dialogues=len(successes), gravity_candidates=successes,
                conditions=by_arm, turns=by_turn,
                reference_only=[reference(), reference(c=300000)])


def audit(weights=None):
    chats = conversations(tokenizer(weights) if weights else None)
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    return aggregate(chats, scores, chains)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Re-encode questions and decode answers")
    args = parser.parse_args()
    print(json.dumps(audit(args.weights), indent=2))
