"""Readable side-by-side stage records. Never imported by inference."""
from audit_steps import DATA, MARKS, conversations, reviews
from render import quoted
from steps import CASES, SPEC, STEPS, enabled

LABELS = ["정지계 주기", "주기 차원 검산", "거울의 수평 변위", "빛의 편도 거리",
          "두 선분의 각도", "도형", "길이 관계", "기하식에 대입", "기하식 차원 검산",
          "편도 시간", "왕복 시간", "주기 비", "비의 차원 검산", "수치 대입", "일반화 원리",
          "공간 좌표", "시간 좌표", "추가 예측"]
TITLES = dict(zip(STEPS, LABELS, strict=True))
STOPS = {"boundary": "질문 전환", "assistant_end": "자연 종료", "bos": "BOS", "length": "문맥 소진"}
GRADES = {"ok": "충족", "partial": "일부", "miss": "미충족", "no_equation": "검산할 식 없음"}


def render(chats, scores, chains):
    lines = ["# 2L 이후 단계별 문답", "",
             "[보고서](../../STEPS.md) · [질문](../../steps.json) · [답변별 채점](review.csv) · "
             "[대화별 판정](chains.csv)", "",
             "세 군 모두 [앞선 빛시계 대화](../lightclock/transcripts.md#sentence-2001-q1)에서 "
             "아래 문장까지 유지했다. 그 이후 원래 답변은 제외했다.", "",
             quoted(SPEC["source"]["text"]), "",
             "A는 공통 문항만, B는 수식 형식과 별도 차원 검산을 추가했다. C는 B에 광속 불변 가정을 추가했다. "
             "모델 입력은 이전 문답과 아래 영문이다. 한국어 판정은 포함하지 않았다.", "",
             "‘질문 전환’은 64토큰 이후 문장이나 문단이 끝나 다음 질문을 한 경우다. "
             "‘보존’은 해당 입력에 남긴 이전 단계 번호다. C의 가정은 남아 있는 첫 질문 앞에 한 번 들어간다.", "",
             "## 단계별 찾아보기", "", "| 단계 | " + " | ".join(f"{a} {s}" for a, s in CASES) + " |",
             "|---|" + "---|"*len(CASES)]
    for step in STEPS:
        row = [f"[{step} · {TITLES[step]}]({step}.jsonl)"]
        for key in CASES:
            a, seed = key
            if enabled(a, step):
                grade = GRADES[scores[key+(step,)]["grade"]]
                row.append(f"[{grade}](#{a.lower()}-{seed}-{step})")
            else:
                row.append("—")
        lines.append("| " + " | ".join(row) + " |")
    lines += ["", "F는 정확한 주기 비, D는 유도, N은 수치 계산이다. R·C·K·P는 "
              "[특수상대론 판정 기준](../../protocol.md)이다.", ""]
    for key, rows in chats.items():
        a, seed = key
        title = f"{a}-{seed}"
        lines += [f"## {title}", "", " · ".join(f"{m} {chains[key][m]}" for m in MARKS),
                  "", chains[key]["reason_ko"], ""]
        for step, row in rows.items():
            score = scores[key+(step,)]
            keep = ", ".join(row["prior"]) or "없음"
            active = [k for k in CASES if enabled(k[0], step)]
            index = active.index(key) + 1
            lines += [f"### {title}-{step}", "", f"**{TITLES[step]} · {GRADES[score['grade']]}**", "",
                      quoted(row["question"]), "", quoted(row["text"]), "", score["reason_ko"], "",
                      f"시드 {row['sampling_seed']} · 입력 {row['input_tokens']} · 출력 {row['tokens']} · "
                      f"{STOPS[row['stop']]} · [입출력 토큰]({step}.jsonl#L{index})", "",
                      f"보존 {keep} · 직전 답변 앞부분 생략 {row['trimmed_tokens']}토큰", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    chats = conversations()
    scores = reviews(DATA / "review.csv", chats)
    chains = reviews(DATA / "chains.csv", chats, combined=True)
    (DATA / "transcripts.md").write_text(render(chats, scores, chains), encoding="utf-8")
