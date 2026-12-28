"""Matched v11 prompts from arithmetic to a clock at rest. No answers or grades."""
import argparse
import json
from pathlib import Path
import platform

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from dialogue import CONTEXT, create_json
from experiment import ROOT, TEMP, TOP_K
from steps import boundary

SPEC = json.loads((ROOT / "basics.json").read_text(encoding="utf-8"))
SEEDS = SPEC["seeds"]
PAIRS = SPEC["pairs"]
LIMIT = SPEC["max_new_tokens"]
MINIMUM = SPEC["boundary_from"]
FILES = ("basics.json", "basics_protocol.md", "basics.py", "steps.py", "steps.json",
         "model.py", "run.py", "experiment.py", "dialogue.py", "assets.py")


def plan():
    """Batch groups maintain separate ID sequences even for identical prefixes."""
    def cases(questions, groups):
        return [(q, g, s) for q in questions for g in groups for s in SEEDS]

    return {
        "numbers": cases(("number", "divide"), PAIRS),
        "symbols": cases(("symbol",), PAIRS) + cases(("symbol", "algebra"), ("fresh",)),
        "transfer": cases(("clock", "given"), PAIRS),
        "controls": cases(("clock", "given", "carriage"), ("fresh",)),
    }


def key(case):
    return "-".join(map(str, case))


def sampling_seed(case):
    q, _, s = case
    return s + (0 if q in ("number", "divide") else 100 if q in ("symbol", "algebra") else 200)


def question(case):
    q, g, _ = case
    words = SPEC["questions"][q]
    if q in ("number", "divide"):
        distance, speed = PAIRS[g]
        return words.format(distance=distance, speed=speed)
    return words


def parents(case):
    q, g, s = case
    if g == "fresh" or q in ("number", "divide"):
        return []
    paths = [("number", g, s)]
    if q in ("clock", "given"):
        paths.append(("symbol", g, s))
    return [key(x) for x in paths]


def templates(enc):
    special = enc.encode_single_token
    qs = {question(x) for batch in plan().values() for x in batch}
    return dict(bos=special("<|bos|>"), end=special("<|assistant_end|>"),
                questions={q: [special("<|user_start|>"), *enc.encode_ordinary(q),
                               special("<|user_end|>"), special("<|assistant_start|>")]
                           for q in sorted(qs)})


def prompt(case, tpl, history):
    parts = [tpl["bos"]]
    for ref in parents(case):
        row = history[ref]
        parts.extend(tpl["questions"][row["question"]])
        parts.extend(row["ids"])
        parts.append(tpl["end"])
    parts.extend(tpl["questions"][question(case)])
    if len(parts) + LIMIT > CONTEXT:
        raise ValueError("History would be truncated")
    return parts


def reason(ids, enc):
    if len(ids) >= MINIMUM and boundary(ids, enc):
        return "boundary"
    if len(ids) >= LIMIT:
        return "length"
    return None


def generate(weights, enc, tpl, prompts, seeds, progress):
    import torch
    from model import Decoder
    from run import sample

    width = max(map(len, prompts))
    size = len(prompts)
    bos = tpl["bos"]
    pad = [width - len(p) for p in prompts]
    decoder = Decoder(weights, torch.tensor(pad), width + LIMIT)
    x = torch.tensor([[bos]*n + p for n, p in zip(pad, prompts, strict=True)])
    generators = [torch.Generator().manual_seed(s) for s in seeds]
    answers = [[] for _ in prompts]
    stops = [None] * size
    # Avoid full-width temporary tensors on the longer multi-turn inputs.
    for block in x.split(96, dim=1):
        logits = decoder.step(block)
    for step in range(1, LIMIT + 1):
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite logits")
        tokens = [bos]*size
        for i, values in enumerate(logits):
            if stops[i]:
                continue
            token = sample(values, generators[i])
            if token in (bos, tpl["end"]):
                stops[i] = "bos" if token == bos else "assistant_end"
            else:
                answers[i].append(token)
                stops[i] = reason(answers[i], enc)
                tokens[i] = token
        if step % 32 == 0 or all(stops):
            progress(step, stops.count(None))
        if all(stops):
            break
        logits = decoder.step(torch.tensor(tokens)[:, None])
    return zip(answers, stops, strict=True)


def run(folder, out, threads):
    import tiktoken
    import torch
    from model import load_weights
    from run import now

    torch.set_num_threads(threads)
    enc = tokenizer(folder)
    tpl = templates(enc)
    spec = MODELS["v11"]
    path = folder / "v11.pt"
    verify(path, spec["sha256"])
    print(now(), "v11 verified", flush=True)
    weights = load_weights(path)
    out.mkdir(parents=True, exist_ok=False)
    create_json(out / "inputs.json", tpl)
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batches={name: len(cases) for name, cases in plan().items()},
                temperature=TEMP, top_k=TOP_K, context=CONTEXT, boundary_from=MINIMUM,
                max_new_tokens=LIMIT, files={p: digest(ROOT / p) for p in FILES},
                outputs={"inputs.json": digest(out / "inputs.json")}, started=now())
    history = {}
    with torch.inference_mode():
        for name, cases in plan().items():
            prompts = [prompt(case, tpl, history) for case in cases]
            seeds = [sampling_seed(case) for case in cases]
            print(now(), name, "inputs", list(map(len, prompts)), flush=True)

            def progress(step, active):
                print(now(), name, step, "active", active, flush=True)

            batch = generate(weights, enc, tpl, prompts, seeds, progress)
            raw = out / f"{name}.jsonl"
            with raw.open("x", encoding="utf-8") as f:
                for case, p, seed, (ids, stop) in zip(cases, prompts, seeds, batch, strict=True):
                    q, g, s = case
                    row = dict(id=key(case), task=q, group=g, seed=s, sampling_seed=seed,
                               prior=parents(case), question=question(case), input_tokens=len(p),
                               input_ids=p, tokens=len(ids), ids=ids, text=enc.decode(ids), stop=stop)
                    print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
                    history[key(case)] = row
            meta["outputs"][raw.name] = digest(raw)
    meta["finished"] = now()
    create_json(out / "manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-basics"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
