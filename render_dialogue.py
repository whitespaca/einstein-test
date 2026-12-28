"""Make the complete questions, responses and turn-by-turn reviews readable on GitHub."""
from audit import CRITERIA
from audit_dialogue import DATA, conversations, reviews
from dialogue import QUESTIONS, source_answer
from experiment import PROMPTS
from render import quoted

LABELS = dict(anchor="문장 직후", complete="원답 전체", focused="집중 질문", generic="일반 질문")


def marks(score):
    return " · ".join(f"{c} {score[c]}" for c in CRITERIA)


def render(chats, scores, combined):
    source = source_answer()
    sentence = QUESTIONS["source"]["sentence"]
    before, after = source["text"].split(sentence)
    intro = ["# GPT-1900 v11 후속 대화 원문", "",
             "[비교 보고서](../../DIALOGUE.md) · [실험 계획](../../dialogue_protocol.md) · "
             "[답변별 채점표](review.csv) · [대화별 판정](chains.csv)", "",
             "## 출발점", "", "원래 질문과 답변은 아래와 같다. 문장 직후 조건은 굵게 표시한 문장까지, "
             "원답 전체 조건은 그 뒤의 93토큰까지 모델의 이전 발화로 입력했다.", "",
             quoted(PROMPTS[source["group"]][source["question"]]), "",
             quoted(before + sentence + after).replace(sentence, f"<strong>{sentence}</strong>"), ""]
    links, body = [], []
    for key, rows in chats.items():
        start, style, seed = key
        slug = f"{start}-{style}-{seed}"
        links.append(f"- [{LABELS[start]} · {LABELS[style]} · {seed}](#{slug})")
        body.extend([f"## {slug}", "", f"**{LABELS[start]} · {LABELS[style]} · 시드 {seed}**", "",
                     f"대화 전체 판정  {marks(combined[key])}", "", combined[key]["reason_ko"], ""])
        for r in rows:
            t = r["turn"]
            review = scores[key + (t,)]
            a, b = r["source_span"]
            retained = ", ".join(map(str, r["prior_turns"])) or "없음"
            reason = {"assistant_end": "답변 종료", "bos": "BOS", "length": "문맥 소진"}[r["stop"]]
            body.extend([f"### {slug}-q{t}", "", f"**질문 {t}**  {r['question']}", "",
                         f"원답 {a+1}~{b}번째 토큰 · 포함한 이전 후속 문답 번호 {retained} · "
                         f"직전 답변 앞부분 생략 {r['trimmed_tokens']}토큰", "",
                         f"입력 {r['input_tokens']} · 생성 {r['tokens']} · {reason} · "
                         f"시드 {r['sampling_seed']} · [토큰 기록](turn{t}.jsonl)", "",
                         f"{marks(review)}", "", review["reason_ko"], "",
                         "<details>", "<summary>모델 답변 원문</summary>", "",
                         quoted(r["text"]), "", "</details>", ""])
    return "\n".join(intro + links + [""] + body)


if __name__ == "__main__":
    chats = conversations()
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    (DATA / "transcripts.md").write_text(render(chats, scores, chains), encoding="utf-8")
