"""Continue each successful clock answer verbatim. No hints or choices in the new turns."""
import argparse
from pathlib import Path

from assets import digest
from audit_choice_reverse import branch_points
from basics import CONTEXT, LIMIT, SPEC as BASICS, reason, sampling_seed
from choice import ROOT, SPEC, encode_question, load, source, write_rows
from dialogue import create_json

STAGES = SPEC["followup_order"]
EXTRA = ("choice_follow.py", "step_cache.py", "audit_choice.py", "audit_choice_reverse.py",
         "choice_reverse.py", "choice_reverse.md")
INPUTS = ("review.csv", "manifest.json", "reverse/manifest.json")


def query(stage):
    return BASICS["followup"][stage]


def following(previous, end, question_ids):
    ids = previous["input_ids"] + previous["ids"] + [end] + question_ids
    if len(ids)+LIMIT > CONTEXT:
        raise ValueError("No room for an intact conversation")
    return ids


def next_seed(root, stage):
    return sampling_seed(source(root["item"], root["seed"])) + 100*(1+STAGES.index(stage))


def generate_cached(engine, enc, tpl, prompts, seeds, progress):
    import torch
    from run import sample

    rng = [torch.Generator().manual_seed(s) for s in seeds]
    answers = [[] for _ in seeds]
    stops = [None]*len(seeds)
    logits = engine.prompt(dict(enumerate(prompts)))
    for n in range(1, LIMIT+1):
        active = {}
        for i, vec in logits.items():
            token = sample(vec, rng[i])
            if token in (tpl["bos"], tpl["end"]):
                stops[i] = "bos" if token == tpl["bos"] else "assistant_end"
            else:
                answers[i].append(token)
                stops[i] = reason(answers[i], enc)
                if not stops[i]:
                    active[i] = token
        if n % 32 == 0 or not active:
            progress(n, len(active))
        if not active:
            break
        logits = engine.advance(active)
    return zip(answers, stops, strict=True)


def run(folder, source_dir, out, threads):
    import torch
    from run import now
    from step_cache import Conversations

    roots = branch_points(source_dir)
    if not roots:
        raise ValueError("No successful clock answer")
    enc, tpl, weights, meta = load(folder, threads)
    out.mkdir(parents=True, exist_ok=False)
    meta["files"].update({f: digest(ROOT/f) for f in EXTRA})
    meta["parents"] = {name: digest(source_dir/name) for name in INPUTS}
    meta["branches"] = list(roots)
    questions = {s: encode_question(enc, query(s)) for s in STAGES}
    create_json(out/"questions.json", questions)
    meta["outputs"]["questions.json"] = digest(out/"questions.json")
    print(now(), "branches", list(roots), flush=True)
    records = {s: [] for s in STAGES}
    with torch.inference_mode():
        for index in range(0, len(roots), 6):
            keys = list(roots)[index:index+6]
            prev = [roots[k] for k in keys]
            engine = Conversations(weights, len(keys))
            for stage in STAGES:
                prompts = [following(row, tpl["end"], questions[stage]) for row in prev]
                seeds = [next_seed(roots[k], stage) for k in keys]
                print(now(), stage, "inputs", list(map(len, prompts)), flush=True)

                def progress(n, active):
                    print(now(), stage, n, "active", active, flush=True)

                batch = generate_cached(engine, enc, tpl, prompts, seeds, progress)
                prev = []
                for k, prompt, seed, (ids, stop) in zip(keys, prompts, seeds, batch, strict=True):
                    row = dict(id=f"{k}-{stage}", branch=k, stage=stage, question=query(stage),
                               sampling_seed=seed, input_tokens=len(prompt), input_ids=prompt,
                               ids=ids, tokens=len(ids), text=enc.decode(ids), stop=stop)
                    prev.append(row)
                records[stage].extend(prev)
                if index+len(keys) == len(roots):
                    write_rows(out, stage, records[stage], meta)
            del engine
    meta["finished"] = now()
    create_json(out/"manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--source", type=Path, default=ROOT/"results/choice")
    parser.add_argument("--out", type=Path, default=Path("rerun-choice/follow"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.source, args.out, args.threads)
