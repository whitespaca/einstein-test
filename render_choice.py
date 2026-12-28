"""Build human-readable paired transcripts and probability tables from checked files."""
from audit_choice import (DATA, LETTERS, PREFIX, SEEDS, SPEC, answer, groups, key,
                          label_probabilities, options, records, reviews)
from audit_choice_follow import conversations, reviews as follow_reviews
from audit_choice_reverse import reverse_gold, reverse_rows
from basics import key as old_key
from choice import source
from choice_follow import STAGES
from render import quoted

TITLE = {"divide12": "12 ÷ 3", "divide30": "30 ÷ 5", "travel12": "마차 12마일",
         "travel30": "마차 30마일", "algebra": "대수", "symbol": "마차 문자식",
         "carriage": "2L 마차", "clock": "빛시계", "given": "빛시계에 2L 제공"}
GRADE = {"ok": "정답", "partial": "일부", "miss": "미충족", "wrong": "오답", "invalid": "무효"}
STOP = {"assistant_end": "자연 종료", "boundary": "질문 전환", "length": "한도 도달", "bos": "BOS"}
STEP = {"path": "움직이는 광로", "ratio": "주기 비", "number": "수치 검산", "laws": "일반화와 예측"}


def details(r, path, index):
    return (f"시드 {r['sampling_seed']} · 입력 {r['input_tokens']}토큰 · 출력 {r['tokens']}토큰 · "
            f"{STOP[r['stop']]} · [원자료]({path}.jsonl#L{index})")


def paired(rows, scores):
    lines = ["# 같은 문항에 대한 자유 생성과 객관식 답변", "",
             "[비교 보고서](../../CHOICE.md) · [채점표](review.csv) · "
             "[네 글자 제한 선택](labels.md) · [후속 대화](follow/transcripts.md)", "",
             "각 시작 시드의 두 답변은 빈 문맥에서 따로 생성했다. "
             "영문 질문만 추론에 사용했다. 정답 위치와 한국어 판정은 사후에 표시했다. "
             "유효한 객관식 답에는 글자 대신 해당 보기의 내용을 확정한 경우도 포함한다.", "",
             "| 문항 | 시작 시드 | 정답 위치 | 자유 생성 | 객관식 | 제한 선택 |",
             "|---|---:|---|---|---|---|"]
    body = []
    for batch, cases in groups().items():
        for i, (q, s) in enumerate(cases, 1):
            f, m, l = [key(mode, q, s) for mode in ("free", "mc", "restricted")]
            a, b = scores[f], scores[m]
            code = f"{q}-{s}"
            gold = answer(q, s)
            choice = b["selection"]
            mc = (choice+" " if choice else "")+GRADE[b["grade"]]
            lines.append(f"| {TITLE[q]} | {s} | {gold} | [{GRADE[a['grade']]}](#{f}) | "
                         f"[{mc}](#{m}) | [{rows[l]['selected'] or '동점'}](labels.md#{code}) |")
            target = options(q, s)[LETTERS.index(gold)]
            old = old_key(source(q, s))
            body += [f"## {code}", "", f"**{TITLE[q]} · 정답 {gold}** `{target}`",
                     "", f"[이전 실험의 같은 입력](../basics/transcripts.md#{old}) · "
                     f"[글자별 확률](labels.md#{code})", ""]
            for ref, position, grade in ((f, i, GRADE[a["grade"]]), (m, i+len(cases), mc)):
                r = rows[ref]
                body += [f"### {ref}", "", f"**{grade}**", "", quoted(r["question"]), "",
                         quoted(r["text"]), "", scores[ref]["reason_ko"], "",
                         details(r, batch, position), ""]
    return "\n".join(lines+[""]+body)


