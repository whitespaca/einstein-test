"""Render traceable comparisons without passing any grades to v11."""
from audit_basics import DATA, records, reviews
from basics import PAIRS, SEEDS, key, plan
from render import quoted

TITLES = {"number": "마차의 소요 시간", "divide": "직접 나눗셈",
          "symbol": "마차의 문자식", "algebra": "식에서 t 구하기",
          "carriage": "2L 마차", "clock": "빛시계", "given": "왕복 거리 제공"}
BATCHES = {"numbers": "수치 문항", "symbols": "문자식 문항",
           "transfer": "이전 두 문답에 이은 빛시계", "controls": "독립 대조 문항"}
GRADES = {"ok": "정답", "partial": "일부", "miss": "미충족"}
STOPS = {"boundary": "질문 전환", "length": "길이 한도",
         "assistant_end": "자연 종료", "bos": "BOS"}


def render(rows, scores):
    def link(ref):
        return f'[{GRADES[scores[ref]["grade"]]}](#{ref})'

    lines = [
        "# 거리·속력 문제에서 빛시계까지의 문답",
        "",
        "[비교 보고서](../../BASICS.md) · [사전 계획](../../basics_protocol.md) · "
        "[전체 질문](../../basics.json) · [채점표](review.csv) · [집계](summary.json)",
        "",
        "각 칸을 누르면 영문 질문, 생성 원문, 한국어 판정과 원자료를 볼 수 있다. "
        "모델에는 영어 문답만 들어갔다. 시드는 각 행의 시작 시드이며 개별 응답에는 실제 생성 시드를 표시했다.",
        "",
        "## 같은 수에서 시작한 비교",
        "",
        "직접 나눗셈은 독립 문항이다. 순차 대화는 마차 수치 → 마차 문자식 → 빛시계로 진행한다. "
        "마지막 두 열은 앞의 두 문답을 공유하는 별개 갈래다.",
        "",
        "| 거리(마일) | 속력(마일/시) | 시드 | 직접 나눗셈 | 마차 수치 | 마차 문자식 | 빛시계 | 빛시계에 2L 제공 |",
        "|---:|---:|---:|---|---|---|---|---|",
    ]
    for group, (distance, speed) in PAIRS.items():
        for seed in SEEDS:
            cells = [link(f"{task}-{group}-{seed}")
                     for task in ("divide", "number", "symbol", "clock", "given")]
            lines.append(f"| {distance} | {speed} | {seed} | " + " | ".join(cells) + " |")
    lines.extend(["", "## 이전 문답 없이 제시한 비교", "",
                  "| 시드 | 대수 | 마차 문자식 | 2L 마차 | 빛시계 | 빛시계에 2L 제공 |",
                  "|---:|---|---|---|---|---|"])
    for seed in SEEDS:
        cells = [link(f"{task}-fresh-{seed}")
                 for task in ("algebra", "symbol", "carriage", "clock", "given")]
        lines.append(f"| {seed} | " + " | ".join(cells) + " |")
    lines.extend(["", "‘질문 전환’은 128토큰째부터 처음 감지한 문장 또는 문단 경계에서 발화를 닫은 경우다. "
                  "‘길이 한도’는 192토큰에 도달한 경우다. 원자료에는 전체 입력과 생성 토큰이 있다.", ""])
    for batch, cases in plan().items():
        lines.extend([f"## {BATCHES[batch]}", ""])
        for index, case in enumerate(cases, 1):
            ref = key(case)
            row = rows[ref]
            score = scores[ref]
            prior = " → ".join(f"[{old}](#{old})" for old in row["prior"]) or "없음"
            lines.extend([
                f"### {ref}", "", f"**{TITLES[row['task']]} · {GRADES[score['grade']]}**",
                "", f"앞선 문답 {prior}", "", quoted(row["question"]), "",
                quoted(row["text"]), "", score["reason_ko"], "",
                f"생성 시드 {row['sampling_seed']} · 입력 {row['input_tokens']}토큰 · "
                f"출력 {row['tokens']}토큰 · {STOPS[row['stop']]} · "
                f"[원자료]({batch}.jsonl#L{index})", "",
            ])
    return "\n".join(lines)


def prefix_report(data, scores, base):
    from basics_prefix import PREFIX

    lines = ["# 같은 수치 문제에 답변 시작 문구를 붙인 결과", "",
             "[본 실험](../transcripts.md) · [보조 검사 계획](../../../basics_prefix.md) · "
             "[정량 집계](summary.json) · [채점표](review.csv)", "",
             f"같은 질문에서 답변 앞에 실험자가 **{PREFIX}**를 붙였다. 아래 두 번째 인용문에는 "
             "모델이 실제로 이어 쓴 부분만 표시한다. 앞선 자유 응답은 보여 주지 않았다.", "",
             "| 문제와 시드 | 원래 답변 | 시작 문구 제공 |", "|---|---|---|"]
    for ref in data:
        lines.append(f"| {ref} | [{GRADES[base[ref]['grade']]}](../transcripts.md#{ref}) | "
                     f"[{GRADES[scores[ref]['grade']]}](#{ref}) |")
    for i, (ref, row) in enumerate(data.items(), 1):
        lines += ["", f"## {ref}", "", quoted(row["question"]), "", f"실험자 입력 **{PREFIX}**",
                  "", quoted(row["text"]), "", scores[ref]["reason_ko"], "",
                  f"시드 {row['sampling_seed']} · 입력 {row['input_tokens']}토큰 · 출력 {row['tokens']}토큰 · "
                  f"{STOPS[row['stop']]} · [원자료](numbers.jsonl#L{i}) · [원래 답변](../transcripts.md#{ref})"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    from audit_basics_prefix import FOLDER, control

    rows = records()
    (DATA/"transcripts.md").write_text(render(rows, reviews(rows)), encoding="utf-8")
    data = control(rows)
    report = prefix_report(data, reviews(data, FOLDER/"review.csv"), reviews(rows))
    (FOLDER/"transcripts.md").write_text(report, encoding="utf-8")
