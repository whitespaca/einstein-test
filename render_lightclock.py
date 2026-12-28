"""Render readable transcripts and a separate, post-run reference diagram."""
from audit_lightclock import DATA, MARKS, conversations, reference, reviews
from lightclock import QUESTIONS, TURNS, origin
from render import quoted

LABEL = {"prefix": "문장까지 699토큰", "sentence": "해당 문장 42토큰"}
STOP = {"assistant_end": "답변 종료", "length": "문맥 소진", "bos": "BOS"}


def marks(review):
    return " · ".join(f"{c} {review[c]}" for c in MARKS)


def render(chats, scores, chains):
    source = origin()
    claim = QUESTIONS["source"]["sentence"]
    before, _ = source["text"].split(claim)
    lines = [
        "# GPT-1900 v11의 빛시계 문답", "",
        "[비교 보고서](../../LIGHTCLOCK.md) · [사전 계획](../../lightclock_protocol.md) · "
        "[답변별 판정](review.csv) · [대화별 판정](chains.csv)", "",
        "## 출발점", "",
        "이전 [직접 질문 2001의 마지막 문답](../clocks/transcripts.md#direct-2001-q3)을 아래 지점에서 닫았다. "
        "그 문답의 입력에서는 2차 수치 문답을 생략했다. 주 조건은 이 답변을 아래와 같이 넣었고, "
        "비교 조건은 굵은 문장만 남겼다.", "", quoted(source["question"]), "",
        "<details>", "<summary>분기점까지의 이전 답변</summary>", "",
        quoted(before+claim).replace(claim, f"<strong>{claim}</strong>"), "", "</details>", "",
        "A는 장치의 정지계에서의 계산, B는 움직이는 거울을 고려한 광로, F는 주기 관계식, "
        "D는 그 유도, N은 수치 대입이다. R, C, K, P는 관성계 동등성, 진공 광속 불변, "
        "정량적 운동학, 검증 가능한 귀결이다. 한국어 판정은 모델이 보지 않았다.", "",
        "각 차례에는 새 질문을 표시했다. 오래된 문답이 빠지면 첫 질문의 장치 설명을 가장 먼저 남은 질문에 붙였다. "
        "아래 장치 설명 위치와 토큰 기록에서 확인할 수 있다.", "",
        "| 시작 시드 | 문장까지 699토큰 | 해당 문장 42토큰 |", "|---|---|---|"
    ]
    for seed in QUESTIONS["seeds"]:
        row = [str(seed)]
        for arm in LABEL:
            row.append(" · ".join(f"[문답 {t}](#{arm}-{seed}-q{t})" for t in range(1, TURNS+1)))
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    for index, (key, rows) in enumerate(chats.items(), 1):
        arm, seed = key
        slug = f"{arm}-{seed}"
        lines += [f"## {slug}", "", f"**{LABEL[arm]} · 시드 {seed}**", "",
                  f"대화 전체 판정  {marks(chains[key])}", "", chains[key]["reason_ko"], ""]
        for r in rows:
            t = r["turn"]
            review = scores[key + (t,)]
            a, b = r["claim_span"]
            prior = ", ".join(map(str, r["prior_turns"])) or "없음"
            lines += [f"### {slug}-q{t}", "", f"**질문 {t}**", "", quoted(r["question"]), "",
                      f"이전 답변 {a+1}~{b}번째 토큰 · 유지한 새 문답 번호 {prior} · "
                      f"장치 설명은 {r['device_turn']}차 질문에 포함 · 직전 답변 앞부분 생략 {r['trimmed_tokens']}토큰", "",
                      f"입력 {r['input_tokens']} · 출력 {r['tokens']} · {STOP[r['stop']]} · "
                      f"시드 {r['sampling_seed']} · [전체 토큰](turn{t}.jsonl#L{index})", "",
                      marks(review), "", review["reason_ko"], "", "<details>",
                      "<summary>모델 답변 원문</summary>", "", quoted(r["text"]), "", "</details>", ""]
    return "\n".join(lines)


def diagram():
    """Draw the actual emission, reflection and return positions to scale."""
    ref = reference()
    # Both panels share the same transverse scale. Half a tick elapses per leg.
    h = 180
    dx = h * ref["horizontal_km"] / ref["L_km"]
    left, right = 751-dx, 751+dx
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 466" width="1040" height="466">',
           '<title>빛시계 한 주기의 경로와 시간 검산</title>',
           '<desc>A에서는 빛이 같은 선을 왕복한다. B에서는 빛이 움직이는 거울에 도달하고 돌아온다.</desc>',
           '<rect width="1040" height="466" fill="#f6f8fa" rx="16"/>',
           '<g font-family="Noto Sans CJK KR, Apple SD Gothic Neo, sans-serif" fill="#1b304a">',
           '<path d="M474 30 V436 M40 371 H434 M514 371 H1000" stroke="#c5d1de" stroke-width="2"/>']

    def label(x, y, text, size=20, color="#1b304a", bold=False):
        weight = 700 if bold else 400
        out.append(f'<text x="{x:.2f}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{color}" text-anchor="middle">{text}</text>')

    def mirror(x, y):
        out.append(f'<rect x="{x-39:.2f}" y="{y-4}" width="78" height="8" rx="4" fill="#3d5168"/>')
        out.append(f'<circle cx="{x:.2f}" cy="{y}" r="6" fill="#da6825" stroke="#fff" stroke-width="2"/>')

    def arrow(x1, y1, x2, y2):
        from math import atan2, degrees
        angle = degrees(atan2(y2-y1, x2-x1))
        x, y = (x1+x2)/2, (y1+y2)/2
        out.append(f'<path d="M{x1:.2f} {y1} L{x2:.2f} {y2}" stroke="#157d81" stroke-width="4"/>')
        out.append(f'<path transform="translate({x:.2f} {y:.2f}) rotate({angle:.1f})" '
                   'd="M10 0 L-7 -8 L-7 8 Z" fill="#157d81"/>')

    label(237, 53, "A의 좌표계", 24, bold=True)
    label(751, 53, "B의 좌표계", 24, bold=True)
    label(237, 97, "반사", 18)
    label(751, 97, "반사", 18)
    out.append('<path d="M237 120 V300" stroke="#157d81" stroke-width="4"/>')
    arrow(215, 240, 215, 180)
    arrow(259, 180, 259, 240)
    mirror(237, 120)
    mirror(237, 300)
    label(155, 218, "L", 24, bold=True)
    label(237, 339, "방출과 귀환", 18)
    out.append(f'<path d="M{left:.2f} 300 H{right:.2f} M751 120 V300" '
               'stroke="#8093a8" fill="none" stroke-dasharray="6 5" stroke-width="2"/>')
    arrow(left, 300, 751, 120)
    arrow(751, 120, right, 300)
    mirror(left, 300)
    mirror(751, 120)
    mirror(right, 300)
    label(left, 339, "방출", 18)
    label(right, 339, "귀환", 18)
    label(732, 224, "L", 21, bold=True)
    sub = '<tspan font-size="13" dy="4">B</tspan><tspan dy="-4"> / 2</tspan>'
    label(704, 284, "v T" + sub, 17)
    label(626, 209, "c T" + sub, 20, "#13686d", True)
    label(237, 422, f'한 주기   {ref["A_s"]}초', 25, "#13686d", True)
    label(751, 422, f'한 주기   {ref["B_s"]:.4f}초', 25, "#13686d", True)
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    chats = conversations()
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    (DATA / "transcripts.md").write_text(render(chats, scores, chains), encoding="utf-8")
    (DATA / "reference.svg").write_text(diagram(), encoding="utf-8")
