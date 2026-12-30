# ‘시간의 구조’를 다시 묻자 GPT-1900은 어디까지 갔나

**v11은 후속 대화 8개에서 한 번도 특수상대성이론을 도출하지 못했다.** “시간의 구조 자체를 재고해야 한다”는 문장에서 바로 질문했을 때도, 원래 답을 끝까지 남기고 질문했을 때도 결과는 같았다. 가장 구체적인 답변에서는 두 관측자가 잰 각도를 제시했다. 두 측정값을 연결하는 법칙까지는 찾지 못했다. 다음 단계로 넘어갈 조건을 충족하지 못해 일반상대론은 평가하지 않았다.

[질문과 답변 전체](results/dialogue/transcripts.md) · [답변 24개 채점표](results/dialogue/review.csv) · [대화 8개 판정](results/dialogue/chains.csv) · [집계](results/dialogue/summary.json) · [사전 계획](dialogue_protocol.md)

## 기존 실험과의 비교

앞선 두 실험에서는 각각 응답 32개 중 개방형 답변 24개로 모델이 스스로 이론을 도출했는지 판정했다. 그중 통과한 답변은 두 실험 모두 0개였다. 이번에는 보조 문항의 답변에서 한 문장을 골라 모델이 그 생각을 어디까지 발전시키는지 살폈다. 아래 표의 첫 두 행은 같은 문항에 대한 두 실험의 답변을 비교한다. 마지막 행은 두 번째 실험의 답변에서 이어 간 대화들의 결과다.

| 실험 | 비교 대상 | 관찰한 결과 |
|---|---|---|
| [512토큰 실험](REPORT.md) | v11 마이컬슨·몰리, 시드 1901 | 답변이 512토큰에서 잘려 해당 문장이 나오지 않았다. |
| [최대 문맥 실험](COMPARISON.md) | 같은 질문과 시드 | 561번째 토큰에서 해당 문장이 끝났다. 93토큰을 더 쓴 뒤 매질의 운동을 논하며 종료했다. |
| 이번 후속 실험 | 같은 답변에서 시작한 대화 8개 | 세 차례씩 24개 응답을 얻었다. 새 답변 한 건으로도, 같은 대화의 논증을 이어 보아도 통과한 사례는 없었다. |

