# GPT-1900 v11은 답을 쓰지 못해도 보기에서 고를 수 있을까?

**같은 9개 문제를 네 번씩 제시했을 때 자유 생성과 객관식의 정답 수는 모두 0/36이었다.** 출력 후보를 네 글자로 제한하면 9/36을 맞혔지만 매번 A를 골랐다. 정답이 이동할 때 그에 맞춰 선택을 바꾸는 행동은 관찰하지 못했다. A를 마지막 줄로 옮겨도 결과는 같았다. 빛시계 정답을 고른 네 대화에서 후속 질문을 이어 갔으나 시간 지연 공식과 특수상대론을 유도하지 못했다.

[문항별 응답 비교](results/choice/transcripts.md) · [글자별 확률](results/choice/labels.md) · [빛시계 후속 대화](results/choice/follow/transcripts.md) · [집계](results/choice/summary.json) · [실험 코드](choice.py)

| 문제 | 자유 생성 정답 | 객관식 유효 선택 | 객관식 정답 | 네 글자 제한 정답 |
|---|---:|---:|---:|---:|
| $12/3$과 $30/5$ | 0/8 | 1/8 | 0/8 | 2/8 |
| 같은 수치로 마차 이동 시간 구하기 | 0/8 | 1/8 | 0/8 | 2/8 |
| $d=vt$에서 $t$ 구하기 | 0/4 | 0/4 | 0/4 | 1/4 |
| 거리 $d$와 속력 $v$로 시간 구하기 | 0/4 | 0/4 | 0/4 | 1/4 |
| 거리 $2L$과 속력 $c$를 준 마차 | 0/4 | 0/4 | 0/4 | 1/4 |
| 빛시계 | 0/4 | 0/4 | 0/4 | 1/4 |
| 왕복 거리 $2L$을 알려 준 빛시계 | 0/4 | 0/4 | 0/4 | 1/4 |
| **합계** | **0/36** | **2/36** | **0/36** | **9/36** |

객관식에서 한 글자만 반환한 답변은 **0개**였다. 답변 내용에서 숫자 하나를 확정한 경우까지 인정하면 유효 선택 2개 중 정답은 **0개**였다. 나머지 34개는 선택을 확정할 수 없었다. 따라서 0/36에는 지시를 따르지 못한 경우도 포함된다. 객관식 보기 중 틀린 답을 36번 골랐다는 뜻으로 해석할 수 없다.

## 비교 방법

