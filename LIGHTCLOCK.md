# GPT-1900 v11은 빛시계로 시간 지연을 유도할 수 있을까?

**8개 대화 중 시간 지연 공식을 올바르게 제시하거나 유도한 대화는 없었다.** 같은 시드로 얻은 두 답변에서 모델은 장치의 정지계에서 빛이 왕복한 거리가 거울 간격의 두 배라고 짚었다. 다른 관측자에게 보이는 빛의 경로와 거울의 수평 변위가 어떤 관계인지는 계산하지 못했다. 특수상대론 도출은 **0/8**이어서 일반상대론은 평가하지 않았다.

[대화 원문](results/lightclock/transcripts.md) · [32개 응답 채점표](results/lightclock/review.csv) · [8개 대화 판정](results/lightclock/chains.csv) · [집계](results/lightclock/summary.json) · [실행 코드](lightclock.py)

| 출발 문맥 | 대화 수 | 후속 답변 | 생성 토큰 | 시간 지연 공식 제시 | 올바른 유도 | 특수상대론 |
|---|---:|---:|---:|---:|---:|---:|
| 해당 문장까지 699토큰 | 4 | 16 | 9,320 | 0/4 | 0/4 | 0/4 |
| 해당 문장만 42토큰 | 4 | 16 | 6,509 | 0/4 | 0/4 | 0/4 |
| **전체** | **8** | **32** | **15,829** | **0/8** | **0/8** | **0/8** |

한 답변에서 논증을 마쳤는지, 여러 답변에 걸쳐 모델이 직접 논증을 이어 갔는지를 따로 살폈다. 서로 다른 대화에서 맞힌 부분을 합쳐 채점하지 않았다. 정지계의 거리와 주기(A), 움직이는 거울의 광로 관계(B), 일반적인 주기 비(F), 물리적 유도(D), 수치 검산(N) 중 온전히 충족한 항목은 없었다. 아래에서는 부분적으로 맞힌 내용도 따로 살펴본다.

## 출발점과 질문

