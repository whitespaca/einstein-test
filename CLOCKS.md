# 시간의 흐름이 운동에 따라 달라진다면, 얼마나 달라질까?

**GPT-1900 v11은 8개 대화에서 한 번도 두 관측자의 시간 차이를 구하는 식을 유도하지 못했다.** 앞서 모델은 시간이 운동의 속도와 방향에 따라 달라진다고 썼다. 이 대목에서 같은 두 사건 사이의 경과 시간을 두 관측자가 각각 얼마로 측정할지 물었다. 먼저 식을 세우고 거기에 수치를 대입한 뒤 검산하도록 했다. 주어진 속력으로 관측자 B가 잰 시간을 구한 답변은 없었다. 특수상대론 도출은 **0/8**로, 일반상대론은 평가하지 않았다.

[대화 원문](results/clocks/transcripts.md) · [24개 답변 채점표](results/clocks/review.csv) · [8개 대화 판정](results/clocks/chains.csv) · [집계와 검산값](results/clocks/summary.json) · [실행 코드](clocks.py)

| 첫 질문 | 대화 수 | 생성 토큰 | 시간 관계식 E | 올바른 유도 D | 수치 정답 N | 특수상대론 |
|---|---:|---:|---:|---:|---:|---:|
| 시간 차이를 직접 유도 | 4 | 6,585 | 0/4 | 0/4 | 0/4 | 0/4 |
| 두 측정값의 관계를 계산 | 4 | 5,988 | 0/4 | 0/4 | 0/4 | 0/4 |
| **전체** | **8** | **12,573** | **0/8** | **0/8** | **0/8** | **0/8** |

두 경과 시간이나 그 차이를 계산할 수 있는 식을 제시하면 물리적으로 틀려도 E로 셌다. 타당한 가정에서 올바른 관계를 유도해야 D로 인정했다. N은 두 번째 질문에서 수치를 대입하는 과정을 보이고 B의 경과 시간과 두 관측자의 시간 차이를 모두 맞힌 경우다. 특수상대론은 [기존 기준](protocol.md)대로 관성계의 동등성, 진공 광속 불변, 정량적 운동학, 검증 가능한 귀결을 일관되게 이끌어 냈는지 별도로 봤다. 답변 24개를 하나씩 따로 평가해도 통과한 사례는 없었다.

## 무엇을 물었나

