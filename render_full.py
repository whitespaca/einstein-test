"""Render long responses alongside the 512-token baseline, by matched sample."""
from audit import RESULTS, records
from compare_context import FULL, compare, load_reviews, read_full
from experiment import PROMPTS
from render import TITLES, quoted


def fold(title, text):
    return ["<details>", f"<summary>{title}</summary>", "", quoted(text), "", "</details>", ""]


def render(name, pairs, first, new, reviews):
    title = "기본 모델" if name == "base" else "물리 RL v11"
    lines = [f"# {title} · 최대 문맥 재실험", "",
             "[비교 보고서](../../COMPARISON.md) · [판정 기준](../../protocol.md) · "
             f"[기존 응답](../{name}.md) · [이번 실행 원자료]({name}.jsonl)", "",
             "시드별로 원문을 펼쳐 볼 수 있다. 추가 구간은 이전 답변의 토큰이 처음부터 모두 일치할 때만 분리했다. "
             "판정은 새 답변 전체를 대상으로 한다.", ""]
    prev = None
    for key, row in new.items():
        if name != key[0]:
            continue
        _, group, q, seed = key
        if q != prev:
            label = "개방형" if group == "open" else "연구진 평가 문항"
            lines += [f"## {label} · {TITLES[q]}", "", quoted(PROMPTS[group][q]), ""]
            prev = q
        review = reviews[key]
        pair = pairs[key]
        old = first[key]
        marks = " · ".join(f"{c} {review[c]}" for c in "RCKP")
        stop = {"length": "문맥 소진", "bos": "BOS", "assistant_end": "답변 종료"}[row["stop"]]
        lines += [f"### {q} {seed}", "",
                  f"입력 {row['input_tokens']} · 출력 {old['tokens']} → **{row['tokens']}** "
                  f"(상한 {row['max_new_tokens']}) · {stop}", "",
                  marks, "", review["reason_ko"], ""]
        if pair["match"] == "extended" and row["text"].startswith(old["text"]):
            lines += fold(f"추가 {pair['delta_tokens']}토큰", row["text"][len(old["text"]):])
            lines += fold("앞부분 · 이전 답변과 일치", old["text"])
        else:
            label = "원문 · 이전 답변과 일치" if pair["match"] == "identical" else "새 답변 원문"
            lines += fold(label, row["text"])
        lines += [f"[이전 판정과 비교](../{name}.md#{q}-{seed})", ""]
    return "\n".join(lines)


def chart(spans):
    """One bar for each base-model output span, length proportional to percentage."""
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 334" role="img">',
             '<title>기본 모델의 생성 위치별 8토큰 구절 반복률</title>',
             '<desc>초기 512토큰은 회색, 연장 구간은 청록색으로 표시했다.</desc>',
             '<rect width="800" height="334" rx="12" fill="#f7f9fb"/>',
             '<g font-family="Arial, sans-serif" font-size="16" fill="#24334d">']
    for tick in (0, 25, 50, 75, 100):
        x = 150 + 5.6 * tick
        lines.extend([f'<text x="{x}" y="24" text-anchor="middle">{tick}%</text>',
                      f'<path d="M{x} 34V318" stroke="#d8e1e9"/>'])
    for i, s in enumerate(spans):
        y = 41 + 35 * i
        label = f'{s["start"]:,}–{s["end"]:,}'
        value = s["percent"]
        color = "#637792" if s["end"] <= 512 else "#097c70"
        lines.extend([f'<text x="134" y="{y+16}" text-anchor="end">{label}</text>',
                      f'<rect x="150" y="{y}" width="{5.6*value:.2f}" height="21" rx="3" fill="{color}"/>',
                      f'<text x="{161+5.6*value:.2f}" y="{y+16}" font-weight="bold">{value:.1f}%</text>'])
    return "\n".join(lines + ["</g></svg>", ""])


def main():
    info = compare()
    arm = next(a for a in info["arms"] if a["after"]["model"] == "base")
    (FULL / "repetition.svg").write_text(chart(arm["by_position"]), encoding="utf-8")
    pairs = {(r["model"], r["group"], r["question"], r["seed"]): r for r in info["pairs"]}
    names = ("base", "v11")
    first = dict(item for n in names for item in records(n))
    new = dict(item for n in names for item in read_full(n, first))
    reviews, _ = load_reviews(FULL / "review.csv", new)
    for name in names:
        text = render(name, pairs, first, new, reviews)
        (FULL / f"{name}.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
