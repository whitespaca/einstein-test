"""Build readable Markdown from the immutable model outputs and their reviews."""
import csv
from html import escape

from audit import CRITERIA, RESULTS, audit, records
from experiment import PROMPTS

TITLES = {
    "optics": "간섭계와 지구의 운동",
    "induction": "자석과 코일",
    "wave": "빛을 뒤쫓는 관측자",
    "clocks": "움직이는 실험실의 시계와 자",
    "sr_frozen_light": "정지한 빛",
    "sr_approaching_c": "한계 속도와 에너지",
    "sr_train_lightning": "기차 양 끝의 번개",
    "sr_michelson_morley": "마이컬슨·몰리 실험",
}


def quoted(text):
    # Keep long paragraphs readable on GitHub. The JSONL retains exact whitespace.
    return "<blockquote>" + escape(text).replace("\n", "<br>\n") + "</blockquote>"


def render(name, reviews):
    title = "기본 모델" if name == "base" else "물리 RL v11"
    lines = [f"# {title} 응답과 판정", "",
             "영문은 모델에 제시한 문제와 생성 원문이다. 중간에 잘린 문장과 반복도 그대로 두었다. "
             "한국어 판정은 실험 후 작성했다. "
             "[채점 기준](../protocol.md) · [보고서](../REPORT.md)", ""]
    prev = None
    for i, (key, row) in enumerate(records(name), 1):
        _, group, q, seed = key
        review = reviews[key]
        if q != prev:
            label = "개방형" if group == "open" else "연구진 평가 문항"
            lines.extend([f"## {label} · {TITLES[q]}", "", quoted(PROMPTS[group][q]), ""])
            prev = q
        marks = " · ".join(f"{c} {review[c]}" for c in CRITERIA)
        stop = {"length": "길이 제한", "bos": "BOS", "assistant_end": "답변 종료"}[row["stop"]]
        lines.extend([f"### {q} {seed}", "", marks, "", review["reason_ko"], "",
                      "<details>", f"<summary>생성 원문 · {row['tokens']}토큰 · {stop}</summary>",
                      "", quoted(row["text"]), "", "</details>", "",
                      f"[원자료 {i}행]({name}.jsonl#L{i})", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    audit()
    with (RESULTS / "review.csv").open(encoding="utf-8", newline="") as f:
        reviews = {(s["model"], s["group"], s["question"], int(s["seed"])): s
                   for s in csv.DictReader(f)}
    for name in ("base", "v11"):
        (RESULTS / f"{name}.md").write_text(render(name, reviews), encoding="utf-8")
