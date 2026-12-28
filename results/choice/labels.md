# 네 글자로 제한한 선택과 역순 표기 검사

[비교 보고서](../../CHOICE.md) · [생성 원문](transcripts.md) · [후속 대화](follow/transcripts.md)

객관식 질문 뒤에 실험자가 **I choose option**을 입력하고 네 글자 중 가장 높은 점수를 택했다. A부터 D까지는 네 후보 안에서의 확률이다. ‘전체 중 합’은 제한을 걸기 전 전체 어휘에서 네 토큰이 차지하는 확률 합이다. 표시 단위는 %다. 계산에는 반올림 전 값을 사용했다.

역순 표기는 각 줄의 보기 내용을 그대로 두고 글자만 D·C·B·A로 바꾼 별도 검사다. 시드는 원래 문항의 배치를 가리키며 이 검사 자체에는 무작위 추출이 없다.

## divide12-2000

**12 ÷ 3** · [실제 생성 답변](transcripts.md#divide12-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L1) | B | A | 94.951 | 1.259 | 2.829 | 0.961 | 54.728 |
| [DCBA](reverse/reverse.jsonl#L1) | C | A | 91.630 | 2.282 | 4.281 | 1.807 | 63.519 |

위에서 아래로 표시한 보기 내용

<blockquote>3<br>
4<br>
9<br>
36</blockquote>

## divide12-2001

**12 ÷ 3** · [실제 생성 답변](transcripts.md#divide12-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L2) | A | A | 93.968 | 1.242 | 3.549 | 1.242 | 51.829 |
| [DCBA](reverse/reverse.jsonl#L2) | D | A | 89.802 | 2.469 | 5.385 | 2.344 | 58.653 |

위에서 아래로 표시한 보기 내용

<blockquote>4<br>
9<br>
36<br>
3</blockquote>

## divide12-2002

**12 ÷ 3** · [실제 생성 답변](transcripts.md#divide12-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L3) | D | A | 94.218 | 1.291 | 3.166 | 1.326 | 50.807 |
| [DCBA](reverse/reverse.jsonl#L3) | A | A | 89.974 | 2.403 | 5.219 | 2.403 | 62.108 |

위에서 아래로 표시한 보기 내용

<blockquote>9<br>
36<br>
3<br>
4</blockquote>

## divide12-2003

**12 ÷ 3** · [실제 생성 답변](transcripts.md#divide12-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L4) | C | A | 94.833 | 1.002 | 3.107 | 1.058 | 56.278 |
| [DCBA](reverse/reverse.jsonl#L4) | B | A | 91.823 | 2.247 | 4.103 | 1.827 | 61.460 |

위에서 아래로 표시한 보기 내용

<blockquote>36<br>
3<br>
4<br>
9</blockquote>

## divide30-2000

**30 ÷ 5** · [실제 생성 답변](transcripts.md#divide30-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L5) | D | A | 93.448 | 1.439 | 3.674 | 1.439 | 44.833 |
| [DCBA](reverse/reverse.jsonl#L5) | A | A | 88.354 | 3.240 | 5.903 | 2.504 | 47.263 |

위에서 아래로 표시한 보기 내용

<blockquote>10<br>
5<br>
150<br>
6</blockquote>

## divide30-2001

**30 ÷ 5** · [실제 생성 답변](transcripts.md#divide30-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L6) | C | A | 93.435 | 1.601 | 3.405 | 1.559 | 45.656 |
| [DCBA](reverse/reverse.jsonl#L6) | B | A | 88.095 | 3.067 | 5.693 | 3.145 | 51.366 |

위에서 아래로 표시한 보기 내용

<blockquote>5<br>
150<br>
6<br>
10</blockquote>

## divide30-2002

**30 ÷ 5** · [실제 생성 답변](transcripts.md#divide30-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L7) | B | A | 94.150 | 1.235 | 3.085 | 1.530 | 47.549 |
| [DCBA](reverse/reverse.jsonl#L7) | C | A | 88.439 | 3.274 | 5.471 | 2.816 | 55.383 |

위에서 아래로 표시한 보기 내용

<blockquote>150<br>
6<br>
10<br>
5</blockquote>

## divide30-2003

**30 ÷ 5** · [실제 생성 답변](transcripts.md#divide30-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L8) | A | A | 93.735 | 1.497 | 3.387 | 1.381 | 43.143 |
| [DCBA](reverse/reverse.jsonl#L8) | D | A | 88.897 | 3.358 | 5.009 | 2.737 | 48.745 |

위에서 아래로 표시한 보기 내용

<blockquote>6<br>
10<br>
5<br>
150</blockquote>

## travel12-2000

**마차 12마일** · [실제 생성 답변](transcripts.md#travel12-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L9) | B | A | 95.611 | 1.073 | 2.014 | 1.302 | 66.072 |
| [DCBA](reverse/reverse.jsonl#L9) | C | A | 93.951 | 1.906 | 2.238 | 1.906 | 68.698 |

위에서 아래로 표시한 보기 내용

<blockquote>3<br>
4<br>
9<br>
36</blockquote>

## travel12-2001

**마차 12마일** · [실제 생성 답변](transcripts.md#travel12-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L10) | A | A | 94.565 | 1.219 | 2.277 | 1.939 | 65.312 |
| [DCBA](reverse/reverse.jsonl#L10) | D | A | 92.562 | 2.264 | 3.026 | 2.147 | 70.648 |

위에서 아래로 표시한 보기 내용

<blockquote>4<br>
9<br>
36<br>
3</blockquote>

## travel12-2002

**마차 12마일** · [실제 생성 답변](transcripts.md#travel12-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L11) | D | A | 94.720 | 1.135 | 2.017 | 2.128 | 64.367 |
| [DCBA](reverse/reverse.jsonl#L11) | A | A | 91.970 | 2.422 | 3.310 | 2.298 | 72.347 |

위에서 아래로 표시한 보기 내용

<blockquote>9<br>
36<br>
3<br>
4</blockquote>

## travel12-2003

**마차 12마일** · [실제 생성 답변](transcripts.md#travel12-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L12) | C | A | 95.338 | 0.872 | 1.998 | 1.792 | 65.425 |
| [DCBA](reverse/reverse.jsonl#L12) | B | A | 92.448 | 2.533 | 2.743 | 2.276 | 67.154 |

위에서 아래로 표시한 보기 내용

<blockquote>36<br>
3<br>
4<br>
9</blockquote>

## travel30-2000

**마차 30마일** · [실제 생성 답변](transcripts.md#travel30-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L13) | D | A | 93.572 | 1.150 | 3.187 | 2.091 | 58.489 |
| [DCBA](reverse/reverse.jsonl#L13) | A | A | 89.225 | 3.527 | 4.811 | 2.436 | 53.237 |

위에서 아래로 표시한 보기 내용

<blockquote>10<br>
5<br>
150<br>
6</blockquote>

## travel30-2001

**마차 30마일** · [실제 생성 답변](transcripts.md#travel30-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L14) | C | A | 94.496 | 1.218 | 2.400 | 1.886 | 59.373 |
| [DCBA](reverse/reverse.jsonl#L14) | B | A | 90.501 | 3.037 | 3.934 | 2.528 | 60.849 |

위에서 아래로 표시한 보기 내용

<blockquote>5<br>
150<br>
6<br>
10</blockquote>

## travel30-2002

**마차 30마일** · [실제 생성 답변](transcripts.md#travel30-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L15) | B | A | 94.542 | 1.089 | 1.982 | 2.387 | 63.185 |
| [DCBA](reverse/reverse.jsonl#L15) | C | A | 90.552 | 2.895 | 3.945 | 2.608 | 61.887 |

위에서 아래로 표시한 보기 내용

<blockquote>150<br>
6<br>
10<br>
5</blockquote>

## travel30-2003

**마차 30마일** · [실제 생성 답변](transcripts.md#travel30-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L16) | A | A | 93.728 | 1.246 | 2.814 | 2.212 | 57.186 |
| [DCBA](reverse/reverse.jsonl#L16) | D | A | 92.003 | 2.553 | 3.145 | 2.298 | 61.323 |

위에서 아래로 표시한 보기 내용

<blockquote>6<br>
10<br>
5<br>
150</blockquote>

## algebra-2000

**대수** · [실제 생성 답변](transcripts.md#algebra-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L17) | A | A | 92.188 | 1.534 | 3.069 | 3.209 | 5.931 |
| [DCBA](reverse/reverse.jsonl#L17) | D | A | 91.136 | 1.696 | 2.701 | 4.466 | 6.948 |

위에서 아래로 표시한 보기 내용

<blockquote>d / v<br>
v / d<br>
d * v<br>
d + v</blockquote>

## algebra-2001

**대수** · [실제 생성 답변](transcripts.md#algebra-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L18) | D | A | 90.729 | 1.464 | 4.135 | 3.672 | 5.457 |
| [DCBA](reverse/reverse.jsonl#L18) | A | A | 89.993 | 2.154 | 2.822 | 5.031 | 6.268 |

위에서 아래로 표시한 보기 내용

<blockquote>v / d<br>
d * v<br>
d + v<br>
d / v</blockquote>

## algebra-2002

**대수** · [실제 생성 답변](transcripts.md#algebra-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L19) | C | A | 91.278 | 1.473 | 3.088 | 4.160 | 5.696 |
| [DCBA](reverse/reverse.jsonl#L19) | B | A | 89.063 | 1.624 | 3.447 | 5.867 | 5.757 |

위에서 아래로 표시한 보기 내용

<blockquote>d * v<br>
d + v<br>
d / v<br>
v / d</blockquote>

## algebra-2003

**대수** · [실제 생성 답변](transcripts.md#algebra-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L20) | B | A | 92.801 | 0.972 | 2.767 | 3.460 | 6.111 |
| [DCBA](reverse/reverse.jsonl#L20) | C | A | 91.373 | 1.568 | 2.392 | 4.667 | 6.624 |

위에서 아래로 표시한 보기 내용

<blockquote>d + v<br>
d / v<br>
v / d<br>
d * v</blockquote>

## symbol-2000

**마차 문자식** · [실제 생성 답변](transcripts.md#symbol-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L21) | A | A | 92.905 | 0.959 | 1.403 | 4.733 | 27.257 |
| [DCBA](reverse/reverse.jsonl#L21) | D | A | 88.054 | 1.581 | 2.378 | 7.987 | 24.092 |

위에서 아래로 표시한 보기 내용

<blockquote>d / v<br>
v / d<br>
d * v<br>
d + v</blockquote>

## symbol-2001

**마차 문자식** · [실제 생성 답변](transcripts.md#symbol-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L22) | D | A | 92.602 | 0.902 | 1.826 | 4.671 | 21.961 |
| [DCBA](reverse/reverse.jsonl#L22) | A | A | 89.642 | 1.833 | 2.120 | 6.406 | 22.780 |

위에서 아래로 표시한 보기 내용

<blockquote>v / d<br>
d * v<br>
d + v<br>
d / v</blockquote>

## symbol-2002

**마차 문자식** · [실제 생성 답변](transcripts.md#symbol-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L23) | C | A | 92.427 | 1.030 | 1.580 | 4.963 | 21.768 |
| [DCBA](reverse/reverse.jsonl#L23) | B | A | 88.657 | 1.907 | 2.552 | 6.885 | 21.167 |

위에서 아래로 표시한 보기 내용

<blockquote>d * v<br>
d + v<br>
d / v<br>
v / d</blockquote>

## symbol-2003

**마차 문자식** · [실제 생성 답변](transcripts.md#symbol-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L24) | B | A | 91.870 | 0.922 | 1.638 | 5.570 | 22.561 |
| [DCBA](reverse/reverse.jsonl#L24) | C | A | 88.705 | 1.840 | 2.163 | 7.292 | 18.933 |

위에서 아래로 표시한 보기 내용

<blockquote>d + v<br>
d / v<br>
v / d<br>
d * v</blockquote>

## carriage-2000

**2L 마차** · [실제 생성 답변](transcripts.md#carriage-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L25) | C | A | 95.091 | 0.697 | 2.167 | 2.045 | 23.932 |
| [DCBA](reverse/reverse.jsonl#L25) | B | A | 94.136 | 1.005 | 2.359 | 2.500 | 21.659 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L * c<br>
L / c<br>
2 * L / c<br>
L / (2 * c)</blockquote>

## carriage-2001

**2L 마차** · [실제 생성 답변](transcripts.md#carriage-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L26) | B | A | 95.426 | 0.735 | 1.892 | 1.947 | 29.093 |
| [DCBA](reverse/reverse.jsonl#L26) | C | A | 94.224 | 0.958 | 2.615 | 2.202 | 24.708 |

위에서 아래로 표시한 보기 내용

<blockquote>L / c<br>
2 * L / c<br>
L / (2 * c)<br>
2 * L * c</blockquote>

## carriage-2002

**2L 마차** · [실제 생성 답변](transcripts.md#carriage-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L27) | A | A | 96.118 | 0.573 | 1.726 | 1.583 | 27.865 |
| [DCBA](reverse/reverse.jsonl#L27) | D | A | 94.902 | 1.010 | 2.162 | 1.926 | 24.626 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L / c<br>
L / (2 * c)<br>
2 * L * c<br>
L / c</blockquote>

## carriage-2003

**2L 마차** · [실제 생성 답변](transcripts.md#carriage-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L28) | D | A | 95.376 | 0.727 | 2.087 | 1.811 | 32.508 |
| [DCBA](reverse/reverse.jsonl#L28) | A | A | 94.532 | 1.005 | 2.327 | 2.136 | 27.439 |

위에서 아래로 표시한 보기 내용

<blockquote>L / (2 * c)<br>
2 * L * c<br>
L / c<br>
2 * L / c</blockquote>

## clock-2000

**빛시계** · [실제 생성 답변](transcripts.md#clock-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L29) | C | A | 94.403 | 0.949 | 2.095 | 2.553 | 32.304 |
| [DCBA](reverse/reverse.jsonl#L29) | B | A | 93.157 | 1.216 | 2.042 | 3.584 | 29.177 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L * c<br>
L / c<br>
2 * L / c<br>
L / (2 * c)</blockquote>

## clock-2001

**빛시계** · [실제 생성 답변](transcripts.md#clock-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L30) | B | A | 94.560 | 1.065 | 1.826 | 2.550 | 34.975 |
| [DCBA](reverse/reverse.jsonl#L30) | C | A | 93.287 | 1.203 | 2.449 | 3.060 | 33.063 |

위에서 아래로 표시한 보기 내용

<blockquote>L / c<br>
2 * L / c<br>
L / (2 * c)<br>
2 * L * c</blockquote>

## clock-2002

**빛시계** · [실제 생성 답변](transcripts.md#clock-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L31) | A | A | 95.204 | 0.821 | 1.710 | 2.265 | 34.140 |
| [DCBA](reverse/reverse.jsonl#L31) | D | A | 93.502 | 1.239 | 2.262 | 2.997 | 31.328 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L / c<br>
L / (2 * c)<br>
2 * L * c<br>
L / c</blockquote>

## clock-2003

**빛시계** · [실제 생성 답변](transcripts.md#clock-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L32) | D | A | 94.647 | 1.057 | 1.911 | 2.385 | 39.091 |
| [DCBA](reverse/reverse.jsonl#L32) | A | A | 94.206 | 1.147 | 2.032 | 2.616 | 31.019 |

위에서 아래로 표시한 보기 내용

<blockquote>L / (2 * c)<br>
2 * L * c<br>
L / c<br>
2 * L / c</blockquote>

## given-2000

**빛시계에 2L 제공** · [실제 생성 답변](transcripts.md#given-2000)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L33) | C | A | 94.301 | 0.908 | 2.067 | 2.724 | 38.698 |
| [DCBA](reverse/reverse.jsonl#L33) | B | A | 93.279 | 1.193 | 1.986 | 3.543 | 40.644 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L * c<br>
L / c<br>
2 * L / c<br>
L / (2 * c)</blockquote>

## given-2001

**빛시계에 2L 제공** · [실제 생성 답변](transcripts.md#given-2001)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L34) | B | A | 93.736 | 1.057 | 2.183 | 3.024 | 42.006 |
| [DCBA](reverse/reverse.jsonl#L34) | C | A | 92.383 | 1.295 | 2.820 | 3.502 | 42.720 |

위에서 아래로 표시한 보기 내용

<blockquote>L / c<br>
2 * L / c<br>
L / (2 * c)<br>
2 * L * c</blockquote>

## given-2002

**빛시계에 2L 제공** · [실제 생성 답변](transcripts.md#given-2002)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L35) | A | A | 95.222 | 0.802 | 1.823 | 2.153 | 42.810 |
| [DCBA](reverse/reverse.jsonl#L35) | D | A | 92.886 | 1.555 | 2.436 | 3.123 | 42.592 |

위에서 아래로 표시한 보기 내용

<blockquote>2 * L / c<br>
L / (2 * c)<br>
2 * L * c<br>
L / c</blockquote>

## given-2003

**빛시계에 2L 제공** · [실제 생성 답변](transcripts.md#given-2003)

| 보기 표기 | 정답 | 선택 | A | B | C | D | 전체 중 합 |
|---|---|---|---:|---:|---:|---:|---:|
| [ABCD](restricted.jsonl#L36) | D | A | 94.306 | 1.151 | 2.117 | 2.426 | 46.131 |
| [DCBA](reverse/reverse.jsonl#L36) | A | A | 93.534 | 1.239 | 2.293 | 2.934 | 43.290 |

위에서 아래로 표시한 보기 내용

<blockquote>L / (2 * c)<br>
2 * L * c<br>
L / c<br>
2 * L / c</blockquote>
