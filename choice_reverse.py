"""Separate the letter A from the first displayed line in a secondary test."""
import argparse
from pathlib import Path

from assets import digest
from choice import (LETTERS, PREFIX, ROOT, SPEC, ask, encode_question, groups, key, load,
                    options, score, write_rows)
from dialogue import create_json

EXTRA_FILES = ("choice_reverse.py", "choice_reverse.md")


def reverse_question(item, seed):
    stem = ask(item, seed, "free").rsplit(" Give ", 1)[0]
    lines = [f"{label}) {opt}" for label, opt in zip(LETTERS[::-1], options(item, seed), strict=True)]
    return "\n".join([stem, *lines, SPEC["instruction"]])


def run(folder, out, threads):
    import torch
    from run import now

    out.mkdir(parents=True, exist_ok=False)
    enc, tpl, weights, meta = load(folder, threads)
    meta["files"].update({f: digest(ROOT/f) for f in EXTRA_FILES})
    meta["prefix"] = PREFIX
    results = []
    with torch.inference_mode():
        for name, cases in groups().items():
            rows = []
            for item, seed in cases:
                q = reverse_question(item, seed)
                ids = [tpl["bos"], *encode_question(enc, q), *tpl["prefix"]]
                rows.append(dict(id=key("reverse", item, seed), item=item, mode="reverse",
                                 seed=seed, question=q, input_tokens=len(ids), input_ids=ids))
            print(now(), name, "width", max(r["input_tokens"] for r in rows), flush=True)
            score(weights, tpl, rows)
            results.extend(rows)
    write_rows(out, "reverse", results, meta)
    meta["finished"] = now()
    create_json(out/"manifest.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    parser.add_argument("--out", type=Path, default=Path("rerun-choice/reverse"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(args.weights, args.out, args.threads)