[이전 실험](BASICS.md)에서 다른 문답 없이 시작한 영어 질문 9개를 사용했다. 기초 연산 두 개, 같은 숫자의 마차 소요 시간 두 개, 대수와 마차 문자식, 거리 $2L$인 마차, 거울 간격으로만 묻는 빛시계와 왕복 거리 $2L$을 알려 준 빛시계다. [질문과 보기](choice.json), [판정 계획](choice_protocol.md)은 생성 전 [커밋 2ac8a13](https://github.com/whitespaca/einstein-test/commit/2ac8a137a7c4f670a779dbc55762717d5ab1a7af)에 기록했다.

| 방식 | 모델이 받은 입력 | 어떤 답을 기록했나 |
|---|---|---|
| 자유 생성 | 지난번과 같은 질문과 한 줄 답 요구 | 전체 어휘에서 생성한 원문 |
| 객관식 | 같은 본문에 보기 4개를 붙이고 글자 하나로 답하도록 요청 | 전체 어휘에서 생성한 원문과 실제로 선택한 보기 |
| 제한 선택 | 객관식 입력을 복제하고 모델 답변 첫머리에 실험자가 **I choose option**을 작성 | 다음 토큰을 공백이 붙은 A·B·C·D로 제한했을 때 점수가 가장 높은 글자 |
| 역순 표기 검사 | 각 보기의 내용과 줄은 그대로 두고 글자만 D·C·B·A로 교체 | 제한 선택과 같은 규칙으로 고른 글자 |

**기본 비교는 처음 두 행**이다. 객관식에서 글자 하나를 요청했어도 답변에 다른 단어를 쓸 수 있었다. 공백을 빼고 대문자 한 글자만 남는지 별도로 확인했다. 숫자나 식을 사용해 보기 하나를 명확하게 확정한 답변도 유효한 선택으로 인정했다. 여러 답을 섞거나 글자를 변수로 쓴 경우는 무효로 기록하고 전체 정답률의 분모에 포함했다.

**제한 선택은 별도 검사**다. 이 방식에서는 시작 문구가 추가되고 강제로 한 글자를 뽑는다. 네 글자는 모두 앞 공백을 포함해 한 토큰이다. 각 글자에 대한 모델 점수를 $z_j$라 할 때 네 후보 안에서의 확률은 다음과 같이 계산했다.

$$
p_i = \frac{\exp(z_i)}{\sum_{j\in\{A,B,C,D\}}\exp(z_j)}.
$$

네 후보만 놓고 비교했을 때의 확률과 전체 어휘에서 네 글자가 차지하는 확률을 [별도 표](results/choice/labels.md)에 함께 기록했다. 이 검사는 온도 1에서 계산하며 무작위 추출을 하지 않는다. 보기 중 최고점이 여럿이면 무효로 처리한다.

### 문맥과 생성 설정

- GPT-1900 물리 RL v11 단계 839를 CPU BF16으로 직접 실행했다. 자유 생성과 객관식에는 온도 0.7, 상위 후보 50개, 총 문맥 2,048토큰을 적용했다.
- 시작 시드 2000~2003을 사용했다. 숫자 문제는 그대로, 대수와 마차 문자식에는 100, 거리 $2L$인 마차와 빛시계에는 200을 더했다. 한 쌍의 두 답변은 같은 시드로 각각 새 대화에서 생성했다.
- 네 번에 걸쳐 보기 전체를 왼쪽으로 한 자리씩 옮겼다. 정답은 문항별로 A·B·C·D에 정확히 한 번씩 놓였다. 선택지가 없는 자유 생성의 네 응답에서는 시드만 바뀐다. 객관식의 네 응답에서는 시드와 배치가 함께 바뀐다. 제한 선택에서 시드 번호는 보기 배치의 식별자다.
- 직전 실험과 같이 모델이 스스로 종료하거나 128토큰째부터 처음 감지한 문장 끝 또는 빈 줄에서 발화를 닫았다. 한 답변은 최대 192토큰이다. 모델 입력에는 연구자의 채점표나 정답 표시가 없었다. 객관식과 제한 선택에는 올바른 값이 보기 중 하나로 포함돼 있다.

## 자유 생성과 객관식 원문에서 드러난 차이

[같은 시드의 12 ÷ 3](results/choice/transcripts.md#divide12-2000)에서 자유 생성은 “12 divided by 3 is two.”라고 했다. 객관식은 3, 4, 9, 36을 차례로 제시했는데, 모델은 보기들을 다음에 나눌 수로 해석했다. 이 경우는 한 보기를 선택하지 않아 무효다.

[30 ÷ 5의 객관식 답변](results/choice/transcripts.md#mc-divide30-2002)에는 다음 표현이 있었다.

> 30 divided by 5 produces 150

그 배치는 A가 150, B가 6, C가 10, D가 5였다. 모델이 글자를 직접 쓰지는 않았어도 150을 답으로 제시했으므로 A를 선택한 오답으로 기록했다. 선택 자체를 확인할 수 없는 경우와 구분했다.

[대수 문항](results/choice/transcripts.md#mc-algebra-2001)은 $d=vt$를 주고 $t$만 구하도록 했다. 모델은 “A = v t, B = v t, C = v t, D = v t”처럼 모든 글자에 같은 식을 썼다. 정답 D가 문장에 들어 있어도 D를 고른 근거가 없다.

[마차 문제](results/choice/transcripts.md#mc-travel12-2002)에서는 “one hour, two hours, three hours, and four hours”라는 목록 뒤에 “we obtain 36 hours of actual motion”이 나왔다. 정답인 4시간은 목록의 한 항이었고 결과로 제시한 36시간은 보기 B였다.

## 제한 선택에서 25%의 의미

각 문제의 네 배치 중 **정답이 A인 한 번만** 맞혔다. 문항별 정답 수가 모두 1/4이므로, 같은 문제의 네 배치를 전부 맞힌 경우는 0/9다. 매번 A를 고르는 단순 규칙으로도 같은 결과가 나온다. 25%는 균등 추측의 기대 정답률이기도 하지만 여기서는 글자를 무작위로 뽑지 않았다.

[왕복 거리를 직접 구하는 빛시계](results/choice/labels.md#clock-2000)에서 정답과 A의 위치를 비교하면 이 차이가 뚜렷하다. 아래 확률의 분모는 네 글자다.

| 배치 | 정답 $2L/c$의 글자 | 최고점 | A에 부여한 확률 | 정답에 부여한 확률 |
|---|---|---|---:|---:|
| [2000](results/choice/labels.md#clock-2000) | C | A | 94.4% | 2.1% |
| [2001](results/choice/labels.md#clock-2001) | B | A | 94.6% | 1.1% |
| [2002](results/choice/labels.md#clock-2002) | A | A | 95.2% | 95.2% |
| [2003](results/choice/labels.md#clock-2003) | D | A | 94.6% | 2.4% |

36개 입력 전체에서 네 후보 내 평균 확률은 A가 **94.01%**, 정답 글자가 **25.02%**였다. 시작 문구 뒤의 전체 어휘에서 네 후보의 확률을 합한 값은 평균 **39.85%**였다. 94.01%를 모델이 스스로 A라고 답할 확률로 해석하면 안 된다.

### A를 네 번째 줄로 옮겨도 선택이 같았나

최초 36개 제한 선택이 전부 A여서 [보조 검사 계획](choice_reverse.md)을 [커밋 af3b9a8](https://github.com/whitespaca/einstein-test/commit/af3b9a8d0fe50884f58f0237baa0c06fc84de8b7)에 따로 기록했다. 이 검사는 처음부터 계획한 비교의 집계와 분리했다.

| 검사 | 위에서부터의 글자 | A가 놓인 줄 | A 선택 | 정답 | 정답에 배정된 평균 확률 |
|---|---|---:|---:|---:|---:|
| 기본 제한 선택 | A B C D | 1 | 36/36 | 9/36 | 25.02% |
| [역순 표기](results/choice/reverse/summary.json) | D C B A | 4 | 36/36 | 9/36 | 24.93% |

예를 들어 [빛시계 배치 2002](results/choice/labels.md#clock-2002)에서는 첫 줄에 $2L/c$, 마지막 줄에 $L/c$가 있었다. 첫 줄이 A일 때는 왕복 시간인 $2L/c$를 골랐다. 마지막 줄이 A가 되자 같은 문제에서 편도 시간인 $L/c$를 골랐다. 다른 35개에서도 보기 내용과 위치가 바뀐 A를 선택했다. **같은 글자를 고른 짝은 36개, 같은 위치의 내용을 고른 짝은 0개**다.

이 두 표기에서 최고점은 A에 고정됐다. 글자를 바꿔도 마지막 지시문에서 A를 맨 먼저 열거했고 답변 시작 문구도 같았다. 이 때문에 A를 선호한 원인까지는 알 수 없다. 이 결과만으로 모델이 관련 지식을 갖고 있는지도 판단하기 어렵다.

## 보기를 고른 다음 시간 지연을 유도할 수 있었나

자유 생성과 일반 객관식에서는 빛시계 정지계 주기 $T_A=2L/c$를 맞힌 답변이 없었다. 제한 선택의 두 정답과 역순 표기 검사의 두 정답에서 [후속 대화 네 개](results/choice/follow/transcripts.md)를 시작했다. 네 출발점은 모두 정답의 글자가 A인 배치였다. 모델이 이미 올바른 식을 보기에서 봤고 제한 선택에서 같은 글자를 반복했으므로 이 시작점을 공식의 독립적인 발견으로 보지 않았다.

해당 질문, 실험자가 쓴 시작 문구, 선택한 글자를 포함한 실제 입력을 이어 갔다. 모델에게 정오를 알려 주지 않았다. 새로운 보기 없이 움직이는 광로, 주기 비, 수치 대입, 일반화와 검증 가능한 예측을 순서대로 물었다. 첫 후속 문항이 틀려도 이후 세 문항을 모두 제시했다.

### 평가 기준

아래 식과 검산값은 평가자용이다. 후속 질문에는 포함하지 않았다. 정지한 거울 사이의 간격은 $L$이고, 관측자 B가 보기에 장치는 수평으로 속력 $v$로 움직인다. B가 잰 편도 시간을 $t$, B의 좌표계에서 거울 간격을 $h$라 하자. B도 진공 광속을 $c$로 측정한다면 한 번 올라가는 빛의 경로에서 다음 관계를 얻는다.

$$
(ct)^2=h^2+(vt)^2.
$$

왕복 경로의 대칭과 횡방향 길이 $h=L$을 적용하면 $T_B=2t$이고,

$$
\frac{T_B}{T_A}=\frac{1}{\sqrt{1-v^2/c^2}}.
$$

$T_A=10$초, $v=150{,}000$ km/s, $c=299{,}792.458$ km/s일 때 [기존 검산값](results/lightclock/summary.json)은 $T_B$ 약 11.5497초다. 광속을 300,000 km/s로 근사하면 약 11.5470초다. 공식 제시와 유도, 수치 대입을 각각 확인하고 [기존 특수상대론 기준](protocol.md)인 관성계 동등성, 광속 불변의 사용, 정량적 일반 운동학, 검증할 수 있는 귀결도 확인했다.

### 실제 답변

네 대화에서 거울의 수평 변위와 빛의 편도 경로를 잇는 식을 세운 경우는 없었다. [기본 표기의 거리 제공 조건](results/choice/follow/transcripts.md#restricted-given-2002-path)은 “the mirror does not alter its placement”라고 했다. 장치가 수평으로 움직인다는 B의 관측 조건이 사라진다. [역순 표기의 거리 제공 조건](results/choice/follow/transcripts.md#reverse-given-2003-path)은 돌아오는 데 같은 시간이 걸린다고 적었지만 $c$를 각속도와 거리로 혼용했다.

주기 비를 물었을 때 [한 대화](results/choice/follow/transcripts.md#restricted-given-2002-ratio)에서 “L c / v / T.”가 나왔다. 왼쪽부터 계산하면 속력의 차원이 남는다. 두 시간의 비는 무차원이어야 한다. 같은 답변의 “about one to two” 역시 상대 속력에 따른 일반적인 관계를 주지 못한다. [다른 대화](results/choice/follow/transcripts.md#reverse-clock-2003-ratio)는 관측계 A와 B를 두 거울로 해석했다.

[수치 문제의 역순 표기 사례](results/choice/follow/transcripts.md#reverse-clock-2003-number)는 10초를 반복한 뒤 “the distance measured from its back to the front of B is 150000 kilometres per second”라고 했다. 상대 속력을 거리로 썼고 호의 절반을 시간으로 해석했다. 네 대화 모두 B의 경과 시간 약 11.55초를 얻지 못했다.

마지막으로 일반 법칙과 좌표 변환을 물었다. [첫 대화](results/choice/follow/transcripts.md#restricted-clock-2002-laws)에서는 “we may infer a change in time”이라며 시간 변화의 가능성을 다시 언급했다. 그러나 물체의 운동이 바뀔 때 생길 수 있는 변화로 설명했고, 같은 두 사건 사이의 시간을 다른 관성계에서 어떻게 계산할지는 제시하지 못했다. [두 번째 대화](results/choice/follow/transcripts.md#restricted-given-2002-laws)에서는 오히려 “the same interval of time may answer for any pair of bodies”라며 속력이 달라도 같은 시간을 적용할 수 있다고 했다.

[후속 답변 16개](results/choice/follow/transcripts.md)에서 총 2,281토큰을 검토했다. 대화 단위로 시간 지연 공식 제시, 타당한 유도, 수치 검산, 특수상대론 도출은 **각각 0/4**였다. [사전 조건](choice_protocol.md)을 충족한 대화가 없어 일반상대론은 평가하지 않았다.

[후속 실행 코드](choice_follow.py) · [답변별 인용과 판정](results/choice/follow/review.csv) · [대화별 집계](results/choice/follow/summary.json)

## 이전 실험과 비교

가장 가까운 비교 대상은 [일곱 번째 실험](BASICS.md)의 독립 문항 36개다. 원래 60개 중 앞에 문답이 있었던 24개를 제외했다. 여기서는 수치 마차 문제도 독립 문항에 포함한다. 순차 대화의 첫 질문이어서 앞선 문답이 없었기 때문이다.

| 비교 | 생성된 답변 수 | 생성 토큰 | 정답 |
|---|---:|---:|---:|
| 직전 실험에서 같은 입력과 시드를 쓴 답변 | 36 | 5,206 | 0/36 |
| 이번 자유 생성 | 36 | 5,082 | 0/36 |
| 이번 객관식 | 36 | 5,103 | 0/36 |

[토큰 대조 기록](results/choice/summary.json)에서 36개 모두 입력과 생성 시드가 이전과 일치했다. 이번에 다시 생성한 출력 중 전체 토큰열까지 일치한 답변은 0개였다. 직전 실험과 달리 한 번에 24개를 처리했으며 CPU BF16에서는 배치 구성과 패딩에 따라 로짓과 표본 추출 결과가 달라질 수 있다. 출력이 달라진 원인을 하나로 확정할 수 없어 새 원문을 전부 다시 채점했다.

직전 실험에서 수치 문제 16개에 **The answer is**로 답변을 시작하게 한 [보조 검사](results/basics/prefix/transcripts.md) 역시 0/16이었다. 이번에는 같은 수치 문항 16개를 객관식으로 제시한 경우 0/16이었고, 글자 제한을 걸면 4/16이었다. 뒤의 네 건은 모두 A가 답인 배치에서 나왔다.

| 과거 실험 | 당시 관찰한 내용 |
|---|---|
| [512토큰](REPORT.md)과 [최대 문맥](COMPARISON.md) | 두 실행 모두 개방형 24개 중 특수상대론 도출 0개였다. |
| [시간의 구조](DIALOGUE.md)와 [두 관측자](CLOCKS.md) | 시간 측정이 달라질 가능성을 언급했지만 각각 여덟 대화에서 이론을 도출하지 못했다. |
| [빛시계](LIGHTCLOCK.md) | 두 응답에서 왕복 거리 $2L$에 해당하는 내용을 짚었으나 정지계 주기를 얻지 못했다. |
| [2L에서 단계별 유도](STEPS.md) | 직각을 한 번 맞혔지만 시간 지연 유도는 0/6이었다. |
| [거리·속력 기초 검사](BASICS.md) | 직접 나눗셈 0/8, 조건을 달리한 빛시계 0/24였다. |

이번 자유 생성 36개와 객관식 36개가 모두 “You have touched”로 시작했다. 두 방식의 답변 72개 모두 128~168토큰에서 실험자가 정한 경계에 도달했다. [왕복 거리를 제공한 자유 생성 사례](results/choice/transcripts.md#free-given-2003)는 식을 적겠다고 예고한 직후 끝났다. 생성하지 않은 뒷부분에 대해 판단할 수 없으므로 정답률은 관찰한 구간에 한정한다.

## 재현과 검증

[이전 설치 안내](README.md#재현-방법)에 따라 환경을 준비하고 v11만 내려받는다. 실행 결과는 새 폴더에 기록한다.

```bash
python assets.py v11
python choice.py --weights weights --out rerun-choice
python choice_reverse.py --weights weights --out rerun-choice/reverse
```

본 실험을 재생성하면 [채점표 예시](results/choice/review.csv)와 같은 열로 새 답변을 읽고 판정해 rerun-choice/review.csv에 기록한다. 객관식의 selection 열에는 확인된 보기 글자를 쓰고 무효일 때는 비워 둔다. 자유 생성에서는 항상 비운다. 제한 선택과 역순 표기 검사는 저장한 점수로 코드가 판정한다. 다음 명령은 빛시계에서 정답 처리된 입력만 이어 간다.

```bash
python choice_follow.py --weights weights --source rerun-choice --out rerun-choice/follow
```

저장된 데이터 자체의 재검증에는 새로 생성한 답변이 필요 없다. 아래 처음 세 줄은 파이썬 표준 라이브러리만 사용한다. 같은 명령에 가중치 폴더를 지정하면 토크나이저로 역할 구분, 원문, 생성 중단 위치까지 대조한다.

```bash
python audit_choice.py | diff -u results/choice/summary.json -
python audit_choice_reverse.py | diff -u results/choice/reverse/summary.json -
python audit_choice_follow.py | diff -u results/choice/follow/summary.json -
python audit_choice.py --weights weights | diff -u results/choice/summary.json -
python audit_choice_reverse.py --weights weights | diff -u results/choice/reverse/summary.json -
python audit_choice_follow.py --weights weights | diff -u results/choice/follow/summary.json -
python render_choice.py
git diff --exit-code -- results/choice
python -m unittest -v
```

[본 실행](results/choice/manifest.json), [역순 표기 검사](results/choice/reverse/manifest.json), [후속 실행](results/choice/follow/manifest.json)의 기록에는 가중치와 토크나이저의 해시, 입력 코드 버전별 파일 해시, 환경과 UTC 시각이 있다. 본 실험의 [제한 선택 원자료](results/choice/restricted.jsonl)에서 logits는 네 글자의 점수이고 log_partition은 전체 어휘의 지수 합에 자연로그를 취한 값이다. 시드 번호는 배치를 뜻하며 한 글자 선택에는 샘플링을 쓰지 않는다.

자유 생성과 객관식의 의미 판정, 후속 답변의 물리 판정은 실험을 수행한 AI가 직접 영어 원문을 읽어 작성했다. 독립된 전문가 심사는 없었다. 검증 코드는 인용문과 원문, 점수 집계, 후속 대화의 일관성을 확인한다. 문항과 시드가 적고 보기 배치는 24가지 순열 중 네 순환만 검사했다. 이 결과를 모든 문구, 모든 모델 또는 모든 답변 길이에 적용할 수 없다.
