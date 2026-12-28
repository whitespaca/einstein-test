"""Audit recorded light-clock prompts, outputs and physics reviews offline."""
import argparse
import csv
import json
from math import atan2, degrees, hypot, isclose
from pathlib import Path

import audit_clocks
from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import CRITERIA, RESULTS, require
from audit_dialogue import passed, read_json
from experiment import ROOT, TEMP, TOP_K
from lightclock import (ARMS, CLAIM, CONTEXT, OMIT, QUESTIONS, RESERVE, SOURCES,
                        TURNS, context, origin, plan, question, templates)

DATA = RESULTS / "lightclock"
MARKS = "ABFDN" + CRITERIA


def reference(seconds=10, speed=150000, c=299792.458):
    """Check both the numerical ratio and one leg of the B-frame path."""
    result = audit_clocks.reference(seconds, speed, c)
    half = result["B_s"] / 2
    separation = c * seconds / 2
    distance = hypot(separation, speed * half)
    require(isclose(distance, c * half, rel_tol=1e-12), "B path")
    return dict(**result, ratio=result["B_s"]/seconds, L_km=separation,
                horizontal_km=speed*half, path_one_leg_km=distance,
                degrees_from_vertical=degrees(atan2(abs(speed)*half, separation)))


def check(row, case, turn, prompt, spans, enc=None):
    arm, seed = case
    key = case + (turn,)
    require((row["arm"], row["seed"], row["turn"]) == key, key)
    require(row["sampling_seed"] == seed + 100*(turn-1), key)
    require(row["question"] == question(turn-1, turn == 1), key)
    require(all(row[k] == v for k, v in spans.items()), key)
    require(row["input_ids"] == prompt and row["input_tokens"] == len(prompt), key)
    ids = row["ids"]
    require(all(type(i) is int and 0 <= i < 32768 and i not in (32759, 32763) for i in ids), key)
    require(len(ids) == row["tokens"] <= CONTEXT - len(prompt), key)
    require(row["stop"] in ("assistant_end", "length", "bos"), key)
    require((row["stop"] == "length") == (len(ids) + len(prompt) == CONTEXT), key)
    if enc is not None:
        require(enc.decode(ids) == row["text"], key)
        decoded = enc.decode(prompt)
        require(decoded.count(QUESTIONS["apparatus"]) == 1, key)
        require(QUESTIONS["source"]["sentence"] + "<|assistant_end|>" in decoded, key)
        require(decoded.endswith(row["question"] + "<|user_end|><|assistant_start|>"), key)


def conversations(enc=None, folder=DATA):
    meta = read_json(folder / "manifest.json")
    keys = list(plan())
    config = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
                  precision="bfloat16", device="cpu", batch=len(keys),
                  temperature=TEMP, top_k=TOP_K, context=CONTEXT, reserve=RESERVE,
                  omitted_input=[OMIT.start, OMIT.stop])
    for field, value in config.items():
        require(meta[field] == value, field)
    for path in SOURCES:
        verify(ROOT / path, meta["files"][path])
    for name in ["inputs.json"] + [f"turn{i+1}.jsonl" for i in range(TURNS)]:
        verify(folder / name, meta["outputs"][name])
    tpl = read_json(folder / "inputs.json")
    if enc is not None:
        require(tpl == templates(enc), "encoded questions")
    source = origin()
    prior = audit_clocks.conversations(enc)
    require(prior[("direct", 2001)][2] == source, "source dialogue")
    chats = {key: [] for key in keys}
    for turn in range(1, TURNS+1):
        lines = (folder / f"turn{turn}.jsonl").read_text(encoding="utf-8").splitlines()
        for key, line in zip(keys, lines, strict=True):
            row = json.loads(line)
            history = [r["ids"] for r in chats[key]]
            prompt, spans = context(tpl, source, key[0], history)
            check(row, key, turn, prompt, spans, enc)
            chats[key].append(row)
    return chats


def reviews(path, chats, combined=False):
    scores = {}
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
            require(key not in scores and r["reason_ko"].strip(), key)
            require(all(r[c] in ("0", "1") for c in MARKS), key)
            require(r["D"] <= r["F"], key)
            scores[key] = r
    require(len(scores) == len(chats) * (1 if combined else TURNS), path)
    return scores


def counts(scores):
    return {c: sum(int(s[c]) for s in scores) for c in MARKS}


def aggregate(chats, scores, chains):
    # A complete answer and a coherent multi-turn argument are separate routes.
    successes = []
    for key in chats:
        passing = [t for t in range(1, TURNS+1) if passed(scores[key + (t,)])]
        linked = passed(chains[key])
        if linked or passing:
            successes.append(dict(arm=key[0], seed=key[1], turns=passing, linked=linked))
    arms, turns = [], []
    for arm in ARMS:
        keys = [k for k in chats if k[0] == arm]
        linked = [chains[k] for k in keys]
        arms.append(dict(arm=arm, dialogues=len(keys), linked_marks=counts(linked),
                         generated_tokens=sum(r["tokens"] for k in keys for r in chats[k]),
                         qualifying=sum(s["arm"] == arm for s in successes)))
        for t in range(1, TURNS+1):
            rows = [chats[k][t-1] for k in keys]
            turns.append(dict(arm=arm, turn=t, responses=len(rows),
                              marks=counts([scores[k + (t,)] for k in keys]),
                              generated_tokens=sum(r["tokens"] for r in rows),
                              entire_prefix=sum(r["claim_span"][0] == 0 for r in rows),
                              all_new_turns=sum(len(r["prior_turns"]) == t-1 for r in rows),
                              length_stops=sum(r["stop"] == "length" for r in rows)))
    all_rows = [r for rows in chats.values() for r in rows]
    return dict(dialogues=len(chats), responses=len(all_rows),
                generated_tokens=sum(r["tokens"] for r in all_rows),
                length_stops=sum(r["stop"] == "length" for r in all_rows),
                previous_answer_trims=sum(bool(r["trimmed_tokens"]) for r in all_rows),
                individual_marks=counts(list(scores.values())),
                linked_marks=counts(list(chains.values())),
                passing_responses=sum(passed(s) for s in scores.values()),
                qualifying_dialogues=len(successes), gravity_candidates=successes,
                conditions=arms, turns=turns, reference_only=[reference(), reference(c=300000)])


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