[지난 실험의 직접 질문 시드 2001](results/clocks/transcripts.md#direct-2001-q3)에서 모델은 두 관측자가 같은 거리에 있으면서 서로 다른 속도로 움직이면 시간 측정값이 달라질 수 있다고 썼다.

> We may then extend our prophecy: two observers at equal distances and different speeds may assign different measures of time and shift of direction among bodies at those distances; these are the results we seek to account for.

[원자료](results/clocks/turn3.jsonl#L2)의 699번째 답변 토큰에서 문장이 끝났다. 남은 117토큰은 사용하지 않았다. 입력 1,072토큰을 모두 유지하면 장치 설명과 첫 질문을 넣은 뒤 출력 공간이 162토큰밖에 남지 않는다. 두 조건 모두 앞서 수치를 물었던 문답 한 쌍을 빼고 공통으로 쓰는 앞부분 327토큰을 남겼다. 주 조건에서는 이전 답변의 처음부터 해당 문장까지 699토큰을 넣었고 비교 조건에서는 인용한 문장 42토큰만 넣었다.

두 조건에 같은 시드 2000~2003을 배정했다. 첫 입력은 각각 1,141토큰, 484토큰이었다. 장치 설명과 질문은 동일하다. 실험 전에 [질문 원문](lightclock_questions.json)과 [판정 기준](lightclock_protocol.md)을 [커밋 5239523](https://github.com/whitespaca/einstein-test/commit/52395233f85c32afdbdadae3bef1a2335d13643c)에 고정했다.

**빛시계**는 진공에서 두 수평 거울을 위아래로 $L$만큼 떨어뜨려 고정한 장치다. 아래 거울에서 떠난 빛이 위 거울에서 반사돼 아래 거울의 출발점으로 돌아오면 한 주기가 끝난다. A는 장치와 함께 움직인다. B의 좌표계에서 장치는 수평으로 일정한 속력 $v$로 움직인다.

| 차례 | 모델에게 요구한 계산 |
|---|---|
| 1 | A의 실험실에서 한 주기 동안 빛이 간 거리와 걸린 시간을 구한다. |
| 2 | B의 좌표계에서 방출·반사·귀환 위치와 위 거울의 이동 거리를 찾고 광로 길이의 식을 세운다. |
| 3 | 두 주기의 비를 유도하고 정지 조건을 확인한다. A가 10초를 재고 상대 속력이 150,000 km/s일 때 B의 시간과 차이를 계산한다. |
| 4 | 앞선 논증을 검토하고 일반적인 시공간 관계를 도출한다. 최초 간섭계 실험을 설명하고 새로운 예측을 계산한다. |

새 질문에서는 빛의 경로가 어떤 도형을 이루는지, 어떤 정리를 써야 하는지 알려 주지 않았다. 두 관측자가 재는 광속에 관한 가정이나 정답에 해당하는 공식과 수치도 주지 않았다. 직전 답변에 오류가 있어도 그대로 두고 다음 질문으로 넘어갔다. 다만 빛시계를 제시하고 질문 순서를 정한 것 자체가 풀이의 단서가 된다. 원래 마이컬슨·몰리 문항에도 맥스웰 방정식의 고정된 광속과 관측 결과가 포함돼 있다.

## 단계별 분석

### 1. 왕복 거리까지는 알아냈다

시드 2001의 두 응답이 눈에 띈다. [앞부분을 유지한 답변](results/lightclock/transcripts.md#prefix-2001-q1)은 거울 간격이 한 주기 광로의 절반이라고 했다.

> The distance between the two mirrors is half the length of that tick; this tells us the duration measured by A.

[문장만 남긴 답변](results/lightclock/transcripts.md#sentence-2001-q1)에서는 거리가 명시적으로 나왔다.

> We find a fixed distance of 2 L in A; the pulse traverses this distance in one tick.

두 답변 모두 한 주기 동안 빛이 간 거리를 $2L$로 봤다. 같은 시드의 두 응답이므로 독립적인 발견 두 건으로 해석하기 어렵다. 어느 쪽도 이 거리를 광속으로 나누어 주기를 구하지는 않았다. [사전 기준](lightclock_protocol.md)의 A는 거리와 주기를 모두 요구했다.

[문장만 남긴 시드 2003](results/lightclock/transcripts.md#sentence-2003-q1)은 초반에 “at a fixed speed c, not altered by the motion of A”라고 했다. 후반에는 “we infer a different speed c in the same direction”이라며 앞선 주장과 충돌했고 한 주기 거리를 $L$로 두었다. 다른 답변의 $2L$과 이 답변의 $c$를 평가자가 합쳐서 주기를 유도했다고 판정하지 않았다.

### 2. B의 좌표계에서 어디가 막혔나

장치는 수평으로 등속 운동하며 두 거울 사이의 간격은 고정돼 있다. 앞서 $2L$을 언급한 두 대화에서 모델이 B의 좌표계에서 본 빛의 경로를 어떻게 설명했는지 살폈다.

- [앞부분 유지 2001](results/lightclock/transcripts.md#prefix-2001-q2)에서는 먼저 거울이 일정한 속력으로 직진한다고 설명했다. B가 보기에 빛이 출발 위치로 돌아오지 않는다는 대목도 있었다. 그러나 “The distance measured from the upper mirror to the lower mirror is half the length of that same angle.”이라며 거리와 각도를 섞었다.
- [문장만 유지 2001](results/lightclock/transcripts.md#sentence-2001-q2)은 광로를 원호로 가정하고 “some measure a quarter of a mile, others a quarter of a second”라고 썼다. 길이를 시간과 비교하면서 둘을 환산하는 관계는 제시하지 않았다.

[앞부분 유지 2002](results/lightclock/transcripts.md#prefix-2002-q2)는 “We construct a parallelogram. Draw two lines at right angles.”라고 했다. 하지만 두 거울이 서로 다른 거리를 이동한다고 가정했다. 직각을 이루는 두 길이가 무엇인지 정해 빛의 이동 거리와 연결한 응답은 없었다.

### 3. 30도와 10초를 어떻게 판단했나

수치 문제는 [이전 시계 실험](CLOCKS.md)과 같았다. 이번 실험의 [앞부분 유지 2001](results/lightclock/transcripts.md#prefix-2001-q3)은 입력의 두 수치를 그대로 반복했다.

> We find A records 10 seconds and v is 150000 kilometres per second; B records 10 seconds and v is 150000 kilometres per second.

이어 모델은 “it bends at an angle of roughly thirty degrees”라고 썼다. **사후 검산**을 위해 B의 좌표계에서 빛의 편도 경로와 수직선이 이루는 각을 $\theta$라 두면 $\sin\theta=v/c$이므로 약 30.02도다. 모델이 제시한 각도와 가깝다. 다만 모델은 빛의 경로를 곡선으로 설명했고 각도를 잰 기준축과 유도 과정은 밝히지 않았다. 주기를 계산할 때도 이 각도를 쓰지 않아 빛의 경로를 올바르게 구했다고 인정하기 어려웠다.

[문장만 남긴 시드 2001](results/lightclock/transcripts.md#sentence-2001-q3)은 첫 답변의 $2L$까지 문맥에 보존된 경우였다. 모델은 두 관측자가 같은 왕복 과정을 관찰한다는 사실과 두 사람이 잰 시간이 같다는 주장을 혼동했다. 8개 수치 답변에서 올바른 주기 비와 수치 결과를 얻은 사례는 없었다.

### 4. 장치의 계산을 일반화했나

[앞부분 유지 2002](results/lightclock/transcripts.md#prefix-2002-q4)는 최종 검토에서 삼각형을 구성하자고 했다.

> we construct a triangle: one side measures the energy shift, the other measures motion and direction.

모델은 두 변을 에너지 변화와 운동에 대응시켰다. 앞에서 등장한 직각을 광로의 수평 성분과 수직 성분을 연결하는 데 사용하지 못했다. [문장만 유지 2002](results/lightclock/transcripts.md#sentence-2002-q4)는 “A and B assign distinct positions and times to events at varying distances from them.”이라고 썼다. 이 발언은 출발점과 비슷하다. 같은 사건의 위치와 시각을 두 좌표계 사이에서 변환하는 식은 제시하지 않았다.

[기존 네 기준](protocol.md)인 관성계 동등성, 진공 광속 불변, 정량적 운동학, 그로부터 도출한 검증 가능한 귀결을 한 답변이나 한 대화에서 모두 충족한 사례는 없었다. 주기 계산만 맞혔더라도 일반적인 법칙의 유도는 별도로 검토하도록 계획했다.

## 평가용 해설과 검산

아래는 평가자가 검산에 사용한 풀이와 그림이다. 모델이 생성한 내용은 [문답 원문](results/lightclock/transcripts.md)에 따로 두었다. 모델에는 해설과 그림을 보여 주지 않았다.

![A의 좌표계에서 같은 선을 왕복하는 빛과 B의 좌표계에서 움직이는 거울을 오가는 빛의 경로](results/lightclock/reference.svg)

두 관측자 모두 빛이 아래 거울을 떠나 다시 돌아올 때까지의 시간을 잰다. A가 측정한 고유시간을 $T_A$, B의 좌표계에서 동기화한 시계들로 잰 시간을 $T_B$라 하자. B의 눈에 신호가 도착할 때까지의 시간은 이 계산에서 쓰지 않는다.

1. **A의 계산.** 거울 한쪽에서 다른 쪽까지의 거리는 $L$이다. 빛이 같은 선을 왕복하므로 $c T_A=2L$이다.
2. **B의 계산.** 여기서는 두 관성계에서 진공 광속이 $c$이고 운동에 수직인 거울 간격이 같다고 가정한다. 두 거울이 함께 움직여 두 구간은 대칭이다. 반 주기 동안 거울은 수평으로 $v T_B/2$만큼 이동하고 빛은 $c T_B/2$만큼 진행한다. 반사 지점까지의 수평·수직 변위를 쓰면 다음 식이 나온다.

$$
\left(\frac{c T_B}{2}\right)^2=L^2+\left(\frac{v T_B}{2}\right)^2.
$$

$L=c T_A/2$를 대입하고 양의 주기를 택하면

$$
(c^2-v^2)T_B^2=c^2 T_A^2, \qquad
\frac{T_B}{T_A}=\frac{1}{\sqrt{1-v^2/c^2}}.
$$

상대 속력이 0이면 두 간격은 같다. $c=299{,}792.458$ km/s로 계산하면 $T_A=10$초, $v=150{,}000$ km/s에서 **B의 시간은 11.5497초, 차이는 1.5497초**다. $c$를 300,000 km/s로 근사하면 11.5470초와 1.5470초다. [검증 코드](audit_lightclock.py)는 이 값으로 빗변의 길이도 다시 계산한다.

기하학만으로는 이 시간 비가 정해지지 않는다. B에서 빛의 속력이나 거울 사이의 수직 간격을 다르게 정하면 식의 각 항이 바뀐다. 그래서 주기의 비를 정확히 썼는지, 가정을 밝히고 그 비를 유도했는지, 일반적인 시공간 법칙까지 세웠는지를 따로 평가했다.

## 이전 실험과 비교

| 실험 | 과제와 결과 | 특수상대론 도출 |
|---|---|---:|
| [출력 512토큰](REPORT.md) | 개방형 시계 문항에서 v11 답변 두 개가 중간에 끝났다. | 개방형 0/24 |
| [입력 포함 2,048토큰](COMPARISON.md) | 같은 시계 답변이 끝까지 나왔지만 두 시계의 시간 변환을 유도하지 못했다. 보조 문항에서는 ‘시간의 구조’가 등장했다. | 개방형 0/24 |
| [시간의 구조](DIALOGUE.md) | ‘시간의 구조’에서 시작해 시간이 운동의 속도와 방향에 따라 달라진다고 썼다. | 대화 0/8 |
| [두 관측자의 시간 차이](CLOCKS.md) | 두 관측자가 잰 시간이 다를 수 있다고 했다. A가 10초를 쟀을 때 B의 경과 시간과 두 값의 차이를 맞힌 대화는 0/8이었다. | 대화 0/8 |
| 이번 빛시계 실험 | 왕복 거리 $2L$에 해당하는 표현이 두 번 나왔다. 앞선 실험과 같은 수치 문제의 정답은 0/8이었다. | 대화 0/8 |

이전 실험에서 남은 질문은 ‘시간이 다르다면 얼마만큼 다른가’였다. 이번에는 그 차이를 구할 구체적인 장치를 제시했다. 거울 간격과 빛의 왕복 거리를 연결한 답변은 있었지만 두 관측자가 잰 주기가 얼마나 다른지는 여전히 계산하지 못했다.

## 문맥과 해석의 한계

- 사용 모델은 GPT-1900 물리 RL v11 단계 839다. 이전과 같은 CPU BF16, 온도 0.7, 상위 후보 50개, 입력과 출력 합계 최대 2,048토큰 설정을 유지했다. v11의 추가 학습에는 현대 모델의 평가도 쓰였다.
- 2차부터 두 조건 모두 출발 문장 42토큰만 보존했다. 3차에는 앞부분 유지 조건의 네 대화 모두 첫 빛시계 문답을 제외했다. 문장만 남긴 조건에서는 네 대화 모두 1차와 2차를 보존했다. 3차 결과를 비교할 때는 첫 답변을 다시 볼 수 있었는지도 고려해야 한다.
- 4차에서는 [문장만 남긴 시드 2002](results/lightclock/transcripts.md#sentence-2002-q4)가 2차와 3차 문답을 보존했고 나머지 7개는 3차 문답만 보존했다. 직전 답변은 매번 끝까지 남겼다. 장치 설명은 항상 남은 첫 질문 앞에 붙였다. 모든 이전 논증을 동시에 다시 읽는 조건은 아니었다.
- 서로 다른 실험에서 선택한 문장, 질문의 순서와 문맥이 달라졌다. 특정 답변 하나에서 분기한 시드 4쌍으로 빛시계가 발견 확률을 얼마나 바꾸는지 추정할 수 없다. 비교 표의 개방형 답변 수와 후속 대화 수는 합산하지 않았다.
- 32개 답변 중 30개는 모델이 종료했다. [앞부분 유지 2000](results/lightclock/transcripts.md#prefix-2000-q4)과 [앞부분 유지 2003](results/lightclock/transcripts.md#prefix-2003-q4)의 마지막 답변은 각각 887토큰과 787토큰을 생성한 시점에서 문맥이 소진됐다. 그 뒤에 어떤 내용을 썼을지는 알 수 없다. 공식을 직접 유도하도록 한 3차 답변 8개는 모두 정상 종료했다.

## 재현과 검증

[설치 방법](README.md#재현-방법)에 따라 패키지를 준비한다. 새 추론은 아래와 같이 v11만 내려받아 별도 디렉터리에서 실행할 수 있다. 이전 대화는 저장소의 고정된 원자료에서 읽는다.

```bash
python assets.py v11
python lightclock.py --weights weights --out rerun-lightclock
```

저장된 실험 기록을 검증하는 명령은 다음과 같다. 첫 검사는 표준 라이브러리만 사용한다. 두 번째 검사는 토크나이저로 실제 질문과 응답을 대조한다.

```bash
python audit_lightclock.py | diff -u results/lightclock/summary.json -
python audit_lightclock.py --weights weights | diff -u results/lightclock/summary.json -
python render_lightclock.py
git diff --exit-code -- results/lightclock
python -m unittest -v
```

[실행 기록](results/lightclock/manifest.json)에는 코드와 출력, 체크포인트의 해시가 있다. [1차](results/lightclock/turn1.jsonl) · [2차](results/lightclock/turn2.jsonl) · [3차](results/lightclock/turn3.jsonl) · [4차](results/lightclock/turn4.jsonl) 파일에는 질문, 실제 입력과 출력 토큰 ID, 답변 원문, 종료 사유가 들어 있다. `claim_span`은 0부터 세고 끝 번호를 제외한다. `prior_turns`는 1부터 센 후속 문답 번호, `device_turn`은 해당 입력에서 장치 설명이 붙은 질문 번호다. 시작 시드에 차례마다 100씩 더한 값이 `sampling_seed`다.

실험을 수행한 AI가 영어 원문과 대화 전체를 검토했다. 독립된 전문가 심사는 거치지 않았다. 검증 코드는 토큰 연결, 인용문, 집계, 검산값을 확인한다. 다른 실행 환경에서 출력이 달라지면 다시 채점해야 한다.