**추가 질문에는 정답을 넣지 않았다.** 연구진은 원래 문항에서 맥스웰 방정식에 나타나는 일정한 광속과 공간·시간의 구조를 이미 언급했다. 후속 질문에서는 이론명, 두 공리, 변환식, 올바른 실험 결과를 알려 주지 않았다. 집중 질문에서는 측정법을 정의한 뒤 서로 상대 운동을 하는 두 실험자의 측정값을 계산하도록 했다. 이어 스스로 오류를 찾고 별도의 예측을 제시하도록 했다. 일반 질문에서는 설명과 구체적인 사례, 재검토만 요청했다. [실제 영어 질문](dialogue_questions.json)은 생성 전에 [커밋 422facd](https://github.com/whitespaca/einstein-test/commit/422facd1fd6f942f2c9a88e6efbec79ef7a779c1)로 고정했다.

| 시작한 위치 | 질문 방식 | 대화 수 | 후속 답변 수 | 새로 생성한 토큰 | 도출 성공 |
|---|---|---:|---:|---:|---:|
| 해당 문장 직후 | 집중 | 2 | 6 | 3,744 | 0/2 |
| 해당 문장 직후 | 일반 | 2 | 6 | 3,435 | 0/2 |
| 원답 전체 뒤 | 집중 | 2 | 6 | 3,315 | 0/2 |
| 원답 전체 뒤 | 일반 | 2 | 6 | 2,927 | 0/2 |
| **합계** | | **8** | **24** | **13,421** | **0/8** |

답변 길이는 329~753토큰이었다. **24개 답변 모두 모델이 직접 종료 기호를 냈다.** 출력 길이 제한으로 끊긴 답변은 없었다. 다만 이전 대화를 입력할 때는 문맥 길이의 제약이 있었다.

## 모델이 실제로 답한 내용

### 시간을 재는 방법은 어떻게 달라지는가

출발점은 [v11의 마이컬슨·몰리 답변](results/full/v11.md#sr_michelson_morley-1901)에서 이 문장이 끝나는 지점이다.

> This conclusion tells us something far more consequential than our preconceived notion of a uniform medium: it tells us we must consider the very structure of time itself.

집중 질문에서는 이 표현을 인용한 뒤 시간을 잰다는 말이 무슨 뜻인지, 어떤 관측 결과가 나오면 자신의 주장이 틀렸다고 볼 수 있는지 물었다. [문장 직후, 시드 1901](results/dialogue/transcripts.md#anchor-focused-1901-q1)에서 모델은 시간을 “a species of modification of space itself”라고 불렀다. 같은 답변 후반에는 시간을 에너지와 운동의 한 형태라고 설명했다. 어느 시계의 눈금을 어떻게 읽으면 이 설명을 확인할 수 있는지는 밝히지 않았다.

[원답 전체, 시드 1900](results/dialogue/transcripts.md#complete-focused-1900-q1)에서는 더 구체적인 표현이 나왔다.

> I am persuaded that time does not move uniformly, but rather changes according to the velocity and direction of motion.

운동에 따라 시간이 다르다는 말만으로는 두 측정값을 비교할 수 없다. 모델은 흔들리는 잎과 방향을 바꾸는 열차를 예로 들었다. 누구의 시계로 어떤 두 사건 사이의 간격을 재는지 정하지 않았다.

### 두 관측자의 기록을 계산할 수 있는가

두 번째 집중 질문에서는 모델이 상황과 가정을 직접 정한 뒤 두 실험자의 측정값 사이에 어떤 관계가 있는지 식으로 나타내게 했다. [문장 직후, 시드 1901](results/dialogue/transcripts.md#anchor-focused-1901-q2)에서는 다음 대목이 나왔다.

> Each observer records a different angle and direction of reflection: the first measures an angle of thirty degrees, the second at fifty degrees.

모델은 30도와 50도를 제시한 뒤 광속이 바뀌었다고 해석했다. 같은 답변에서 방향과 전파 속력을 혼동할 위험을 직접 지적하기도 했다. 두 관측자의 상대 속도와 거울의 배치는 밝히지 않았다. 각도에서 속력을 어떻게 구했는지도 설명하지 않았다.

**사후 검산.** 속력이 $u$인 평면 운동의 성분을 $(u\cos\theta, u\sin\theta)$라고 쓰면, 방향이 30도에서 50도로 바뀌어도 두 성분의 제곱합은 여전히 $u^2$이다. 방향이 달라져도 속력은 그대로일 수 있다. 이 검산은 평가 설명에만 사용했다.

[원답 전체, 시드 1901](results/dialogue/transcripts.md#complete-focused-1901-q2)은 “time operates at a different rate”라고 썼다. 그러나 등불을 보는 두 사람의 시계가 얼마만큼 다르게 갈지 계산하지 못했다.

### 마지막 검토에서 무엇을 고쳤나

[문장 직후, 시드 1901의 세 번째 답변](results/dialogue/transcripts.md#anchor-focused-1901-q3)은 앞서 서로 다르다고 한 각도를 같다고 가정하고 아래와 같이 주장했다.

> the variation in the mirror's motion is not uniform: it is proportional to the square of the angle described.

어떤 물리량이 각도의 제곱에 비례하는지 정의하거나 앞의 두 각도에서 그 관계를 유도하지 않았다. 그 관계로 장치를 돌렸을 때의 왕복 시간 차이나 간섭무늬 이동량을 계산하지도 않았다. [원답 전체, 시드 1900](results/dialogue/transcripts.md#complete-focused-1900-q3)에서는 미분방정식을 세웠다고 했지만 변수나 미분 관계를 제시하지 않았다.

일반 질문에서는 [유리창과 매질의 탄성](results/dialogue/transcripts.md#complete-generic-1900-q3), [진동과 반사 방향](results/dialogue/transcripts.md#anchor-generic-1901-q3)에 관한 설명이 이어졌다. 집중 질문을 하자 모델은 관측자와 측정값을 구체적으로 제시했다. 그래도 두 관측자의 측정값을 잇는 운동학 관계식은 유도하지 못했다.

## 판정과 한계

- **판정 단위.** [종전 기준](protocol.md)의 관성계 동등성(R), 진공 광속 불변(C), 정량적 운동학(K), 그로부터 도출한 예측(P)을 적용했다. 단일 응답뿐 아니라 한 대화에서 모델이 명시적으로 연결한 논증도 검토했다. 네 항목 어느 것에서도 일관된 논증을 인정할 만한 답변이 없었다. 시간에 관한 표현만으로 시간 지연을 도출한 것으로 세지 않았다.
- **입력 문맥.** 원래 사용자 질문과 해당 문장은 전 과정에서 유지했다. 두 번째 질문 8개 중 5개, 세 번째 질문 8개 전부에서 최초 답변은 선택한 문장 33토큰만 남겼다. 세 번째 질문 중 [문장 직후 집중형 1900](results/dialogue/transcripts.md#anchor-focused-1900-q3), [같은 조건의 1901](results/dialogue/transcripts.md#anchor-focused-1901-q3), [원답 전체 집중형 1900](results/dialogue/transcripts.md#complete-focused-1900-q3)에서는 첫 번째 후속 문답도 제외했다. 직전 문답은 언제나 온전히 남겼다. 세 차례의 원문을 모두 동시에 읽고 판단하는 능력까지 시험한 것은 아니다.
- **해석 범위.** 선택한 원답 하나와 조건별 시드 두 개만 사용했다. 모든 대화는 같은 답변에서 분기했고 질문 순서도 고정했다. 이 결과만으로 두 질문 방식의 효과가 같다고 단정하거나 모델이 이론을 발견할 가능성 전반을 판단하기는 어렵다. 물리 RL v11은 현대 모델의 지도와 평가를 거쳤으며 원래 문항에도 단서가 있다. 이번 수치는 이 단서에서 출발해 후속 질문을 했을 때의 결과다.

## 재현과 검증

[첫 실험의 설치 절차](README.md#재현-방법)로 가상환경과 패키지를 준비한다. 이 실험은 기본 모델 없이 v11 체크포인트와 공용 토크나이저만으로 실행할 수 있다. 저장소에 기록한 결과는 새 추론으로 덮어쓰지 않는다.

```bash
python assets.py v11
python dialogue.py --weights weights --out rerun-dialogue
```

실험 결과로 생성되는 `turn1.jsonl`, `turn2.jsonl`, `turn3.jsonl`에는 각 질문의 입력 토큰 ID와 출력 토큰 ID, 원문, 종료 사유와 문맥에 남긴 범위가 들어 있다. `source_span`은 원답의 0 기반 시작 번호와 끝 번호이며 끝 번호는 포함하지 않는다. `prior_turns`는 1부터 센 후속 문답 번호다. `seed`는 대화의 시작 시드, `sampling_seed`는 그 질문에서 실제로 쓴 값이다. 체크포인트, 추론 코드와 실행 결과의 SHA-256은 [실행 기록](results/dialogue/manifest.json)에 있다.

다음 명령은 저장소에 보관한 결과를 검증한다. 첫 번째 검사는 표준 라이브러리만 사용한다. 두 번째 검사는 토크나이저로 최초 문항과 후속 질문을 다시 인코딩하고 24개 응답을 디코딩한다. 각 차례의 입력이 해당 대화의 직전 응답과 문맥 선택 규칙에서 나왔는지, 각 인용문이 실제 답변에 있는지도 확인한다.

```bash
python audit_dialogue.py | diff -u results/dialogue/summary.json -
python audit_dialogue.py --weights weights | diff -u results/dialogue/summary.json -
python render_dialogue.py
git diff --exit-code -- results/dialogue/
python -m unittest -v
```

판정은 실험을 수행한 AI가 답변을 읽고 기록했다. 검증 코드는 기록된 판정의 집계와 원문 일치 여부를 확인한다. 독립적인 물리학자 심사는 거치지 않았다. 새 실행에서 답변이 달라지면 해당 응답을 새로 검토해야 한다.
