"""Audit both saved experiments and derive paired comparisons without inference."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from assets import MODELS, TOKENIZER_SHA, tokenizer, verify
from audit import CRITERIA, RESULTS, records, require, summarize, verdict
from experiment import ROOT, TEMP, TOP_K, plan, prompt_ids

FULL = RESULTS / "full"
CONTEXT = 2048  # sequence_len in both linked model configs (see full_context.md)


def validate_row(row, key, original, enc=None):
    name, group, q, seed = key
    require((row["model"], row["group"], row["question"], row["seed"]) == key, key)
    require(row["input_tokens"] == original["input_tokens"], key)
    limit = CONTEXT - row["input_tokens"]
    require(row["max_new_tokens"] == limit, key)
    ids = row["ids"]
    require(len(ids) == row["tokens"] <= limit, key)
    require(row["stop"] in ("bos", "assistant_end", "length"), key)
    require((row["stop"] == "length") == (len(ids) == limit), key)
    require(all(type(i) is int and 0 <= i < 32768 and i not in (32759, 32763)
                for i in ids), key)
    if enc:
        require(enc.decode(ids) == row["text"], key)
        require(len(prompt_ids(enc, name, group, q)) == row["input_tokens"], key)


def read_full(name, baseline, enc=None, folder=FULL):
    path = folder / f"{name}.jsonl"
    meta = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    expected = dict(model=name, **MODELS[name], tokenizer_sha256=TOKENIZER_SHA,
                    temperature=TEMP, top_k=TOP_K, context=CONTEXT)
    for field, value in expected.items():
        require(meta[field] == value, (name, field))
    for p in ("prompts.json", "assets.py", "experiment.py", "model.py", "run.py",
              "full_context.py"):
        verify(ROOT / p, meta["files"][p])
    verify(path, meta["output_sha256"])
    tasks = list(plan(name))
    lines = path.read_text(encoding="utf-8").splitlines()
    require(len(lines) == meta["batch"] == len(tasks), name)
    for task, line in zip(tasks, lines, strict=True):
        key = name, *task
        row = json.loads(line)
        validate_row(row, key, baseline[key], enc)
        yield key, row


def load_reviews(path, rows):
    with path.open(encoding="utf-8", newline="") as f:
        reviews = list(csv.DictReader(f))
    summary = summarize(rows, reviews)
    keyed = {(r["model"], r["group"], r["question"], int(r["seed"])): r for r in reviews}
    return keyed, summary


def pair_type(old, new):
    shared = 0
    for a, b in zip(old["ids"], new["ids"]):
        if a != b:
            break
        shared += 1
    if shared != old["tokens"]:
        return "diverged", shared
    if new["tokens"] == shared and new["stop"] == old["stop"]:
        return "identical", shared
    if old["stop"] == "length":
        if new["tokens"] == shared:
            return "terminated_at_boundary", shared
        return "extended", shared
    return "diverged", shared


def windows(ids, start=0, n=8):
    """Count windows by last token, including those spanning the old boundary."""
    grams = [tuple(ids[i-n:i]) for i in range(n, len(ids) + 1)]
    boundary = max(0, start - n + 1)
    total = len(grams) - boundary
    return total, total - (len(set(grams)) - len(set(grams[:boundary])))


def repetition_stats(rows, offset=None):
    total, repeated = 0, 0
    for key, row in rows.items():
        n, r = windows(row["ids"], offset[key]["tokens"] if offset else 0)
        total += n
        repeated += r
    return dict(windows=total, repeated=repeated,
                percent=round(100 * repeated / total, 1) if total else None)


def repetition_by_span(rows, width=256):
    """Count by output position. Windows crossing a boundary belong to the later span."""
    values = []
    longest = max(row["tokens"] for row in rows.values())
    for start in range(0, longest, width):
        end = min(start + width, longest)
        counts = [windows(row["ids"][:end], start) for row in rows.values()
                  if row["tokens"] > start]
        total, repeated = map(sum, zip(*counts))
        values.append(dict(start=start + 1, end=end, samples=len(counts), windows=total,
                           repeated=repeated, percent=round(100 * repeated / total, 1) if total else None))
    return values


def compare(enc=None):
    first = dict(pair for name in MODELS for pair in records(name, enc))
    full = dict(pair for name in MODELS for pair in read_full(name, first, enc))
    before, initial = load_reviews(RESULTS / "review.csv", first)
    after, current = load_reviews(FULL / "review.csv", full)
    pairs = []
    for key, old in first.items():
        new = full[key]
        name, group, q, seed = key
        kind, shared = pair_type(old, new)
        if kind == "extended" and new["text"].startswith(old["text"]):
            require(after[key]["quote"] in new["text"][len(old["text"]):], (key, "tail quote"))
        changes = {c: [int(before[key][c]), int(after[key][c])] for c in CRITERIA
                   if before[key][c] != after[key][c]}
        pairs.append(dict(model=name, group=group, question=q, seed=seed, match=kind,
                          common_prefix_tokens=shared, input_tokens=new["input_tokens"],
                          max_new_tokens=new["max_new_tokens"], old_tokens=old["tokens"],
                          new_tokens=new["tokens"], delta_tokens=new["tokens"] - old["tokens"],
                          old_stop=old["stop"], new_stop=new["stop"], changes=changes,
                          qualifies=verdict(group, {c: int(after[key][c]) for c in CRITERIA})))
    arms = []
    for old, new in zip(initial["arms"], current["arms"], strict=True):
        arm = old["model"], old["group"]
        require((new["model"], new["group"]) == arm, arm)
        subset = {k: v for k, v in full.items() if k[:2] == arm}
        prefix = {k: first[k] for k in subset}
        extended = {k: v for k, v in subset.items() if pair_type(first[k], v)[0] == "extended"}
        arms.append(dict(before=old, after=new, old_repetition=repetition_stats(prefix),
                         full_repetition=repetition_stats(subset),
                         additional_repetition=repetition_stats(extended, prefix),
                         by_position=repetition_by_span(subset)))
    return dict(arms=arms, matches=Counter(p["match"] for p in pairs),
                delta_tokens=sum(p["delta_tokens"] for p in pairs),
                qualifying_open_samples=current["qualifying_open_samples"], pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, help="Decode both experiments' token IDs")
    args = parser.parse_args()
    print(json.dumps(compare(tokenizer(args.weights) if args.weights else None), indent=2))
