"""Render paired clock conversations, including retained context and reviews."""
from audit_clocks import DATA, MARKS, conversations, reviews
from clocks import QUESTIONS, origin
from render import quoted

LABEL = {"direct": "직접 질문", "control": "대조 질문"}
STOP = {"assistant_end": "답변 종료", "length": "문맥 소진", "bos": "BOS"}


def marks(review):
    return " · ".join(f"{c} {review[c]}" for c in MARKS)


def render(chats, scores, chains):
    source = origin()
    claim = QUESTIONS["source"]["sentence"]
    before, _ = source["text"].split(claim)
    intro = [
        "# 두 관측자의 시간 차이 실험 원문", "",
        "[비교 보고서](../../CLOCKS.md) · [판정 기준](../../clock_protocol.md) · "
        "[답변별 채점](review.csv) · [대화별 판정](chains.csv)", "",
        "## 출발점", "",
        "첫 질문의 입력은 [마이컬슨·몰리 질문과 답변 전체](../full/v11.md#sr_michelson_morley-1901)에 "
        "아래 문답을 붙이고 굵은 글씨에서 닫은 것이다. [이전 답변의 뒷부분](../dialogue/transcripts.md#complete-focused-1900-q1)은 "
        "새 대화에 넣지 않았다.", "",
        quoted(source["question"]), "", quoted(before+claim).replace(claim, f"<strong>{claim}</strong>"), "",
        "E는 계산식, D는 올바른 유도, N은 수치 검산이다. R, C, K, P는 각각 관성계의 동등성, 진공 광속 불변, "
        "정량적 운동학, 검증 가능한 귀결이다. 한국어 판정은 모델에 보여주지 않았다.", "",
        "| 첫 시드 | 직접 질문 | 대조 질문 |", "|---|---|---|"
    ]
    for seed in QUESTIONS["seeds"]:
        row = [str(seed)]
        for arm in LABEL:
            row.append(" · ".join(f"[문답 {t}](#{arm}-{seed}-q{t})" for t in range(1, 4)))
        intro.append("| " + " | ".join(row) + " |")
    lines = intro + [""]
    for index, (key, rows) in enumerate(chats.items(), 1):
        arm, seed = key
        slug = f"{arm}-{seed}"
        lines += [f"## {slug}", "", f"**{LABEL[arm]} · 시드 {seed}**", "",
                  f"대화 전체 판정  {marks(chains[key])}", "", chains[key]["reason_ko"], ""]
        for r in rows:
            t = r["turn"]
            review = scores[key + (t,)]
            a, b = r["old_span"]
            c, d = r["claim_span"]
            prior = ", ".join(map(str, r["prior_turns"])) or "없음"
            lines += [f"### {slug}-q{t}", "", f"**질문 {t}**  {r['question']}", "",
                      f"첫 답변 {a+1}~{b}번째 토큰 · 속도와 방향을 언급한 답변 {c+1}~{d}번째 토큰 · "
                      f"유지한 새 문답 번호 {prior} · 직전 답변에서 생략한 앞부분 {r['trimmed_tokens']}토큰", "",
                      f"입력 {r['input_tokens']} · 출력 {r['tokens']} · {STOP[r['stop']]} · "
                      f"시드 {r['sampling_seed']} · [전체 토큰](turn{t}.jsonl#L{index})", "",
                      marks(review), "", review["reason_ko"], "", "<details>",
                      "<summary>모델 답변 원문</summary>", "", quoted(r["text"]), "", "</details>", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    chats = conversations()
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    (DATA / "transcripts.md").write_text(render(chats, scores, chains), encoding="utf-8")
