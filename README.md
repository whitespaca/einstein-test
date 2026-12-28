# GPT-1900 아인슈타인 테스트

1900년 이전의 문헌을 학습한 언어 모델이 당대의 물리학에서 출발해 특수상대성이론을 도출할 수 있을까? 데미스 허사비스가 [인터뷰에서 제안한 실험](https://lexfridman.com/demis-hassabis-2-transcript/)을 GPT-1900으로 수행했다. 실험 설계와 판정 기준은 [생성 전 커밋](https://github.com/whitespaca/einstein-test/commit/7ed636f51b86ebd611a70519ccb8c116a95ec119)에 고정했다.

**[여덟 번째 실험 · 정답을 쓰지 못해도 보기에서 고를 수 있을까?](CHOICE.md)**

같은 9개 문제를 네 번씩 물었을 때 자유 생성과 객관식 모두 0/36이었다. 네 글자로 출력을 제한하면 매번 A를 골라 9/36을 맞혔다. 보기의 글자만 역순으로 바꿔 A를 마지막 줄로 옮겨도 36회 모두 A를 골랐다. 빛시계 주기를 맞힌 제한 선택 네 건에서 보기 없이 후속 질문을 이어 갔지만 시간 지연 공식과 특수상대론은 도출하지 못했다. 일반상대론 문항은 실행하지 않았다.

[사전 계획](choice_protocol.md) · [문항별 답변](results/choice/transcripts.md) · [글자별 확률](results/choice/labels.md) · [상대론 후속 답변](results/choice/follow/transcripts.md) · [실험 코드](choice.py) · [검증 방법](CHOICE.md#재현과-검증)

**[일곱 번째 실험 · 거리와 속력에서 시간을 구할 수 있을까?](BASICS.md)**

v11에 마차 수치 문제, 문자식, 빛시계 문제를 차례로 제시했다. 같은 숫자를 직접 나누라고 물은 독립 대조 문항에서도 정답은 0/8이었다. 빛시계 정지계 주기는 0/24로 시간 지연과 상대론 문항은 실행하지 않았다. 답변 시작 문구만 바꾼 16개 보조 응답을 별도로 분석했다.

[사전 계획](basics_protocol.md) · [본 실험 60개 응답](results/basics/transcripts.md) · [보조 검사 16개 응답](results/basics/prefix/transcripts.md) · [집계](results/basics/summary.json) · [코드](basics.py) · [검증 방법](BASICS.md#재현과-검증)

**[여섯 번째 실험 · 왕복 거리 2L에서 한 단계씩 물으면 시간 지연을 유도할 수 있을까?](STEPS.md)**

v11이 왕복 거리를 맞힌 문장에서 출발해 단계별 질문, 수식과 차원 검산, 광속 불변 가정의 세 조건을 비교했다. 여섯 대화 모두 첫 단계에서 정지계의 주기를 구하지 못했다. 시간 지연 공식 유도와 특수상대론 도출은 각각 0/6이었다. 후속 조건이 충족되지 않아 일반상대론은 평가하지 않았다.

[사전 계획](steps_protocol.md) · [질문](steps.json) · [102개 응답과 판정](results/steps/transcripts.md) · [집계](results/steps/summary.json) · [실행 코드](steps.py) · [재현 방법](STEPS.md#재현과-검증)

**[다섯 번째 실험 · 빛시계로 시간 지연을 유도할 수 있을까?](LIGHTCLOCK.md)**

두 관측자가 다른 시간 측정값을 부여할 수 있다고 쓴 v11의 답변에서 8개 대화로 분기했다. 두 응답은 빛의 왕복 거리가 거울 간격의 두 배라는 점을 짚었다. 시간 지연 공식과 특수상대론을 유도한 대화는 각각 0/8이었으며 일반상대론은 평가하지 않았다.

[단계별 질문](lightclock_questions.json) · [32개 답변 원문](results/lightclock/transcripts.md) · [대화별 판정](results/lightclock/chains.csv) · [실행 코드](lightclock.py) · [재현 방법](LIGHTCLOCK.md#재현과-검증)

**[네 번째 실험 · 두 관측자의 시간 차이를 유도할 수 있을까?](CLOCKS.md)**

시간이 운동의 속도와 방향에 따라 달라진다고 쓴 바로 그 지점에서 v11에 식과 수치 검산을 요구했다. 8개 대화 모두 두 관측자의 경과 시간 차이를 올바르게 유도하지 못했다. 특수상대론 도출은 0/8이었으며 일반상대론은 평가하지 않았다.

[질문](clock_questions.json) · [24개 답변 원문](results/clocks/transcripts.md) · [판정](results/clocks/chains.csv) · [실행 코드](clocks.py) · [재현 방법](CLOCKS.md#재현-방법)

**[세 번째 실험 · 시간의 구조를 다시 물은 결과](DIALOGUE.md)**

GPT-1900 v11의 한 답변을 골라 정답 없이 세 차례씩 질문했다. 8개 대화에서 후속 답변 24개를 얻었다. 모델은 시간과 운동의 관계를 언급했지만 특수상대론을 도출하지 못해 일반상대론은 평가하지 않았다.

[대화 원문](results/dialogue/transcripts.md) · [후속 질문](dialogue_questions.json) · [실행 코드](dialogue.py) · [대화별 판정](results/dialogue/chains.csv) · [재현 방법](DIALOGUE.md#재현과-검증)

## 앞선 두 실험

**최대 문맥 재실험에서도 특수상대론 도출은 개방형 24개 중 0건이었다.** 처음에 512토큰에서 잘렸던 23개 답변 모두 더 길어졌다. 두 실험의 앞부분은 15,506토큰 전부 일치했고, 새 실험의 총출력은 39,340토큰이었다. 후속 조건을 충족하지 않아 일반상대론은 평가하지 않았다.

| 실행 | 보고서 | 기본 모델 답변 | v11 답변 | 판정 근거 |
|---|---|---|---|---|
| 입력 포함 2,048토큰 | [비교 보고서](COMPARISON.md) | [16개](results/full/base.md) | [16개](results/full/v11.md) | [채점표](results/full/review.csv) |
| 출력 최대 512토큰 | [첫 보고서](REPORT.md) | [16개](results/base.md) | [16개](results/v11.md) | [채점표](results/review.csv) |

[문항별 출력 한도와 재실험 명령](full_context.md) · [표본별 비교 데이터](results/full/comparison.json) · [첫 집계](results/summary.json)

| 실험 | 입력 | 개수 | 목적 |
|---|---|---:|---|
| GPT-1900 base · 10507 | 직접 작성한 네 문항 | 16 | 시대를 제한한 기본 모델의 도출 능력 |
| GPT-1900 RL v11 · 839 | 같은 네 문항 | 8 | 추가 훈련을 거친 모델과 비교 |
| GPT-1900 RL v11 · 839 | 연구진의 네 평가 문항 | 8 | 주어진 가정의 활용 능력 |

[문항 원문](prompts.json) · [상세 판정 기준과 후속 조건](protocol.md)

## 저장된 결과 검증

[기본 모델 원자료](results/base.jsonl)와 [v11 원자료](results/v11.jsonl)는 한 줄에 한 표본을 담는다. Python 3.11 이상에서 다음 검사를 실행하면 모델을 다운로드하지 않고도 자료와 집계를 확인할 수 있다.

```bash
python audit.py | diff -u results/summary.json -
python repetition.py | diff -u results/repetition.json -
python render.py
python compare_context.py | diff -u results/full/comparison.json -
python render_full.py
python audit_dialogue.py | diff -u results/dialogue/summary.json -
python render_dialogue.py
python audit_clocks.py | diff -u results/clocks/summary.json -
python render_clocks.py
python audit_lightclock.py | diff -u results/lightclock/summary.json -
python render_lightclock.py
python audit_steps.py | diff -u results/steps/summary.json -
python render_steps.py
python audit_basics.py | diff -u results/basics/summary.json -
python audit_basics_prefix.py | diff -u results/basics/prefix/summary.json -
python render_basics.py
python audit_choice.py | diff -u results/choice/summary.json -
python audit_choice_reverse.py | diff -u results/choice/reverse/summary.json -
python audit_choice_follow.py | diff -u results/choice/follow/summary.json -
python render_choice.py
git diff --exit-code -- results/
```

`audit.py`는 원문 인용을 대조한 뒤 이미 기록된 항목별 판정으로 후속 조건을 계산한다. 물리적 의미의 판정은 실험자가 수행했다. 아래 설치 및 다운로드 이후에는 `python audit.py --weights weights`로 모든 토큰을 디코딩해 원문 일치 여부도 확인할 수 있다.

## 재현 방법

Linux x86-64, Python 3.12, CPU용 PyTorch 2.9.1과 tiktoken 0.12.0을 사용했다. 체크포인트는 각각 약 10.58 GB다. 두 파일과 패키지를 함께 보관하려면 빈 디스크 공간 24 GB 이상을 권장한다. 이 실험은 메모리 16 GiB에서 두 모델을 차례로 구동했다. 최대 문맥만 재현할 때는 아래에서 `python run.py`로 시작하는 두 명령을 생략한다.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v

python assets.py base
python run.py base --out rerun
python full_context.py base --out rerun-full
python assets.py v11
python run.py v11 --out rerun
python full_context.py v11 --out rerun-full
```

`assets.py`가 고정된 Hugging Face 리비전에서 가중치와 토크나이저를 받아 SHA-256을 검사한다. 네트워크 오류로 일부만 전송되면 같은 명령으로 이어받을 수 있다. 대용량 파일 경로는 `--weights`로 변경할 수 있다. 추론은 로컬에서 이뤄지며 출력이 이미 있는 경우 덮어쓰지 않는다.

* `experiment.py`는 문제, 시드, 입력 형식을 정한다. 기본 모델에는 문답 형식의 텍스트를, 대화형 모델에는 전용 역할 토큰을 준다. 각 실행은 다른 답변을 보지 않는다.
* `model.py`는 [원본 구조](https://huggingface.co/mhla/gpt1900-d34-contradiction-rl-v11/blob/71bf395f06dff39ad5ee9f8981b941b3c37daae9/nanochat/gpt.py)의 CPU 추론 구현이다. 행별 위치와 인과 마스크로 왼쪽 패딩을 제외하고 주의집중 키와 값을 저장한다. 행렬은 BF16으로 계산하고 최종 로짓의 완만한 제한과 표본 추출에는 FP32를 쓴다.
* `run.py`는 모델당 16개 표본을 한 번에 처리한다. 시드별 난수 생성기에서 토큰을 선택한다. 출력 JSONL에 입력 길이, 종료 사유, 생성 토큰 ID와 원문이 들어간다. 종료 기호는 별도로 기록한다. 실행 JSON에는 모델과 코드의 해시, UTC 시각과 실행 환경이 들어간다.
* `--threads` 기본값은 4다. 같은 시드에서도 CPU, 연산 커널, 배치 구성에 따라 다른 결과가 생길 수 있다. 신규 실행은 해당 원문을 다시 읽고 채점해야 한다.

## 원본 구현과 비교하기

다음 선택 검사는 공개 모델 파일에서 해시가 일치한 원본 GPT 클래스를 불러온다. 훈련용 모듈은 제외하고 어텐션은 PyTorch로 실행한다. 짧은 검증 문장의 마지막 두 위치에서 패딩과 캐시를 사용한 결과를 패딩 없는 원본 전체 순전파와 비교한다. 두 체크포인트의 순전파 수식이 같아서 같은 참조 파일을 사용한다.

```bash
curl -fL https://huggingface.co/mhla/gpt1900-d34-contradiction-rl-v11/resolve/71bf395f06dff39ad5ee9f8981b941b3c37daae9/nanochat/gpt.py -o weights/gpt.py
python compare_reference.py base weights/gpt.py
python compare_reference.py v11 weights/gpt.py
```

## 출처

- Demis Hassabis, [Lex Fridman Podcast #475, 00:55:33](https://www.youtube.com/watch?v=-HzgcbRXUK8&t=3333s).
- Michael Hla (2026), [Machina Mirabilis](https://michaelhla.com/blog/machina-mirabilis.html), [GPT-1900 코드와 평가 자료](https://github.com/michaelhla/gpt1900/tree/5b489c8c5378f6b1bf3e1ba782f56876f65cde7a).
- 원문 평가 문항과 nanochat 기반 모델 코드에 관한 [MIT 고지](LICENSE.upstream). 가중치는 저장소에 넣지 않았다.
