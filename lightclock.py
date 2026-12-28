"""Branch at GPT-1900 v11's two-observer claim and pose a light clock problem."""
import argparse
import json
from pathlib import Path
import platform

import clocks
from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from dialogue import CONTEXT, RESERVE, create_json
from experiment import ROOT, TEMP, TOP_K

QUESTIONS = json.loads((ROOT / "lightclock_questions.json").read_text(encoding="utf-8"))
SOURCE = ROOT / "results/clocks/turn3.jsonl"
SOURCE_SHA = "8eeec771721a87df43811abe252f5d16148b3677f1c0138b71b352143b6e2001"
PRIOR = ROOT / "results/clocks/turn2.jsonl"
SOURCES = ("lightclock.py", "results/clocks/turn2.jsonl", "lightclock_protocol.md", "lightclock_questions.json",
           "results/clocks/turn3.jsonl", *clocks.SOURCES)
CLAIM = slice(657, 699)
OMIT = slice(249, 994)
ARMS = ("prefix", "sentence")
TURNS = len(QUESTIONS["steps"])


def origin():
    verify(SOURCE, SOURCE_SHA)
    rows = map(json.loads, SOURCE.read_text(encoding="utf-8").splitlines())
    row, = [r for r in rows if all(r[k] == QUESTIONS["source"][k]
                                  for k in ("arm", "seed", "turn"))]
    if len(row["input_ids"]) != 1072 or len(row["ids"]) != 816 or row["stop"] != "assistant_end":
        raise ValueError("Unexpected previous reply")
    return row


def plan():
    for arm in ARMS:
        for seed in QUESTIONS["seeds"]:
            yield arm, seed


def question(index, show_device):
    setup = QUESTIONS["apparatus"] + "\n\n" if show_device else ""
    return setup + QUESTIONS["steps"][index]


def templates(enc):
    verify(PRIOR, "4783d279f2e7f20f3820d5dd7e2a8877b9957eac33a0877839a47eba0ea9ae15")
    source = origin()
    key = source["arm"], source["seed"]
    rows = map(json.loads, PRIOR.read_text(encoding="utf-8").splitlines())
    prior, = [r for r in rows if (r["arm"], r["seed"]) == key]
    if enc.decode(source["ids"][CLAIM]) != QUESTIONS["source"]["sentence"]:
        raise ValueError("Source or boundary mismatch")
    token = enc.encode_single_token
    close = token("<|assistant_end|>")

    def encode(text):
        return [token("<|user_start|>"), *enc.encode_ordinary(text),
                token("<|user_end|>"), token("<|assistant_start|>")]

    removed = encode(prior["question"]) + prior["ids"] + [close]
    if source["input_ids"][OMIT] != removed or source["input_ids"][OMIT.stop:] != encode(source["question"]):
        raise ValueError("Expected exactly one old exchange to be omitted")
    return {**{label: [encode(question(i, show)) for i in range(TURNS)]
               for label, show in (("with_device", True), ("plain", False))}, "end": close}


def context(template, source, arm, history):
    """Keep the chosen sentence, apparatus and most recent turn verbatim."""
    index = len(history)
    if arm not in ARMS or index >= TURNS:
        raise ValueError("Unknown condition or turn")
    start = 0 if arm == "prefix" else CLAIM.start
    prompt = source["input_ids"]
    base = prompt[:OMIT.start] + prompt[OMIT.stop:]
    keep = list(range(index))
    close = [template["end"]]
    trim = 0

    def assemble():
        ids = base + source["ids"][start:CLAIM.stop] + close
        for n, i in enumerate(keep + [index]):
            ids += template["plain" if n else "with_device"][i]
            if i != index:
                ids += history[i][trim:] + close
        return ids

    limit = CONTEXT - RESERVE
    if len(assemble()) > limit:
        start = CLAIM.start
    while len(keep) > 1 and len(assemble()) > limit:
        keep.pop(0)
    if keep and len(assemble()) >= CONTEXT:
        trim = min(len(history[-1]), len(assemble()) - limit)
    ids = assemble()
    if len(ids) >= CONTEXT:
        raise ValueError("No space to answer")
    return ids, dict(claim_span=[start, CLAIM.stop], prior_turns=[i+1 for i in keep],
                     device_turn=(keep[0] if keep else index)+1, trimmed_tokens=trim)


def run(folder, out, threads):
    import torch
    import tiktoken
    from full_context import generate
    from model import CONTEXT as model_limit, load_weights
    from run import now

    if model_limit != CONTEXT:
        raise ValueError("Unexpected model context")
    torch.set_num_threads(threads)
    enc = tokenizer(folder)
    row = origin()
    template = templates(enc)
    spec = MODELS["v11"]
    path = folder / "v11.pt"
    verify(path, spec["sha256"])
    weights = load_weights(path)
    out.mkdir(parents=True, exist_ok=False)
    create_json(out / "inputs.json", template)
    cases = list(plan())
    history = {key: [] for key in cases}
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batch=len(cases), temperature=TEMP, top_k=TOP_K, context=CONTEXT,
                reserve=RESERVE, omitted_input=[OMIT.start, OMIT.stop],
                files={p: digest(ROOT / p) for p in SOURCES},
                outputs={"inputs.json": digest(out / "inputs.json")}, started=now())
    print(now(), "v11 verified", flush=True)
    for t in range(TURNS):
        inputs, kept = zip(*(context(template, row, a, history[a, s]) for a, s in cases))
        seeds = [s + 100*t for a, s in cases]
        print(now(), "turn", t+1, "input lengths", list(map(len, inputs)), flush=True)

        def progress(step, output, ended):
            print(now(), "turn", t+1, "step", step, "active", ended.count(None), flush=True)

        replies = generate(weights, enc, inputs, seeds, progress)
        raw = out / f"turn{t+1}.jsonl"
        with raw.open("x", encoding="utf-8") as f:
            for key, prompt, spans, sample_seed, (ids, stop) in zip(
                    cases, inputs, kept, seeds, replies, strict=True):
                arm, seed = key
                answer = dict(arm=arm, seed=seed, turn=t+1, sampling_seed=sample_seed,
                              question=question(t, not history[key]), **spans, input_tokens=len(prompt),
                              input_ids=prompt, stop=stop, tokens=len(ids), text=enc.decode(ids), ids=ids)
                print(json.dumps(answer, ensure_ascii=False, separators=(",", ":")), file=f)
                history[key].append(ids)
        meta["outputs"][raw.name] = digest(raw)
    meta["finished"] = now()
    create_json(out / "manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-lightclock"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