def labels(rows, reverse):
    lines = ["# 네 글자로 제한한 선택과 역순 표기 검사", "",
             "[비교 보고서](../../CHOICE.md) · [생성 원문](transcripts.md) · "
             "[후속 대화](follow/transcripts.md)", "",
             f"객관식 질문 뒤에 실험자가 **{PREFIX}**을 입력하고 네 글자 중 가장 높은 점수를 택했다. "
             "A부터 D까지는 네 후보 안에서의 확률이다. ‘전체 중 합’은 제한을 걸기 전 전체 어휘에서 "
             "네 토큰이 차지하는 확률 합이다. 표시 단위는 %다. 계산에는 반올림 전 값을 사용했다.", "",
             "역순 표기는 각 줄의 보기 내용을 그대로 두고 글자만 D·C·B·A로 바꾼 별도 검사다. "
             "시드는 원래 문항의 배치를 가리키며 이 검사 자체에는 무작위 추출이 없다.", ""]
    for i, (q, s) in enumerate(((q,s) for q in SPEC["order"] for s in SEEDS), 1):
        ref = f"{q}-{s}"
        lines += [f"## {ref}", "", f"**{TITLE[q]}** · [실제 생성 답변](transcripts.md#{ref})",
                  "", "| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |",
                  "|---|---|---|---:|---:|---:|---:|---:|"]
        for mode, data, gold, letters, raw in (
                ("restricted", rows, answer(q, s), LETTERS, "restricted"),
                ("reverse", reverse, reverse_gold(q, s), LETTERS[::-1], "reverse/reverse")):
            r = data[key(mode, q, s)]
            mass, scores = label_probabilities(r)
            numbers = " | ".join(f"{100*scores[c]:.3f}" for c in LETTERS)
            lines.append(f"| [{letters}]({raw}.jsonl#L{i}) | {gold} | {r['selected'] or '동점'} | "
                         f"{numbers} | {100*mass:.3f} |")
        lines += ["", "위에서 아래로 표시한 보기 내용", "",
                  quoted("\n".join(options(q,s))), ""]
    return "\n".join(lines)


def continuation(all_rows, chats, scores):
    lines = ["# 빛시계 주기 정답에서 이어 간 대화", "",
             "[비교 보고서](../../../CHOICE.md) · [최초 응답](../transcripts.md) · "
             "[글자별 확률](../labels.md) · [채점표](review.csv)", "",
             "각 대화는 최초 답변이 끝난 지점에서 계속했다. 제한 선택에서는 실험자가 넣은 시작 문구와 "
             "모델이 고른 글자를 구분한다. 이후 질문에는 보기와 정답 피드백이 없다.", "",
             "F는 시간 지연 공식, D는 올바른 유도, N은 수치 계산이며 "
             "[R·C·K·P](../../../protocol.md)는 특수상대론 판정 기준이다.", ""]
    for i, (ref, stages) in enumerate(chats.items(), 1):
        start = all_rows[ref]
        q, s = start["item"], start["seed"]
        lines += [f"## {ref}", "", f"**{TITLE[q]}** · 시작 시드 {s} · "
                  f"[원래 배치](../labels.md#{q}-{s})", "", quoted(start["question"]), ""]
        if start["mode"] in ("restricted", "reverse"):
            lines += [f"실험자가 넣은 시작 문구 **{PREFIX}** · 제한 선택 **{start['selected']}**", ""]
        else:
            lines += [quoted(start["text"]), ""]
        lines += [" · ".join(f"{c} {scores[ref][c]}" for c in "FDNRCKP"), "",
                  scores[ref]["reason_ko"], ""]
        for s in STAGES:
            row = stages[s]
            lines += [f"### {row['id']}", "", f"**{STEP[s]}**", "", quoted(row["question"]), "",
                      quoted(row["text"]), "", scores[row["id"]]["reason_ko"], "",
                      details(row, s, i), ""]
    return "\n".join(lines)


if __name__ == "__main__":
    rows = records()
    reverse = reverse_rows(rows)
    chats = conversations()
    (DATA/"transcripts.md").write_text(paired(rows, reviews(rows)), encoding="utf-8")
    (DATA/"labels.md").write_text(labels(rows, reverse), encoding="utf-8")
    (DATA/"follow/transcripts.md").write_text(
        continuation(rows | reverse, chats, follow_reviews(chats)), encoding="utf-8")
