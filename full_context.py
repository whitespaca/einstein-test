"""Regenerate the original arms up to each checkpoint's native 2048-token context."""
import argparse
import json
from pathlib import Path
import platform
import time

import tiktoken
import torch

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from experiment import LIMIT, ROOT, TEMP, TOP_K, plan, prompt_ids
from model import CONTEXT, Decoder, load_weights
from run import now, sample

SOURCES = ("prompts.json", "assets.py", "experiment.py", "model.py", "run.py", "full_context.py")


def budgets(prompts, context=CONTEXT):
    if not prompts or any(not 0 < len(p) < context for p in prompts):
        raise ValueError("Each input must leave room for a new token")
    return [context - len(p) for p in prompts]


def reclaim_padding(decoder, active):
    """Free only masked columns. Preserve the rotary index of every active row."""
    shift = int(decoder.padding[active].min())
    if shift <= 0:
        raise ValueError("No common padding left to reclaim")
    end = decoder.offset
    for layer in decoder.cache:
        # Copy one layer at a time. Source and destination overlap.
        layer[..., :end-shift, :].copy_(layer[..., shift:end, :].clone())
    decoder.offset -= shift
    decoder.padding = (decoder.padding - shift).clamp_min(0)


@torch.inference_mode()
def generate(weights, enc, prompts, seeds, progress, context=CONTEXT):
    limits = budgets(prompts, context)
    width = max(map(len, prompts))
    bos = enc.encode_single_token("<|bos|>")
    stop = {bos: "bos", enc.encode_single_token("<|assistant_end|>"): "assistant_end"}
    padding = torch.tensor([width - len(p) for p in prompts])
    x = torch.tensor([[bos] * (width - len(p)) + p for p in prompts])
    decoder = Decoder(weights, padding, context)
    rng = [torch.Generator().manual_seed(s) for s in seeds]
    output = [[] for _ in prompts]
    ended = [None] * len(prompts)
    batch = list(range(len(prompts)))

    for step in range(1, max(limits) + 1):
        live = [j for j, i in enumerate(batch) if ended[i] is None]
        if not live:
            break
        # Match the original 16-row batch through step 512. If many rows have
        # stopped by then, release their KV storage for the long continuation.
        if step == LIMIT + 1 and len(live) * 2 <= len(batch):
            kept = Decoder(weights, decoder.padding[live], context)
            kept.offset = decoder.offset
            for new, old in enumerate(live):
                kept.cache[:, :, new, :, :kept.offset].copy_(decoder.cache[:, :, old, :, :kept.offset])
            decoder = kept
            batch = [batch[j] for j in live]
            x = x[live]
            live = list(range(len(batch)))
        if decoder.offset == context:
            reclaim_padding(decoder, live)
        logits = decoder.step(x)
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite logits")
        tokens = [bos] * len(batch)
        for j in live:
            i = batch[j]
            token = sample(logits[j], rng[i])
            tokens[j] = token
            if token in stop:
                ended[i] = stop[token]
            else:
                output[i].append(token)
                if len(output[i]) == limits[i]:
                    ended[i] = "length"
        if step == 1 or step % 64 == 0 or all(ended):
            progress(step, output, ended)
        x = torch.tensor(tokens)[:, None]
    if not all(ended):
        raise RuntimeError("Unfinished sample")
    return list(zip(output, ended))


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
    limits = budgets(prompts)
    meta = dict(model=name, **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batch=len(tasks), temperature=TEMP, top_k=TOP_K, context=CONTEXT,
                files={p: digest(ROOT / p) for p in SOURCES}, started=now())
    print(meta, "budgets", limits, flush=True)
    start = time.monotonic()

    def progress(step, output, ended):
        print(f"{now()} step {step}, active {ended.count(None)}, "
              f"{time.monotonic()-start:.1f}s", flush=True)
        # Snapshot for monitoring only. Generation never reads previous answers.
        snapshot = out / f"{name}.part"
        tmp = out / f"{name}.tmp.part"
        tmp.write_text(json.dumps(dict(step=step, ids=output, stop=ended)), encoding="utf-8")
        tmp.replace(snapshot)

    answers = generate(weights, enc, prompts, [s for _, _, s in tasks], progress)
    meta["finished"] = now()
    with raw.open("x", encoding="utf-8") as f:
        for (group, q, seed), prompt, limit, (ids, end) in zip(tasks, prompts, limits, answers):
            row = dict(model=name, group=group, question=q, seed=seed, input_tokens=len(prompt),
                       max_new_tokens=limit, stop=end, tokens=len(ids), text=enc.decode(ids), ids=ids)
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
    meta["output_sha256"] = digest(raw)
    manifest.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    (out / f"{name}.part").unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-full"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.model, args.weights, args.out, args.threads)
