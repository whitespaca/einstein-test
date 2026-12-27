"""Run one complete arm without network or an outside model."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import time

import tiktoken
import torch

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from experiment import LIMIT, ROOT, TEMP, TOP_K, plan, prompt_ids
from model import Decoder, load_weights


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sample(row, rng):
    vals, ids = torch.topk(row, TOP_K)
    k = torch.multinomial(torch.softmax(vals / TEMP, dim=-1), 1, generator=rng)
    return ids[k].item()


@torch.inference_mode()
def generate(weights, enc, prompts, seeds):
    width = max(map(len, prompts))
    bos = enc.encode_single_token("<|bos|>")
    stop = {bos: "bos", enc.encode_single_token("<|assistant_end|>"): "assistant_end"}
    padding = torch.tensor([width - len(p) for p in prompts])
    x = torch.tensor([[bos] * (width - len(p)) + p for p in prompts])
    decoder = Decoder(weights, padding, width + LIMIT)
    rng = [torch.Generator().manual_seed(s) for s in seeds]
    output = [[] for _ in prompts]
    ended = [None] * len(prompts)
    start = time.monotonic()
    for step in range(LIMIT):
        logits = decoder.step(x)
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite logits")
        tokens = []
        for i, row in enumerate(logits):
            token = bos if ended[i] else sample(row, rng[i])
            tokens.append(token)
            if ended[i] is None:
                if token in stop:
                    ended[i] = stop[token]
                else:
                    output[i].append(token)
        if step % 32 == 0 or step == LIMIT - 1:
            print(f"{now()} step {step+1}, active {ended.count(None)}, "
                  f"{time.monotonic()-start:.1f}s", flush=True)
        if all(ended):
            break
        x = torch.tensor(tokens)[:, None]
    return [(ids, end or "length") for ids, end in zip(output, ended)]


def run(name, folder, out, threads):
    out.mkdir(parents=True, exist_ok=True)
    raw = out / f"{name}.jsonl"
    manifest = out / f"{name}.json"
    if raw.exists() or manifest.exists():
        raise FileExistsError("Choose an empty output location for this model")
    torch.set_num_threads(threads)
    spec = MODELS[name]
    path = folder / f"{name}.pt"
    enc = tokenizer(folder)
    verify(path, spec["sha256"])
    print(now(), name, "verified", flush=True)
    weights = load_weights(path)
    tasks = list(plan(name))
    prompts = [prompt_ids(enc, name, group, q) for group, q, _ in tasks]
    meta = dict(model=name, **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batch=len(tasks), temperature=TEMP, top_k=TOP_K, max_new_tokens=LIMIT,
                files={p: digest(ROOT / p) for p in ("prompts.json", "experiment.py",
                       "model.py", "run.py", "assets.py")}, started=now())
    print(meta, "input lengths", list(map(len, prompts)), flush=True)
    answers = generate(weights, enc, prompts, [s for _, _, s in tasks])
    meta["finished"] = now()
    with raw.open("x", encoding="utf-8") as f:
        for (group, q, seed), prompt, (ids, end) in zip(tasks, prompts, answers):
            row = dict(model=name, group=group, question=q, seed=seed, input_tokens=len(prompt),
                       stop=end, tokens=len(ids), text=enc.decode(ids), ids=ids)
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
    meta["output_sha256"] = digest(raw)
    manifest.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.model, args.weights, args.out, args.threads)
