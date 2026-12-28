"""Continue the previous v11 reply immediately after its claim about motion."""
import argparse
import json
from pathlib import Path
import platform

import dialogue
from assets import MODELS, TOKENIZER_SHA, digest, tokenizer, verify
from dialogue import CONTEXT, RESERVE, create_json
from experiment import ROOT, TEMP, TOP_K

QUESTIONS = json.loads((ROOT / "clock_questions.json").read_text(encoding="utf-8"))
SOURCE = ROOT / "results/dialogue/turn1.jsonl"
SOURCE_SHA = "0b699c59da4f22a5f74774d540381fb48acc38158ee59274d9ba7744a1e4a40d"
CLAIM = slice(155, 178)
TURNS = 1 + len(QUESTIONS["next"])
SOURCES = ("clocks.py", "clock_questions.json", "clock_protocol.md",
           "results/dialogue/turn1.jsonl", *dialogue.SOURCES)


def origin():
    """Select the exact stored prompt and answer, never a rephrased transcript."""
    verify(SOURCE, SOURCE_SHA)
    rows = map(json.loads, SOURCE.read_text(encoding="utf-8").splitlines())
    row, = [r for r in rows if all(r[k] == QUESTIONS["source"][k]
                                  for k in ("start", "style", "seed", "turn"))]
    if len(row["input_ids"]) != 846 or len(row["ids"]) != 609 or row["stop"] != "assistant_end":
        raise ValueError("Unexpected previous reply")
    return row


def plan():
    for arm in QUESTIONS["first"]:
        for seed in QUESTIONS["seeds"]:
            yield arm, seed


def questions(arm):
    return [QUESTIONS["first"][arm], *QUESTIONS["next"]]


def templates(enc):
    previous = dialogue.templates(enc)
    source = origin()
    old = dialogue.source_answer()["ids"]
    expected, _ = dialogue.context(previous, old, source["start"], source["style"], [])
    if expected != source["input_ids"] or enc.decode(source["ids"]) != source["text"]:
        raise ValueError("Previous input or output mismatched")
    if enc.decode(source["ids"][CLAIM]).strip() != QUESTIONS["source"]["sentence"]:
        raise ValueError("Incorrect sentence boundary")
    token = enc.encode_single_token
    turns = {arm: [[token("<|user_start|>"), *enc.encode_ordinary(question),
                    token("<|user_end|>"), token("<|assistant_start|>")]
                   for question in questions(arm)] for arm in QUESTIONS["first"]}
    if turns["control"][0] != previous["turns"]["focused"][1]:
        raise ValueError("Changed control question")
    return dict(old_start=len(previous["initial"]), old_length=len(old),
                end=previous["end"], turns=turns)


def context(template, row, arm, history):
    """Retain both verbatim anchor sentences and prefer the latest exchange."""
    turns = template["turns"][arm]
    prompt = row["input_ids"]
    start = template["old_start"]
    end = start + template["old_length"]
    old = dialogue.SENTENCE
    close = [template["end"]]
    keep = list(range(len(history)))
    shortened = False
    claim_start = trim = 0

    def assemble():
        base = prompt
        if shortened:
            base = prompt[:start] + prompt[start+old.start:start+old.stop] + prompt[end:]
        ids = base + row["ids"][claim_start:CLAIM.stop] + close
        for j in keep:
            ids += turns[j] + history[j][trim:] + close
        return ids + turns[len(history)]

    limit = CONTEXT - RESERVE
    if history and len(assemble()) > limit:
        shortened = True
    if history and len(assemble()) > limit:
        claim_start = CLAIM.start
    while len(keep) > 1 and len(assemble()) > limit:
        keep.pop(0)
    if history and len(assemble()) >= CONTEXT:
        trim = min(len(history[-1]), len(assemble()) - limit)
    ids = assemble()
    if len(ids) >= CONTEXT:
        raise ValueError("No room for response")
    return ids, dict(old_span=[old.start, old.stop] if shortened else [0, end-start],
                     claim_span=[claim_start, CLAIM.stop], prior_turns=[i+1 for i in keep],
                     trimmed_tokens=trim)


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
                reserve=RESERVE, files={p: digest(ROOT / p) for p in SOURCES},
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
                              question=questions(arm)[t], **spans, input_tokens=len(prompt),
                              input_ids=prompt, stop=stop, tokens=len(ids), text=enc.decode(ids), ids=ids)
                print(json.dumps(answer, ensure_ascii=False, separators=(",", ":")), file=f)
                history[key].append(ids)
        meta["outputs"][raw.name] = digest(raw)
    meta["finished"] = now()
    create_json(out / "manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-clocks"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
