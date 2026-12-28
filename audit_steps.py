"""Check exact visible dialogue histories and aggregate the archived judgments."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import audit_lightclock
from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import CRITERIA, RESULTS, require
from audit_dialogue import passed, read_json
from experiment import ROOT, TEMP, TOP_K
from steps import (ANCHOR, CASES, CONTEXT, FILES, MINIMUM, SPEC, STEPS, ask, boundary,
                   enabled, origin, prompt, seed_for, templates)

DATA = RESULTS / "steps"
MARKS = "FDN" + CRITERIA


def check(row, key, step, tpl, history, enc=None):
    arm, seed = key
    where = key + (step,)
    ids, keep, cut = prompt(tpl, arm, step, history)
    require((row["arm"], row["seed"], row["step"]) == where, where)
    require(row["sampling_seed"] == seed_for(seed, step), where)
    require(row["question"] == ask(arm, step, not keep), where)
    require(row["prior"] == keep and row["trimmed_tokens"] == cut, where)
    require(row["input_ids"] == ids and row["input_tokens"] == len(ids), where)
    output = row["ids"]
    require(all(type(i) is int and 0 <= i < 32768 and i not in (tpl["bos"], tpl["end"])
                for i in output), where)
    require(len(output) == row["tokens"] <= CONTEXT - len(ids), where)
    stop = row["stop"]
    require(stop in ("assistant_end", "bos", "boundary", "length"), where)
    require((stop == "length") == (len(ids) + len(output) == CONTEXT), where)
    require(stop != "boundary" or len(output) >= MINIMUM, where)
    if enc is not None:
        # Reconstruct the displayed chat independently of the generator's token assembler.
        parts = [enc.decode(tpl["base"])]
        for n, s in enumerate(keep + [step]):
            parts.append("<|user_start|>" + ask(arm, s, n == 0) + "<|user_end|><|assistant_start|>")
            if s != step:
                parts.append(enc.decode(history[s][cut:]) + "<|assistant_end|>")
        require(enc.decode(ids) == "".join(parts), where)
        require(enc.decode(output) == row["text"], where)
        first = next((n for n in range(MINIMUM, len(output)+1)
                      if boundary(output[:n], enc)), None)
        require(first is None or first == len(output), where)
        if stop != "length":
            require((first is not None) == (stop == "boundary"), where)
    return {**{s: history[s] for s in keep}, step: output}


def conversations(enc=None, folder=DATA):
    meta = read_json(folder / "manifest.json")
    config = dict(model="v11", **MODELS["v11"], tokenizer_sha256=TOKENIZER_SHA,
                  precision="bfloat16", device="cpu", batch=len(CASES),
                  temperature=TEMP, top_k=TOP_K, context=CONTEXT, boundary_from=MINIMUM)
    for field, value in config.items():
        require(meta[field] == value, field)
    for path in FILES:
        verify(ROOT / path, meta["files"][path])
    for name in ["inputs.json"] + [f"{s}.jsonl" for s in STEPS]:
        verify(folder / name, meta["outputs"][name])
    tpl = read_json(folder / "inputs.json")
    if enc is not None:
        require(tpl == templates(enc), "encoded questions")
    original = origin()
    previous = audit_lightclock.conversations(enc)
    require(previous[("sentence", 2001)][0] == original, "source")
    require(tpl["base"] == original["input_ids"]+original["ids"][:ANCHOR]+[32763], "branch point")
    chats = {key: {} for key in CASES}
    history = {key: {} for key in CASES}
    for step in STEPS:
        lines = (folder / f"{step}.jsonl").read_text(encoding="utf-8").splitlines()
        active = [k for k in CASES if enabled(k[0], step)]
        for key, line in zip(active, lines, strict=True):
            row = json.loads(line)
            history[key] = check(row, key, step, tpl, history[key], enc)
            chats[key][step] = row
    return chats


def reviews(path, chats, combined=False):
    scores = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            case = r["arm"], int(r["seed"])
            require(case in chats, case)
            key = case
            if not combined:
                step = r["step"]
                key = case + (step,)
                require(step in chats[case], key)
                require(r["quote"].strip() and r["quote"] in chats[case][step]["text"], key)
                require(r["grade"] in ("ok", "partial", "miss", "no_equation"), key)
                require(r["grade"] != "no_equation" or step.endswith("d"), key)
            require(key not in scores and r["reason_ko"].strip(), key)
            require(all(r[c] in ("0", "1") for c in MARKS), key)
            require(int(r["D"]) <= int(r["F"]), key)
            scores[key] = r
    require(len(scores) == (len(chats) if combined else sum(map(len, chats.values()))), path)
    return scores


def aggregate(chats, scores, chains):
    successes = []
    for key, records in chats.items():
        passing = [s for s in records if passed(scores[key+(s,)])]
        if passing or passed(chains[key]):
            successes.append(dict(arm=key[0], seed=key[1], steps=passing,
                                  linked=passed(chains[key]), supplied_c=key[0]=="C"))
    arms = {}
    for arm in "ABC":
        keys = [key for key in chats if key[0] == arm]
        rows = [r for key in keys for r in chats[key].values()]
        core = [r for r in rows if not r["step"].endswith("d")]
        marks = {mark: sum(any(r[mark] == "1" for r in
                               [chains[k], *(scores[k+(s,)] for s in chats[k])]) for k in keys)
                 for mark in MARKS}
        stages = {s: [scores[k+(s,)]["grade"] for k in keys] for s in STEPS if enabled(arm, s)}
        common = Counter(g for s, gs in stages.items() if not s.endswith("d") for g in gs)
        checks = Counter(g for s, gs in stages.items() if s.endswith("d") for g in gs)
        arms[arm] = dict(dialogues=len(keys), responses=len(rows),
                         generated_tokens=sum(r["tokens"] for r in rows),
                         stops=dict(Counter(r["stop"] for r in rows)),
                         common_grades=dict(common), dimension_grades=dict(checks),
                         common_with_equals=sum("=" in r["text"] for r in core),
                         previous_answer_trims=sum(bool(r["trimmed_tokens"]) for r in rows),
                         first_step_at_ratio=sum("01" in chats[k]["10"]["prior"] for k in keys),
                         stages=stages, dialogues_with_mark=marks,
                         qualifying=sum(r["arm"] == arm for r in successes))
    return dict(dialogues=len(chats), responses=len(scores), generated_tokens=sum(
                a["generated_tokens"] for a in arms.values()), arms=arms,
                qualifying_dialogues=len(successes), gravity_candidates=successes,
                reference_only=audit_lightclock.reference())


def audit(weights=None):
    chats = conversations(tokenizer(weights) if weights else None)
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    return aggregate(chats, scores, chains)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Re-encode prompts and validate turn boundaries")
    args = parser.parse_args()
    print(json.dumps(audit(args.weights), indent=2))
