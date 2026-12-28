"""Generate matched free and multiple-choice replies plus a separate label readout."""
import argparse
import json
from pathlib import Path
import platform

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from basics import (CONTEXT, FILES as SOURCE, LIMIT, MINIMUM, SEEDS, generate,
                    question, sampling_seed, templates as source_templates)
from dialogue import create_json
from experiment import ROOT, TEMP, TOP_K

SPEC = json.loads((ROOT/"choice.json").read_text(encoding="utf-8"))
ITEMS = SPEC["items"]
LETTERS = SPEC["labels"]
PREFIX = SPEC["prefix"]
CLOCKS = ("clock", "given")
FILES = ("choice.py", "choice.json", "choice_protocol.md", *SOURCE)
MODES = ("free", "mc")


def source(item, seed):
    return (*ITEMS[item]["source"], seed)


def options(item, seed):
    arr = ITEMS[item]["options"]
    k = SEEDS.index(seed)
    return arr[k:] + arr[:k]


def ask(item, seed, mode):
    original = question(source(item, seed))
    if mode == "free":
        return original
    if mode != "mc":
        raise ValueError(mode)
    stem, sep, _ = original.rpartition(" Give ")
    if not sep:
        raise ValueError("Missing response instruction")
    lines = [f"{label}) {opt}" for label, opt in zip(LETTERS, options(item, seed), strict=True)]
    return "\n".join([stem, *lines, SPEC["instruction"]])


def key(mode, item, seed):
    return f"{mode}-{item}-{seed}"


def groups():
    order = SPEC["order"]
    return {f"batch{i//3+1}": [(q, s) for q in order[i:i+3] for s in SEEDS]
            for i in range(0, len(order), 3)}


def encode_question(enc, text):
    special = enc.encode_single_token
    return [special("<|user_start|>"), *enc.encode_ordinary(text),
            special("<|user_end|>"), special("<|assistant_start|>")]


def templates(enc):
    tpl = source_templates(enc)
    for group in groups().values():
        for item, seed in group:
            q = ask(item, seed, "mc")
            tpl["questions"][q] = encode_question(enc, q)
    tpl["prefix"] = enc.encode_ordinary(PREFIX)
    tpl["labels"] = {label: enc.encode_single_token(" "+label) for label in LETTERS}
    for label, token in tpl["labels"].items():
        if enc.encode_ordinary(PREFIX+" "+label) != tpl["prefix"]+[token]:
            raise ValueError("Label is not exactly one continuation token")
    return tpl


def start(tpl, item, seed, mode):
    q = ask(item, seed, "mc" if mode == "restricted" else mode)
    ids = [tpl["bos"], *tpl["questions"][q]]
    if mode == "restricted":
        ids += tpl["prefix"]
    return dict(id=key(mode, item, seed), item=item, mode=mode, seed=seed,
                question=q, input_tokens=len(ids), input_ids=ids)


def top_label(scores):
    top = [k for k in LETTERS if scores[k] == max(scores.values())]
    return top[0] if len(top) == 1 else None


def score(weights, tpl, rows):
    import torch
    from model import Decoder

    width = max(r["input_tokens"] for r in rows)
    pad = [width - r["input_tokens"] for r in rows]
    decoder = Decoder(weights, torch.tensor(pad), width)
    batch = torch.tensor([[tpl["bos"]]*n+r["input_ids"] for n, r in zip(pad, rows, strict=True)])
    for block in batch.split(96, dim=1):
        logits = decoder.step(block)
    if not torch.isfinite(logits).all():
        raise ValueError("Non-finite logit")
    for row, vec in zip(rows, logits, strict=True):
        scores = {s: vec[tpl["labels"][s]].item() for s in LETTERS}
        selected = top_label(scores)
        row.update(prefix=PREFIX, logits=scores, log_partition=torch.logsumexp(vec.double(), 0).item(),
                   selected=selected, ids=[tpl["labels"][selected]] if selected else [],
                   text=(" "+selected) if selected else "", tokens=int(bool(selected)),
                   stop="restricted" if selected else "tie")


def write_rows(folder, name, rows, meta):
    raw = folder/(name+".jsonl")
    with raw.open("x", encoding="utf-8") as f:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
    meta["outputs"][raw.name] = digest(raw)


def load(folder, threads):
    import tiktoken
    import torch
    from model import load_weights
    from run import now

    torch.set_num_threads(threads)
    enc = tokenizer(folder)
    tpl = templates(enc)
    spec = MODELS["v11"]
    path = folder/"v11.pt"
    verify(path, spec["sha256"])
    print(now(), "v11 verified", flush=True)
    weights = load_weights(path)
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                temperature=TEMP, top_k=TOP_K, context=CONTEXT, boundary_from=MINIMUM,
                max_new_tokens=LIMIT, files={p: digest(ROOT/p) for p in FILES},
                outputs={}, started=now())
    return enc, tpl, weights, meta


def run(folder, out, threads):
    import torch
    from run import now

    out.mkdir(parents=True, exist_ok=False)
    enc, tpl, weights, meta = load(folder, threads)
    create_json(out/"inputs.json", tpl)
    meta["outputs"]["inputs.json"] = digest(out/"inputs.json")
    with torch.inference_mode():
        restricted = []
        for name, cases in groups().items():
            rows = [start(tpl, q, s, "restricted") for q, s in cases]
            print(now(), "restricted", name, "width", max(r["input_tokens"] for r in rows), flush=True)
            score(weights, tpl, rows)
            restricted.extend(rows)
        write_rows(out, "restricted", restricted, meta)

        for name, cases in groups().items():
            rows = [start(tpl, q, s, mode) for mode in MODES for q, s in cases]
            prompts = [r["input_ids"] for r in rows]
            seeds = [sampling_seed(source(r["item"], r["seed"])) for r in rows]
            if max(map(len, prompts))+LIMIT > CONTEXT:
                raise ValueError("Not enough room for a complete reply")
            print(now(), name, "batch", len(rows), "width", max(map(len, prompts)), flush=True)

            def progress(step, active):
                print(now(), name, step, "active", active, flush=True)

            batch = generate(weights, enc, tpl, prompts, seeds, progress)
            for row, seed, (ids, stop) in zip(rows, seeds, batch, strict=True):
                row.update(sampling_seed=seed, ids=ids, text=enc.decode(ids), tokens=len(ids), stop=stop)
            write_rows(out, name, rows, meta)
    meta["finished"] = now()
    create_json(out/"manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-choice"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