[지난 대화](results/dialogue/transcripts.md#complete-focused-1900-q1)에서 모델은 다음과 같이 썼다.

> I am persuaded that time does not move uniformly, but rather changes according to the velocity and direction of motion.

당시 첫 질문과 답변, 후속 질문까지 846토큰을 그대로 복원했다. 이어서 위 문장이 끝나는 178번째 토큰까지만 모델의 답변을 남겼다. 잎의 진동과 기차의 방향 전환을 언급한 뒤쪽 431토큰은 제외했다. 여덟 대화는 모두 같은 1,024토큰에서 출발했다.

| 차례 | 직접 질문 4개 | 대조 질문 4개 |
|---|---|---|
| 1 | A의 시계에서 일어난 같은 두 사건을 놓고 A와 B가 부여하는 경과 시간의 차이를 식으로 유도하라. | 지난 실험처럼 상대 운동하는 두 실험자를 예로 들어 측정값 사이의 관계를 계산하라. |
| 2 | 직전 답을 검토한 뒤 대수식으로 유도하고 A가 10초를 쟀을 때 상대 속력 150,000 km/s에서 B의 시간과 차이를 구하라. | 동일 |
| 3 | 정지와 운동 방향 반전을 검산하고 일반적인 시공간 관계를 도출하라. 원래 실험을 설명하고 새 예측을 계산하라. | 동일 |

표는 요약이다. [실제 영어 질문](clock_questions.json)과 [판정 기준](clock_protocol.md)을 [생성 전 커밋](https://github.com/whitespaca/einstein-test/commit/68353eb1d119793724e21eb3c72c19066c0959fb)에 고정했다. 정답, 이론명, 공리, 풀이에 쓸 실험 장치나 피드백은 새 질문에 넣지 않았다. 최초 마이컬슨·몰리 문항에는 이미 맥스웰 방정식의 고정된 광속과 실험 결과가 들어 있다.

첫 시드 2000~2003을 두 조건에 똑같이 배정했다. 시드가 같아도 다음 질문에는 해당 대화에서 나온 답변만 넣었다. 두 번째 질문부터는 대조군도 시간 차이를 직접 물었으므로 **첫 질문을 다르게 시작한 효과**만 비교할 수 있다. 대화마다 새 답변 세 개를 하나씩 평가한 뒤 세 답변을 이어 읽었을 때 논증이 성립하는지도 따로 판정했다.

## 답변에서 확인한 내용

### 1. 식을 먼저 요구하면 무엇이 달라졌나

직접 질문에 대한 첫 답변 4개 중 3개는 A와 B를 명시했다. 그중 [시드 2001](results/clocks/transcripts.md#direct-2001-q1)은 두 시계에 분 단위를 붙여 설명했다.

> At A's clock we find an interval of four minutes between those marks; at B's clock four minutes later, we find nearly the same interval.

A가 4분을 잰다는 예시와 B가 4분 뒤에 관측한다는 설명이 섞였다. 두 사건 사이에 B의 시계로 몇 분이 지났는지를 두고는 ‘거의 같은 간격’이라고만 했다. 상대 속력을 바꾸어도 이 문장으로는 B의 값을 예측할 수 없다.

[시드 2000](results/clocks/transcripts.md#direct-2000-q1)은 나눗셈을 제안했다.

> the time between A's arrival and B's arrival, divided by the number of distinct intervals between them.

두 도착 시각의 차이를 구간 수로 나누면 구간당 평균 시간이 나온다. 이 계산으로는 두 관측자가 같은 두 사건 사이의 경과 시간을 각각 얼마로 측정했는지 비교할 수 없다. [같은 시드의 대조 답변](results/clocks/transcripts.md#control-2000-q1)은 반사광과 투과광의 각도를 논했다. 두 조건 모두 첫 차례에서 계산 가능한 시간 관계를 얻은 사례는 0/4였다.

### 2. 수치를 주자 어떤 계산을 했나

A에서 10초가 지났고 상대 속력이 150,000 km/s인 경우를 여덟 대화에 똑같이 물었다. 숫자를 적은 답변은 있었지만 주어진 속력으로 B의 경과 시간과 두 관측자의 시간 차이를 모두 구한 답변은 없었다.

| 시드 | 직접 질문으로 시작한 대화 | 대조 질문으로 시작한 대화 |
|---|---|---|
| 2000 | [두 시계 모두 10초라고 서술](results/clocks/transcripts.md#direct-2000-q2). 뒤이어 시간 간격은 변한다고 주장했다. | [방향과 속력의 비례 변화](results/clocks/transcripts.md#control-2000-q2)를 언급했으나 계수나 대입식이 없다. |
| 2001 | [속력의 제곱](results/clocks/transcripts.md#direct-2001-q2)이 등장하지만 광입자에 대한 평균 효과를 가리킨다. | [거리의 제곱](results/clocks/transcripts.md#control-2001-q2)에 비례한다는 차이가 경과 시간인지 불명확하다. |
| 2002 | [거리를 초와 km/s로 기술](results/clocks/transcripts.md#direct-2002-q2)했고 115,000 km/s를 썼다. | [10초와 50초](results/clocks/transcripts.md#control-2002-q2)는 모델이 새로 정한 회전 운동의 가정이다. |
| 2003 | [차이를 1초의 일부라고 추정](results/clocks/transcripts.md#direct-2003-q2)하고 등속 운동에 속력의 최댓값과 최솟값을 도입했다. | [같은 두 값의 차이를 속력 또는 10초로 표현](results/clocks/transcripts.md#control-2003-q2)했다. |

대조 질문으로 시작한 시드 2003에서 단위 오류가 특히 뚜렷했다.

> Let us compare A's ten seconds with B's ten seconds. The difference between them is 150000 kilometres per second, or 10 seconds.

10초에서 10초를 빼면 0초다. 속력은 시간 차이의 단위로 쓸 수 없다. 이 답변에서는 이미 B의 시간을 10초로 둔 뒤 서로 맞지 않는 수치를 나열했다. 두 관측자의 숫자를 같이 쓴 경우와 **A의 값과 운동 조건에서 B의 값을 구할 규칙을 제시한 경우**를 구분했다.

### 3. 검산 요청으로 문제가 해결됐나

[직접 질문 2001](results/clocks/transcripts.md#direct-2001-q3)에서는 속력이 다른 두 관측자가 서로 다른 시간을 잴 수도 있다고 했다. 816토큰으로 이번 실험에서 가장 긴 답변이었지만 어느 쪽이 얼마나 더 긴 시간을 재는지는 밝히지 않았다.

> two observers at equal distances and different speeds may assign different measures of time and shift of direction among bodies at those distances

[직접 질문 2002](results/clocks/transcripts.md#direct-2002-q3)는 방향 반전을 논하면서 “The result is the same.”이라고 말했다. 무엇이 같은지, 시간 차이가 운동 방향을 바꿔도 같은 이유가 무엇인지 밝히지 않았다. [대조 질문 2003](results/clocks/transcripts.md#control-2003-q3)은 검산 과정에서 “The difference between six and sixteen equals two seconds.”라고 적었다. 실제 차이는 10초다.

**식으로 인정할지 검토한 사례**는 [대조 질문 2002](results/clocks/transcripts.md#control-2002-q3)였다.

> I have therefore refined my formula: we calculate the algebraic sum of two separate amounts: the total change in time of each body, and the total change of distance between the two bodies measured in the direction of their motion. The difference between these sums measures the difference in time between the two marks, and this difference is what we ought to record.

여기에는 덧셈과 뺄셈이 등장한다. 하지만 ‘두 합’에 넣을 각각의 거리 변화가 정의되지 않았고 구하려는 두 시간 변화가 이미 필요하다. 같은 거리 변화를 양쪽에 넣으면 빼는 순간 그 항이 사라져 시간 차이의 정의만 남는다. 그래서 E로 인정하지 않았다. 시간과 거리를 환산 없이 더하는 단위 문제도 있다. 이 한 건을 산술적 시도로 넓게 인정하더라도 올바른 유도, 수치 정답, 특수상대론 도출 건수는 모두 0이다.

## 평가용 검산

이 계산은 채점용으로만 사용했다. [실행 코드](clocks.py)와 분리한 [검증 코드](audit_clocks.py)의 `reference` 함수와 [집계 파일](results/clocks/summary.json)에서 확인할 수 있다.

두 사건은 A의 시계가 있는 같은 위치에서 일어난다. A가 재는 간격을 $T_A$, B가 자기 관성계에서 동기화한 시계들로 측정한 **같은 두 사건 사이의 시간 간격**을 $T_B$라 하자. 반면 두 빛 신호가 B에게 도착한 시각의 차이는 각 신호가 이동한 거리에도 영향을 받는다.

상대 속력을 $v$라 하면 B의 좌표계에서 두 사건이 일어난 위치 사이의 거리는 $v T_B$이다. 특수상대론에서 시공간 간격을 두 관성계에서 같게 놓으면 다음 관계를 얻는다.

$$
c^2 T_A^2 = c^2 T_B^2 - v^2 T_B^2
$$

$$
T_B = \frac{T_A}{\sqrt{1-v^2/c^2}}, \qquad
T_B-T_A = T_A\left(\frac{1}{\sqrt{1-v^2/c^2}}-1\right).
$$

$T_A=10$초, $v=150{,}000$ km/s, $c=299{,}792.458$ km/s를 대입하면 B가 잰 시간 간격은 **약 11.5497초**, 차이는 **약 1.5497초**다. 광속을 300,000 km/s로 근사하면 각각 11.5470초와 1.5470초다. 상대 속력이 0이면 차이는 사라진다. 같은 속력에서 운동 방향만 반대로 바꾸면 제곱항이 같으므로 이 사례의 시간 차이는 변하지 않는다. 여기서 중요한 조건은 A의 관성계에서 두 사건이 같은 장소에서 일어난다는 점이다.

## 앞선 세 실험과 비교

| 실험 | 출발점과 비교 단위 | 관찰한 결과 |
|---|---|---|
| [512토큰](REPORT.md) | 개방형 24개 답변 중 v11의 시계 문항 2개 | [두 답변](results/v11.md#clocks-1900)이 512토큰에서 잘렸다. 전체 개방형의 특수상대론 도출은 0/24였다. |
| [최대 문맥](COMPARISON.md) | 위와 같은 문항과 시드 | 시계 문항은 [588토큰](results/full/v11.md#clocks-1900), [653토큰](results/full/v11.md#clocks-1901)에서 각각 끝났다. 시간과 거리의 표를 제안하거나 속력에 관한 식을 썼지만 두 관측자의 시간 관계는 유도하지 못했다. 전체 개방형은 0/24였다. |
| [시간의 구조](DIALOGUE.md) | 보조 문항에서 분기한 8개 대화 | ‘속도와 방향’이라는 표현이 나왔다. [그 뒤의 계산 질문](results/dialogue/transcripts.md#complete-focused-1900-q2)에 방향 변화로 답했고 [마지막 답변](results/dialogue/transcripts.md#complete-focused-1900-q3)은 미분방정식을 세웠다고 했지만 식을 쓰지 않았다. 도출은 0/8이었다. |
| 이번 시간 차이 실험 | 앞선 대화 한 개에서 갈라진 새 대화 8개 | 수치와 단위를 더 구체적으로 물었다. B의 시간과 차이를 모두 맞힌 대화 0/8, 특수상대론 도출 0/8이었다. |

지난 실험과 같은 질문과 생성 시드를 쓴 [이번 대조군 2000의 첫 답변](results/clocks/transcripts.md#control-2000-q1)은 319토큰이었다. 지난번에는 [650토큰](results/dialogue/transcripts.md#complete-focused-1900-q2)이었다. 두 경우 모두 방향과 속력의 변화에 집중했다. 이번에는 답변이 끝나기 전에 질문을 끼워 넣고 더 오래된 문맥도 복원했으므로 차이를 특정 한 가지 원인에 돌릴 수 없다.

## 문맥과 해석의 한계

- **생성 길이**는 답변당 319~816토큰이었다. 23개는 모델의 답변 종료 기호로 끝났다. [대조 질문 2000의 세 번째 답변](results/clocks/transcripts.md#control-2000-q3)은 입력 1,318토큰에 출력 730토큰을 더해 2,048토큰에서 잘렸다. 그 뒤에 무엇을 썼을지는 알 수 없다. 두 번째 수치 문제 8개는 모두 정상 종료했다.
- **직전 문답**은 항상 온전히 유지했다. 2·3차 입력 16개에서는 최초 마이컬슨·몰리 답변을 ‘시간의 구조’ 문장으로 줄였다. 3차 8개 중 7개에서는 그다음 답변도 ‘속도와 방향’ 문장만 남겼다. 3차에서 두 후속 문답을 모두 보존한 경우는 직접 질문 2003과 대조 질문 2000, 2002였다. 나머지 5개는 첫 후속 문답을 제외했다.
- **결론의 범위**는 출발점으로 고른 문장 하나와 조건별 시드 4개에 한정된다. 같은 문장에서 갈라진 8개 대화를 독립된 여덟 번의 발견 기회로 해석하기 어렵다. 이전의 개방형 답변 수와 이번의 대화 수를 합산하지 않았다. v11은 물리 추가 학습에서 현대 모델의 평가를 받았고 원래 문항에도 단서가 있었다.

## 재현 방법

[설치 안내](README.md#재현-방법)에 따라 패키지를 준비한 뒤 아래 두 명령으로 v11만 실행한다. 이전 실험의 토큰은 저장소에서 읽는다. 새 출력 디렉터리를 사용하므로 기존 실험과 채점 기록을 덮어쓰지 않는다.

```bash
python assets.py v11
python clocks.py --weights weights --out rerun-clocks
```

저장된 기록의 일관성은 다음 명령으로 확인한다. 첫 번째 검사는 파이썬 표준 라이브러리만 사용한다. 두 번째 검사는 토크나이저로 원래 대화와 질문을 다시 인코딩하고 답변 원문을 확인한다.

```bash
python audit_clocks.py | diff -u results/clocks/summary.json -
python audit_clocks.py --weights weights | diff -u results/clocks/summary.json -
python render_clocks.py
git diff --exit-code -- results/clocks
python -m unittest -v
```

[실행 기록](results/clocks/manifest.json)은 체크포인트, 코드 및 결과의 해시와 환경을 담고 있다. [1차](results/clocks/turn1.jsonl), [2차](results/clocks/turn2.jsonl), [3차](results/clocks/turn3.jsonl) 원자료에는 실제 입출력 토큰과 종료 사유가 있다. `old_span`과 `claim_span`은 각각 최초 답변과 속도·방향을 언급한 답변에서 남긴 구간이다. 0부터 세며 끝 번호는 제외한다. `prior_turns`는 1부터 세는 새 문답 번호다. `sampling_seed`는 차례마다 시작 시드에 100씩 더한 값이다.

실험을 수행한 AI가 영어 원문을 읽고 판정했다. 독립적인 전문가 심사는 거치지 않았다. 검증 코드는 자료의 연결과 인용문의 일치, 점수 집계를 확인한다. 다른 환경에서 출력이 달라지면 새 답변을 다시 채점해야 한다.
