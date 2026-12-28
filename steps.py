"""Matched A/B/C follow-ups on GPT-1900 v11's exact round-trip statement."""
import argparse
import json
from pathlib import Path
import platform
import re

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from dialogue import CONTEXT, create_json
from experiment import ROOT, TEMP, TOP_K

SPEC = json.loads((ROOT / "steps.json").read_text(encoding="utf-8"))
SOURCE = ROOT / "results/lightclock/turn1.jsonl"
SOURCE_SHA = "4e137b9239b57d09b8edb24892869988e3ccc0b28a62cbaa9b683d8ef9b1d007"
FILES = ("steps.py", "steps.json", "steps_protocol.md", "step_cache.py", "model.py",
         "experiment.py", "run.py", "dialogue.py", "assets.py", "results/lightclock/turn1.jsonl")
STEPS = dict(SPEC["questions"])
CASES = [(arm, seed) for arm in "ABC" for seed in SPEC["seeds"]]
ANCHOR = 22
MINIMUM = 64


def origin():
    verify(SOURCE, SOURCE_SHA)
    rows = map(json.loads, SOURCE.read_text(encoding="utf-8").splitlines())
    row, = [r for r in rows if all(r[k] == SPEC["source"][k] for k in ("arm", "seed", "turn"))]
    if len(row["input_ids"]) != 484 or len(row["ids"]) != 222:
        raise ValueError("Wrong source")
    return row


def enabled(arm, step):
    return arm != "A" or not step.endswith("d")


def seed_for(seed, step):
    return seed + 100*(int(step[:2])-1) + 50*step.endswith("d")


def ask(arm, step, first):
    parts = []
    if first and arm == "C":
        parts.append(SPEC["assumption"])
    parts.append(STEPS[step] or SPEC["check"])
    if arm != "A" and not step.endswith("d"):
        parts.append(SPEC["format"])
    return " ".join(parts)


def templates(enc):
    source = origin()
    if enc.decode(source["ids"][:ANCHOR]) != SPEC["source"]["text"]:
        raise ValueError("Wrong sentence")
    token = enc.encode_single_token
    end = token("<|assistant_end|>")

    def encode(text):
        return [token("<|user_start|>"), *enc.encode_ordinary(text),
                token("<|user_end|>"), token("<|assistant_start|>")]

    return dict(base=source["input_ids"] + source["ids"][:ANCHOR] + [end],
                end=end, bos=token("<|bos|>"),
                questions={arm: {s: encode(ask(arm, s, False)) for s in STEPS if enabled(arm, s)}
                           for arm in "ABC"},
                start_c={s: encode(ask("C", s, True)) for s in STEPS})


def prompt(template, arm, step, history):
    """Always start from the same transcript. Remove old turns in whole pairs."""
    keep = list(history)
    trim = 0

    def assemble():
        ids = template["base"].copy()
        for j, s in enumerate(keep + [step]):
            q = template["start_c"] if j == 0 and arm == "C" else template["questions"][arm]
            ids.extend(q[s])
            if s != step:
                ids.extend(history[s][trim:])
                ids.append(template["end"])
        return ids

    if len(assemble()) > CONTEXT - 192:
        while len(keep) > 1 and len(assemble()) > 1152:
            keep.pop(0)
    if len(assemble()) >= CONTEXT:
        trim = len(assemble()) - (CONTEXT - 192)
    ids = assemble()
    if len(ids) >= CONTEXT:
        raise ValueError("No room to respond")
    return ids, keep, trim


def boundary(ids, enc):
    if len(ids) < MINIMUM:
        return False
    # One short answer at a time. Never cut a clause at the threshold itself.
    tail = enc.decode(ids[-10:])
    return tail.endswith("\n\n") or bool(re.search(r'[.!?][”’"\')\]]*\s*$', tail))


def generate(engine, enc, tpl, prompts, seeds, progress):
    import torch
    from run import sample
    answers = {i: [] for i in prompts}
    rng = {i: torch.Generator().manual_seed(seeds[i]) for i in prompts}
    stop = {}
    logits = engine.prompt(prompts)
    n = 0
    while logits:
        n += 1
        live = {}
        for i, logit in logits.items():
            token = sample(logit, rng[i])
            if token in (tpl["end"], tpl["bos"]):
                stop[i] = "assistant_end" if token == tpl["end"] else "bos"
                continue
            ids = answers[i]
            ids.append(token)
            if len(ids)+len(prompts[i]) == CONTEXT:
                stop[i] = "length"
            elif boundary(ids, enc):
                stop[i] = "boundary"
            else:
                live[i] = token
        if n % 32 == 0 or not live:
            progress(n, len(live))
        logits = engine.advance(live) if live else {}
    return answers, stop


def run(folder, out, threads):
    import tiktoken
    import torch
    from model import load_weights
    from run import now
    from step_cache import Conversations

    torch.set_num_threads(threads)
    enc = tokenizer(folder)
    tpl = templates(enc)
    spec = MODELS["v11"]
    path = folder / "v11.pt"
    verify(path, spec["sha256"])
    weights = load_weights(path)
    out.mkdir(parents=True, exist_ok=False)
    create_json(out / "inputs.json", tpl)
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batch=len(CASES), temperature=TEMP, top_k=TOP_K, context=CONTEXT,
                boundary_from=MINIMUM, files={p: digest(ROOT / p) for p in FILES},
                outputs={"inputs.json": digest(out / "inputs.json")}, started=now())
    print(now(), "v11 verified, prefill", len(tpl["base"]), flush=True)
    history = [{} for _ in CASES]
    with torch.inference_mode():
        engine = Conversations(weights, len(CASES))
        engine.prime(tpl["base"])
        for s in STEPS:
            inputs, spans, seeds = {}, {}, {}
            for i, (arm, seed) in enumerate(CASES):
                if enabled(arm, s):
                    inputs[i], keep, trim = prompt(tpl, arm, s, history[i])
                    spans[i] = dict(prior=keep, trimmed_tokens=trim)
                    seeds[i] = seed_for(seed, s)
            print(now(), s, "inputs", list(map(len, inputs.values())), flush=True)

            def progress(step, active):
                print(now(), s, "tokens", step, "active", active, flush=True)

            answers, stops = generate(engine, enc, tpl, inputs, seeds, progress)
            raw = out / f"{s}.jsonl"
            with raw.open("x", encoding="utf-8") as f:
                for i, ids in answers.items():
                    arm, seed = CASES[i]
                    row = dict(arm=arm, seed=seed, step=s, sampling_seed=seeds[i],
                               question=ask(arm, s, not spans[i]["prior"]), **spans[i],
                               input_tokens=len(inputs[i]), input_ids=inputs[i],
                               stop=stops[i], tokens=len(ids), ids=ids, text=enc.decode(ids))
                    print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
                    history[i] = {k: history[i][k] for k in spans[i]["prior"]}
                    history[i][s] = ids
            meta["outputs"][raw.name] = digest(raw)
    meta["finished"] = now()
    create_json(out / "manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-steps"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
