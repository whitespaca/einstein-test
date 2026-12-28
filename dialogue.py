"""Three real conversational turns from a pinned GPT-1900 v11 generation."""
import argparse
import json
from pathlib import Path
import platform

from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from experiment import ROOT, TEMP, TOP_K, prompt_ids

QUESTIONS = json.loads((ROOT / "dialogue_questions.json").read_text(encoding="utf-8"))
SOURCE = ROOT / "results/full/v11.jsonl"
SOURCE_SHA = "a0e133d4a6bf7076c09beb6796eb8be0d2c3a1d6d85199d4aa52ab1ab7adc5a3"
SENTENCE = slice(528, 561)  # zero-based, end exclusive
CONTEXT = 2048
RESERVE = 704
TURNS = 3
SOURCES = ("dialogue.py", "dialogue_questions.json", "dialogue_protocol.md", "full_context.py",
           "model.py", "run.py", "experiment.py", "assets.py", "prompts.json", "results/full/v11.jsonl")


def source_answer():
    verify(SOURCE, SOURCE_SHA)
    matches = [r for r in map(json.loads, SOURCE.read_text(encoding="utf-8").splitlines())
               if all(r[k] == QUESTIONS["source"][k] for k in ("model", "group", "question", "seed"))]
    row, = matches
    if len(row["ids"]) != 654 or row["stop"] != "assistant_end":
        raise ValueError("Unexpected source transcript")
    return row


def plan():
    for start in ("anchor", "complete"):
        for style in ("focused", "generic"):
            for seed in QUESTIONS["seeds"]:
                yield start, style, seed


def templates(enc):
    row = source_answer()
    if enc.decode(row["ids"]) != row["text"] or enc.decode(row["ids"][SENTENCE]) != QUESTIONS["source"]["sentence"]:
        raise ValueError("Invalid source or sentence boundary")
    special = enc.encode_single_token
    turns = {}
    for style in ("focused", "generic"):
        turns[style] = [[special("<|user_start|>"), *enc.encode_ordinary(q),
                         special("<|user_end|>"), special("<|assistant_start|>")]
                        for q in QUESTIONS[style]]
    return dict(initial=prompt_ids(enc, "v11", row["group"], row["question"]),
                end=special("<|assistant_end|>"), turns=turns)


def context(template, source_ids, start, style, history):
    """Return actual input IDs and the exact intervals retained from older turns."""
    turn = len(history)
    end = [template["end"]]
    questions = template["turns"][style]
    cut = SENTENCE.stop if start == "anchor" else len(source_ids)
    source = source_ids[:cut]
    keep = list(range(turn))
    trim = 0

    def assemble():
        ids = template["initial"] + source + end
        for j in keep:
            ids += questions[j] + history[j][trim:] + end
        return ids + questions[turn]

    if len(assemble()) > CONTEXT - RESERVE:
        source = source_ids[SENTENCE]
    while len(keep) > 1 and len(assemble()) > CONTEXT - RESERVE:
        keep.pop(0)
    if len(assemble()) >= CONTEXT:
        # Only the most recent answer is present here. Leave room to respond.
        trim = min(len(history[-1]), len(assemble()) - (CONTEXT - RESERVE))
    ids = assemble()
    if len(ids) >= CONTEXT:
        raise ValueError("Question exceeds context")
    span = [0, cut] if len(source) == cut else [SENTENCE.start, SENTENCE.stop]
    return ids, dict(source_span=span, prior_turns=[j + 1 for j in keep], trimmed_tokens=trim)


def create_json(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def run(folder, out, threads):
    import torch
    import tiktoken
    from full_context import generate
    from model import CONTEXT as MODEL_CONTEXT, load_weights
    from run import now

    if MODEL_CONTEXT != CONTEXT:
        raise ValueError("Mismatched context limit")
    out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(threads)
    spec = MODELS["v11"]
    enc = tokenizer(folder)
    template = templates(enc)
    source = source_answer()["ids"]
    create_json(out / "inputs.json", template)
    verify(folder / "v11.pt", spec["sha256"])
    weights = load_weights(folder / "v11.pt")
    cases = list(plan())
    history = {key: [] for key in cases}
    meta = dict(model="v11", **spec, tokenizer_sha256=TOKENIZER_SHA,
                params=sum(v.numel() for v in weights.values()), precision="bfloat16",
                python=platform.python_version(), torch=torch.__version__,
                tiktoken=tiktoken.__version__, device="cpu", threads=threads,
                batch=len(cases), temperature=TEMP, top_k=TOP_K, context=CONTEXT,
                reserve=RESERVE, files={p: digest(ROOT / p) for p in SOURCES},
                outputs={"inputs.json": digest(out / "inputs.json")}, started=now())
    print(meta, flush=True)
    for t in range(TURNS):
        inputs, kept = zip(*(context(template, source, a, b, history[a, b, s]) for a, b, s in cases))
        seeds = [s + 100*t for a, b, s in cases]
        print(now(), "turn", t+1, "input lengths", list(map(len, inputs)), flush=True)

        def progress(step, output, ended):
            print(now(), "turn", t+1, "step", step, "active", ended.count(None), flush=True)

        replies = generate(weights, enc, inputs, seeds, progress)
        path = out / f"turn{t+1}.jsonl"
        with path.open("x", encoding="utf-8") as f:
            for key, prompt, context_info, seed, (ids, stop) in zip(
                    cases, inputs, kept, seeds, replies, strict=True):
                start, style, base_seed = key
                row = dict(start=start, style=style, seed=base_seed, turn=t+1, sampling_seed=seed,
                           question=QUESTIONS[style][t], **context_info, input_tokens=len(prompt),
                           input_ids=prompt, stop=stop, tokens=len(ids), text=enc.decode(ids), ids=ids)
                print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=f)
                history[key].append(ids)
        meta["outputs"][path.name] = digest(path)
    meta["finished"] = now()
    create_json(out / "manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-dialogue"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
