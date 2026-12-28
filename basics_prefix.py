"""Exploratory replication of the numeric batch with a neutral assistant prefix."""
import argparse
import json
from pathlib import Path
import platform

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from basics import (CONTEXT, FILES, LIMIT, MINIMUM, generate, key, plan, prompt,
                    question, sampling_seed, templates)
from dialogue import create_json
from experiment import ROOT, TEMP, TOP_K

PREFIX = "The answer is"
ADDITIONAL_FILES = ("basics_prefix.py", "basics_prefix.md")


def run(folder, out, threads):
    import tiktoken
    import torch
    from model import load_weights
    from run import now

    torch.set_num_threads(threads)
    enc = tokenizer(folder)
    spec = MODELS["v11"]
    path = folder/"v11.pt"
    verify(path, spec["sha256"])
    print(now(), "v11 verified", flush=True)
    weights = load_weights(path)
    cases = plan()["numbers"]
    tpl = templates(enc)
    prefix_ids = enc.encode_ordinary(PREFIX)
    prompts = [prompt(c, tpl, {}) + prefix_ids for c in cases]
    seeds = [sampling_seed(c) for c in cases]
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                temperature=TEMP, top_k=TOP_K, context=CONTEXT, boundary_from=MINIMUM,
                max_new_tokens=LIMIT, prefix=PREFIX, prefix_ids=prefix_ids, batch=len(cases),
                files={p: digest(ROOT/p) for p in FILES + ADDITIONAL_FILES}, started=now())
    print(now(), "prefix inputs", list(map(len, prompts)), flush=True)

    def progress(step, active):
        print(now(), "prefix", step, "active", active, flush=True)

    raw = out/"numbers.jsonl"
    with torch.inference_mode(), raw.open("x", encoding="utf-8") as f:
        batch = generate(weights, enc, tpl, prompts, seeds, progress)
        for case, p, seed, (ids, stop) in zip(cases, prompts, seeds, batch, strict=True):
            q, g, s = case
            row = dict(id=key(case), task=q, group=g, seed=s, sampling_seed=seed, prior=[],
                       question=question(case), prefix=PREFIX, input_tokens=len(p), input_ids=p,
                       tokens=len(ids), ids=ids, text=enc.decode(ids), stop=stop)
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
    meta["outputs"] = {raw.name: digest(raw)}
    meta["finished"] = now()
    create_json(out/"manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-prefix"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
