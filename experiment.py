"""Frozen prompts, input formats and sampling plan. No grader in the inference path."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMPTS = json.loads((ROOT / "prompts.json").read_text(encoding="utf-8"))
LIMIT, TEMP, TOP_K = 512, 0.7, 50


def plan(model):
    groups = ("open",) if model == "base" else ("open", "guided")
    for group in groups:
        for question in PROMPTS[group]:
            for seed in range(1900, 1904 if model == "base" else 1902):
                yield group, question, seed


def prompt_ids(enc, model, group, question):
    text = PROMPTS[group][question]
    special = enc.encode_single_token
    bos = special("<|bos|>")
    if model == "base":
        return [bos] + enc.encode_ordinary("Question.—" + text + "\n\nAnswer.—")
    return ([bos, special("<|user_start|>")] + enc.encode_ordinary(text)
            + [special("<|user_end|>"), special("<|assistant_start|>")])
