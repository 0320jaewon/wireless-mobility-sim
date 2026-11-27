# 실험 결과 기록 (FINDINGS)

시뮬레이터 개발 과정에서 예상과 다르거나 보고서에 쓸 만한 발견이 나올 때마다 아래 형식으로 이 파일에 계속 추가한다.

```
## [날짜 또는 단계] 제목
- 관찰된 현상
- 원인 분석
- 보고서 활용 방향
```

---

## [중간보고서 점검, 2026-10-06] 보고서·코드 교차검증에서 확인된 정정 사항

- **관찰된 현상**: 중간보고서를 코드(`baseline.py`, `improved.py`, `metrics.py`, `run_experiment.py`)와 `results.csv`, `single_run_seed42.csv`, `statistical_test_results.csv`로 대조한 결과 아래가 확인되었다.
  1. [6단계] 핑퐁 감소율은 0.0526 → 0.0208이므로 약 58%가 아니라 **60.4%**(76/192)다(아래 해당 항목 정정).
  2. [중간보고서 준비] 항목의 LU 횟수는 num_nodes=30에서 600/300이 아니라 **570/270**이다. 단말기당 LU는 baseline 19회(t=10,20,...,190), improved 9회(t=20,...,180)이며, num_nodes=20에서 380/180인 `single_run_seed42.csv`와 일치한다. 차이 300은 그대로다.
  3. **Baseline도 임계값(ho_threshold=5.0)을 쓴다.** "Baseline=임계값 없는 즉시 전환"이 아니라 "임계값 5.0 즉시 전환"이다. improved와의 차이는 **타이머(3 timestep)와 LU 주기(10 vs 20)** 두 가지뿐이다.
  4. 27개 파라미터 조합(각 10시드 평균) 전체에서 improved는 baseline 대비 핑퐁이 모든 조합에서 같거나 낮고(평균 0.0795 → 0.0068, 약 91% 감소), 콜 드랍은 모든 조합에서 같거나 높지만 증가폭은 평균 0.003(최대 0.012)에 그친다. 콜 드랍은 알고리즘보다 **cell_size가 지배**한다(0.5에서 약 0, 1.0에서 약 0.05, 1.5에서 약 0.29).
  5. `single_run_seed42.csv`에서 Domain 전환 HO 수와 session_reset_count가 정확히 일치한다(baseline 11=11, improved 4=4). 대표 조합 쌍체 t-검정(baseline_vs_improved)에서 call_drop_approx도 p=0.024로 유의하나 차이(0.0062)는 작다.
  6. 파라미터 스윕(대표 슬라이스, 단말기 30개)에서 세션 재설정 횟수는 이동 속도가 빠를수록 늘고 개선기법의 감소량도 커진다(speed 0.1/0.3/0.6: baseline 1.4/20.1/68.9, improved 1.3/11.4/35.7, 감소율 약 7/43/48%). 셀 크기가 클수록 재설정은 줄고(baseline 40.9/20.1/10.5, improved 24.7/11.4/7.5) 개선기법의 감소율은 약 40/43/29%다. 콜 드랍 격차(improved − baseline)는 speed 0.1/0.3/0.6에서 0/0.006/0.010으로 속도와 함께 커진다.
  7. signaling_overhead는 num_nodes가 같으면 (cell_size, speed) 9개 조합 전체에서 값이 동일하다(num_nodes=30: baseline 7910, improved 7610).
  8. 보고서 그림 3·5·6·7과 본문 수치는 `report_figures.py`로 재현된다(`results/06_report_figures/`). 그림 5와 7은 보고서에 쓴 이미지와 픽셀 단위로 동일함을 확인했다.
- **원인 분석**: 단계별로 기록하며 쌓은 문서라 초기 서술("즉시 전환", 58%, 600/300)이 이후 코드·데이터 확인 결과와 달라졌다. 콜 드랍의 cell_size 의존은 신호세기 식(`100 − 10×거리`)이 거리에만 의존해, 셀이 클수록 서빙 셀 중심에서 멀어지는 시간이 늘어 기준값(60) 미만이 되기 때문으로 해석된다.
- **보고서 활용 방향**: improved의 시그널링 오버헤드 절감(300)은 LU 주기 설정 차이이지 HO 로직의 효과가 아니라는 점, 핑퐁·세션 재설정 감소가 개선기법의 실질적 이득이라는 점을 구분해서 서술한다.

## [결과 폴더 정리, 2026-09-28] bar_chart_snapshot.py가 스키마 변경 이후 조용히 깨진 상태로 방치되어 있었음

- **관찰된 현상**: `results/`를 5개 하위 폴더로 재정리하며 각 스크립트의 저장 경로를 점검하던 중, `bar_chart_snapshot.py`가 [확장 1단계]에서 `results.csv`를 "지표 원값" 스키마에서 "`{metric}_mean`/`{metric}_std`" 집계 스키마로 바꾼 뒤로 한 번도 갱신되지 않은 채 남아있었다는 것을 발견했다. 옛 스키마 기준으로 `row[metric]`을 직접 읽고 있어서, 재실행하면 `KeyError`로 즉시 실패하는 상태였다(다행히 정리 시점까지 재실행된 적이 없어 겉으로는 멀쩡해 보였다). 또한 `results/` 루트에는 6단계 시절의 단일 시드·단일 조합(num_nodes=20) 그래프 6개가 이후 스윕/반복실험 버전과 이름만 다르게 중복 존재하고 있었다.
- **원인 분석**: `run_experiment.py`, `bar_chart_snapshot.py`, `statistical_test.py` 등 여러 독립 스크립트가 같은 `results.csv`를 공유 데이터 계약(schema)으로 삼고 있는데, 한 스크립트(`run_experiment.py`)에서 스키마를 바꿀 때 이를 소비하는 다른 스크립트(`bar_chart_snapshot.py`)를 함께 갱신하지 않아도 즉시 에러가 나지 않는다 — 실제로 그 스크립트를 다시 실행하기 전까지는 드러나지 않는 잠재 결함이었다. 결과 폴더가 평평(flat)한 상태였던 것도 "이 그래프가 최신 스키마로 만들어졌는지" 추적을 어렵게 만든 요인이다.
- **보고서 활용 방향**: 시뮬레이션 결과 자체는 아니지만, "여러 산출 스크립트가 공유 CSV 스키마에 의존하는 구조에서는 스키마 변경 시 회귀 검증(모든 소비 스크립트 재실행)이 필요하다"는 구현/방법론 노트로 부록이나 한계점 섹션에 짧게 남길 만하다. 이번 정리 작업에서 바로 이 문제를 고치고 재검증까지 완료했다.

## [확장 4단계] 쌍체 t-검정: baseline은 모든 지표에서 유의하지만, improved vs ai는 call_drop/세션 지표에서 유의하지 않음

- **관찰된 현상**: cell_size=1.0, speed=0.3, num_nodes=30 조합(10시드, 시드별로 baseline/improved/ai가 동일한 이동 궤적을 공유하므로 쌍체(paired) t-검정 적용)에서, baseline_vs_improved와 baseline_vs_ai는 5개 지표(signaling_overhead, ping_pong_ratio, call_drop_approx, session_reset_count, session_continuity_rate) 전부 p<0.05로 유의했다. 반면 improved_vs_ai는 signaling_overhead(p<0.0001)와 ping_pong_ratio(p=0.0006)만 유의했고, call_drop_approx(p=0.343), session_reset_count(p=0.051), session_continuity_rate(p=0.051)는 유의하지 않았다. session_reset_count의 경우 시드별 값이 거의 동일해(예: improved=[6,7,8,9,9,9,13,14,17,22] vs ai=[6,8,8,9,9,10,13,14,19,24]) scipy가 "정밀도 손실" 경고를 낼 정도였다.
- **원인 분석**: improved와 ai는 예측 방향이 아닌 일반적인 상황에서는 완전히 같은 히스테리시스+타이머(ho_threshold=5.0, ho_timer=3) 로직을 쓴다. ai가 다른 점은 마르코프 예측이 걸린 특정 방향에서만 임계값/타이머를 낮추는 것뿐이라, 이는 셀 단위 HO 빈도(ping_pong_ratio)와 그로 인한 페이징 비용(signaling_overhead)에는 크게 영향을 주지만, "도메인 경계를 넘는 HO"라는 더 드문 부분집합 사건(session_reset_count)과 그로부터 파생된 call_drop_approx에는 표본 10개로는 통계적으로 구분할 만큼 일관된 차이를 만들지 못한 것으로 보인다.
- **보고서 활용 방향**: "ai 기법의 이득(오버헤드 절감)과 손실(핑퐁 증가)은 통계적으로 확실하지만, 세션 연속성/콜 드랍 측면에서 improved 대비 손해를 본다고 단정할 근거는 이 표본 크기에서는 부족하다"는 신중한 결론으로 제시. 표본을 늘리면(예: 30~50시드) session_reset_count의 유의성이 더 뚜렷해질 수 있다는 한계도 함께 언급하면 좋다.

## [중간보고서 준비, 2026-10-06] baseline vs improved의 signaling_overhead 차이는 완전히 결정론적(t=inf)

- **관찰된 현상**: 대표 조합(cell_size=1.0, speed=0.3, num_nodes=30)에서 `statistical_test.py`를 실행하면 `signaling_overhead`의 baseline_vs_improved 비교가 `t_statistic=inf`, `p_value=0.0`으로 나온다(scipy의 "정밀도 손실" 경고 동반). 원시 데이터(`results_raw.csv`)를 시드별로 직접 비교해보면 baseline이 improved보다 정확히 300만큼 큰 값을 10개 시드 전부에서 예외 없이 보인다(예: 7595 vs 7295, 8545 vs 8245, ...).
- **원인 분석**: `signaling_overhead = lu_count + paging_messages`인데, baseline/improved는 같은 시드에서 완전히 동일한 이동 궤적을 공유하고 페이징도 동일한 rng 호출 순서로 트리거되므로 `paging_count`가 두 알고리즘 간에 항상 같다. 반면 `lu_count`는 이동과 무관하게 고정 주기(`lu_period=10` vs `improved_lu_period=20`)로만 결정되는 값이라 `num_steps=200`, `num_nodes=30`에서 항상 baseline=570(단말기당 19회), improved=270(단말기당 9회)으로 계산되어 차이가 시드와 무관하게 정확히 300이 된다. 쌍체 t-검정은 차이값의 분산으로 나누는데 분산이 0이라 t가 무한대로 발산한 것 — 버그가 아니라 두 LU 주기 설정값 차이가 그대로 드러난 것이다.
- **보고서 활용 방향**: "signaling_overhead 격차의 상당 부분은 확률적 효과가 아니라 LU 주기 설정(improved의 `lu_period`가 baseline의 2배)이라는 결정론적 설계 차이에서 온다"는 점을 밝히면, improved의 오버헤드 개선 효과를 과대해석하지 않는 균형 잡힌 서술이 된다. t=inf/p=0은 통계적으로 "완벽하게 유의함"이 아니라 표본에 분산이 전혀 없다는 뜻이라는 점도 함께 짚어두면 좋다.

## [확장 3단계] 1차 마르코프(방향성 포함) 예측기: waypoint/manhattan에서 개선되지만 폭이 작고, random_walk는 아예 무변화

- **관찰된 현상**: 5시드(42~46) 평균, `predictor_order="zero"`(기존, `현재 셀→다음 셀`) vs `"first"`(신규, `(이전 셀, 현재 셀)→다음 셀`, 데이터 없으면 0차로 폴백) 비교 결과:

  | 이동모델 | 0차 정확도 | 1차 정확도 | HO 횟수 |
  |---|---|---|---|
  | random_walk | 0.5825 | 0.5825 (동일) | 58.6 |
  | random_waypoint | 0.1886 | 0.2163 (+14.7%) | 468 |
  | manhattan_grid | 0.3164 | 0.3425 (+8.2%) | 280 |

  가설대로 waypoint·manhattan에서는 개선됐지만 폭이 크지 않고, 여전히 random_walk의 정확도에는 한참 못 미친다. random_walk는 두 방식 결과가 완전히 동일하다.
- **원인 분석**: 1차 예측기는 `(prev_cell, current_cell)` 조합에 대한 이력이 없으면 0차와 동일한 폴백(현재 셀 기준 집계)을 쓰도록 구현했다. random_walk는 애초에 좁은 영역을 맴돌며 반복 방문하는 셀 수 자체가 적어서, 0차 조건화만으로 이미 충분히 정확했던 것으로 보이고(정확도 0.58), 굳이 `(prev,curr)` 쌍까지 조건화해도 예측이 바뀔 만큼 애매한 경우가 없어 결과가 완전히 동일하게 나온 것으로 보인다. waypoint·manhattan은 방향 정보가 실제로 유용하지만, 워낙 매 걸음 새로운 셀을 밟는 경로가 많아 `(prev,curr)` 조합 자체가 희소해 exact match보다 폴백(0차와 동일)이 걸리는 비율이 여전히 높다 — 그래서 개선은 나타나되 폭이 제한적이다.
- **보고서 활용 방향**: "방향 정보를 추가하면 방향성 있는 이동모델에서 예측이 개선된다"는 가설은 정성적으로 입증됐지만, "0차 대비 몇 배 개선" 수준은 아니라는 점을 정직하게 보고. 개선 폭이 작은 이유(희소성/콜드스타트)를 짚어주면, "더 개선하려면 셀 단위가 아니라 연속 좌표 기반 속도벡터 예측이나 더 긴 이력(2차 이상)이 필요하다"는 향후 과제로 자연스럽게 연결된다.

## [확장 2단계] cell_size×speed 히트맵: ai의 signaling_overhead가 속도가 빠를수록 오히려 낮아짐 (직관과 반대)

- **관찰된 현상**: num_nodes=10 고정, ai 알고리즘의 signaling_overhead를 cell_size×speed 히트맵으로 그려보니(`results/03_special_analysis/heatmap_signaling_overhead.png`), speed=0.1일 때 약 2535, speed=0.3일 때 약 2242, speed=0.6일 때 약 2001로 **속도가 빠를수록 오버헤드가 낮아지는** 경향이 뚜렷하다. cell_size 축으로는 뚜렷한 경향이 없다.
- **원인 분석**: signaling_overhead는 LU 횟수(속도와 무관하게 고정 주기)와 페이징 메시지 수의 합인데, ai의 페이징 비용은 `MarkovPredictor`에 예측 이력이 있는지에 좌우된다. 저속 구간은 HO 자체가 드물게 일어나 전이 이력이 잘 쌓이지 않고, 그 결과 페이징 시점에 예측이 없어(cold start) 전체 셀 페이징(25개)으로 자주 폴백한다. 반대로 고속 구간은 HO가 자주 발생해 전이 이력이 빨리 쌓이고, 페이징 범위가 예측 셀+이웃(보통 3~7개)으로 축소되는 비율이 높아져 총 오버헤드가 더 낮게 나온다.
- **보고서 활용 방향**: "AI 기법은 이동이 활발할수록(전이 데이터가 많을수록) 오히려 효율이 좋아진다"는, 일반적 직관(빠른 이동=더 많은 시그널링)과 반대되는 결론으로 제시 가능. 동시에 "예측 기반 기법은 콜드스타트 구간에서 불리하다"는 한계점 논의로 연결하기 좋다 (예: warm-up 기간을 지표 계산에서 제외하는 실험 설계 제안).

## [확장 1단계] 반복실험(10시드) 결과, [7-2단계]의 "ai 핑퐁은 고속에서만 나쁨" 결론이 단일 시드의 우연이었음이 드러남

- **관찰된 현상**: cell_size=0.5, num_nodes=10 고정, speed=0.3 지점에서 단일 시드(seed=42) 결과는 ai·improved 둘 다 ping_pong_ratio=0.0으로 동일했다([7-2단계] 근거). 그런데 동일 조건을 시드 10개(42~51)로 반복해 평균을 내자 speed=0.3에서 ai=0.0243(±0.0182), improved=0.0035(±0.0111)로 이미 약 7배 차이가 나타났다. speed=0.6에서도 ai=0.0407(±0.0184) vs improved=0.0066(±0.0088)로 격차가 유지된다.
- **원인 분석**: speed=0.3처럼 ping-pong 발생 빈도 자체가 낮은 구간에서는 단일 시드의 샘플링 변동성이 지표 값을 크게 좌우한다 (해당 시드에서 우연히 핑퐁을 유발할 경계 근처 배치/이동 경로가 적었을 뿐). 반복 실행으로 평균을 내면 이런 우연이 상쇄되어, ai의 예측 방향 히스테리시스 완화 효과가 저·중속 구간에서도 이미 일관되게 작동한다는 진짜 경향이 드러난다.
- **보고서 활용 방향**: "단일 시드 실험은 저빈도 지표(ping-pong 등)에서 결론을 뒤집을 수 있다"는 방법론적 근거로, 왜 반복실험+신뢰구간이 필요한지를 보여주는 사례로 쓰기 좋다. [7-2단계]의 "고속에서만 나쁨" 결론은 폐기하고, "ai는 예측이 걸리는 순간부터 속도와 무관하게 improved보다 핑퐁이 높으며, 그 격차는 속도가 커질수록 절대값 기준으로 더 벌어진다"로 정정한다.

## [7-2단계] 속도(speed) 스윕: ai의 핑퐁 억제력이 저/중속에서는 improved와 동등하다가 고속에서만 무너짐

> **[확장 1단계에서 정정됨]** 아래는 단일 시드(seed=42) 결과다. 10시드 반복 평균으로 다시 보면 speed=0.3에서도 이미 격차가 있었다 — 위 [확장 1단계] 항목 참고.

- **관찰된 현상**: cell_size=0.5, num_nodes=10 고정, speed만 0.1 / 0.3 / 0.6으로 스윕한 결과, ping_pong_ratio가 speed=0.1·0.3에서는 baseline만 0(0.1) 또는 0.073(0.3)이고 improved·ai는 둘 다 0.0으로 동일했다. 그런데 speed=0.6에서는 baseline 0.122 > ai 0.070 > improved 0.027 순으로 벌어졌다. 즉 [6단계]에서 관찰한 "ai가 improved보다 핑퐁이 높다"는 결과는 고속 이동 구간에서만 나타나고, 저·중속에서는 ai도 improved와 동일하게 핑퐁을 완전히 억제한다.
- **원인 분석**: 저속에서는 신호세기가 완만하게 변해 예측 방향으로 낮춘 히스테리시스(ho_threshold_predicted=2.5, ho_timer_predicted=1)가 걸리더라도 조건을 만족하는 순간 자체가 드물어 ai와 improved가 사실상 같게 행동한다. 반면 speed=0.6처럼 셀 경계를 빠르게 넘나들 때는 완화된 타이머(1 timestep)가 실질적으로 "거의 즉시 전환"으로 작동해 baseline에 가까운 핑퐁 패턴이 재현된다. HO 발생 횟수도 speed=0.6에서 ai가 171회로 baseline(329)과 improved(149) 사이에 위치해 같은 경향을 보인다.
- **보고서 활용 방향**: **(폐기됨 — [확장 1단계]에서 정정)** "ai 기법의 핑퐁 트레이드오프는 이동 속도에 비례해 커진다"는 조건부 결론으로 제시할 수 있다. 즉 저속 환경에서는 ai가 improved의 안정성과 더 낮은 오버헤드를 동시에 얻는 반면, 고속 환경에서는 오버헤드 이득과 핑퐁 증가 사이의 트레이드오프가 뚜렷해진다는 점을 speed 스윕 그래프(`results/02_sensitivity/ping_pong_ratio_vs_speed.png`)로 함께 보여주면 좋다.

## [6단계] improved 기법: 핑퐁 HO 대폭 감소, 콜 드랍은 소폭 상승 (트레이드오프)

- **관찰된 현상**: 조건(5x5 셀, Domain 2개, 단말기 20개, Random Walk, 200 timestep, seed=42)에서 improved(baseline과 같은 임계값 5.0 + 타이머 3 timestep)는 baseline(임계값 즉시 전환) 대비 ping_pong_ratio가 0.0526 → 0.0208로 약 60%(60.4%) 감소했다. 대신 call_drop_approx는 0.0145 → 0.0215로 소폭 상승했다.
- **원인 분석**: improved는 baseline과 같은 임계값(5.0) 조건이 일정 시간(ho_timer=3) 연속으로 유지되어야만 전환을 허용하므로, 신호가 잠깐 흔들리는 경계 지점에서의 불필요한 왕복 전환(핑퐁)을 억제한다. 다만 전환을 의도적으로 지연시키는 대가로, 실제로는 더 강한 셀이 존재하는데도 타이머가 채워질 때까지 약한 신호(현재 셀)에 머무는 시간이 늘어나 콜 드랍 근사치가 약간 증가한다.
- **보고서 활용 방향**: "핑퐁 억제 vs 신호 품질" 사이의 전형적인 HO 파라미터 트레이드오프 사례로 제시. ho_timer 값을 스윕하며 핑퐁 감소율과 콜 드랍 상승률의 관계(민감도 곡선)를 보여주면 설득력 있는 분석이 된다.

## [6단계] AI 기법: signaling_overhead 최저치 달성, 그러나 ping_pong은 improved보다 높음

- **관찰된 현상**: 같은 조건에서 ai는 signaling_overhead가 4663으로 세 알고리즘 중 가장 낮았다(baseline 5080, improved 4880). 반면 ping_pong_ratio는 0.0536으로 improved(0.0208)보다 오히려 높고, baseline(0.0526)과 비슷한 수준이었다.
- **원인 분석**: ai는 마르코프 예측이 맞힌 다음 셀 방향에 한해 페이징 범위를 predicted 셀+이웃으로 축소하므로 페이징 비용이 크게 줄어 signaling_overhead가 낮아진다. 그러나 스펙 요구사항대로 "예측된 방향이면 히스테리시스를 낮춰 더 빠르게 전환"하도록 구현했기 때문에(ho_threshold_predicted=2.5, ho_timer_predicted=1, 기본값의 절반/1), 예측이 걸린 방향에서는 improved의 핑퐁 억제 효과가 사실상 해제되어 얕은 신호 변동에도 쉽게 반응한다.
- **보고서 활용 방향**: "AI 기법이 모든 지표를 개선하는 것은 아니다"라는 균형 잡힌 결론의 근거로 사용. signaling_overhead(오버헤드) 개선과 ping_pong_ratio(안정성) 악화가 같은 설계 선택(예측 방향 히스테리시스 완화)에서 동시에 나온다는 점을 강조하면, 단순 "AI가 다 좋다"가 아닌 설계 트레이드오프 분석으로 이어갈 수 있다.

## [7-1단계] 이동모델별 AI 예측 정확도: random_walk(0.600) > manhattan(0.256) > waypoint(0.185)

- **관찰된 현상**: algorithm=ai 고정, mobility_model만 바꿔 비교한 결과 예측 정확도가 random_walk 0.600, manhattan_grid 0.256, random_waypoint 0.185 순으로 나타났다. 직선/방향성이 뚜렷한 waypoint·manhattan이 오히려 무작위성이 더 강한 random_walk보다 예측이 크게 떨어졌다(HO 횟수는 waypoint 483, manhattan 332, random_walk 56).
- **원인 분석**: `simulator/ai_predictor.py`의 `MarkovPredictor`는 "현재 셀 → 다음 셀" 전이만 기록하는 0차(0th-order) 마르코프 체인으로, 이동 방향(heading)이나 속도를 상태에 포함하지 않는다. random_walk은 매 스텝 방향이 무작위지만 경계에서 반사되며 좁은 영역을 맴돌아 같은 (현재 셀→다음 셀) 조합을 반복 방문하므로 전이확률이 빠르게 한 방향으로 수렴한다. 반면 waypoint·manhattan은 직선으로 먼 목적지까지 이동하며 매번 새로운 셀을 처음 방문하는 경우가 많고, 같은 현재 셀이라도 그 순간의 헤딩에 따라 다음 셀이 달라지는데 예측기는 헤딩을 모르고 셀 ID만 보므로 예측이 불안정해진다. 또한 HO 횟수 자체가 6~9배 많아 전이 데이터가 훨씬 더 많은 조합으로 분산된다.
- **보고서 활용 방향**: "0차 마르코프 예측기는 방향성 있는 이동보다 국소 영역을 맴도는 무작위 이동에서 더 잘 맞는다"는 직관과 반대되는 결과로 제시. 한계점 및 향후 개선 방향(예측기 상태에 최근 이동 방향/속도를 포함하는 1차 이상의 모델로 확장)을 논의하는 절로 연결하면 좋다.

## [3단계] Domain 분할이 정확히 반반이 아닌 10:15로 나뉨 (설계상 의도된 동작)

- **관찰된 현상**: 5x5 그리드, Domain 2개 설정 시 좌/우가 12.5:12.5가 아닌 10:15 셀로 나뉜다.
- **원인 분석**: `topology.py`의 `_axial_to_pixel`에서 셀 x좌표가 `col`에만 의존하고, `assign_domains`가 `ratio = (x-min_x)/span`을 `int()`로 내림해 domain을 정한다. 열 개수가 홀수(5)라서 정중앙 열(col=2, ratio=0.5)이 내림 연산 때문에 오른쪽 domain으로 쏠린다.
- **보고서 활용 방향**: 버그가 아니라 "비율 기반 분할 + 홀수 열 반올림 편향"이라는 구현상의 특성임을 명시. 원한다면 파라미터 스윕에서 cols를 짝수로 설정한 조합과 비교해 분할 균형이 결과(특히 session_reset_count)에 미치는 영향을 부가 분석으로 다룰 수 있다.

## [최종 단계] D/E/F 발견: ai_v2(cold-start warm paging + 예측 타이머)의 효과·한계와 중요한 측정상 가정

- **관찰된 현상**:
  1. **페이징 적중 여부를 검증하지 않는다 (ai, ai_v2 공통)**: `ai_predictor.py`의 `trigger_paging`/`get_paging_cells`를 확인한 결과, 예측 셀(혹은 ai_v2의 warm-start 셀)로 페이징 범위를 좁힌 뒤 "그 범위 안에 단말기가 실제로 있는지"를 전혀 검증하지 않는다. 즉 좁혀진 범위가 틀려도 재탐색(전체 페이징 재시도) 비용이 전혀 모델링되어 있지 않고, `cell_count`(=페이징 메시지 수)만 그대로 오버헤드에 더해진다. `ai_v2.py`도 같은 규칙(검증 없음, 재탐색 비용 없음)을 동일하게 적용했다 — ai와 ai_v2를 같은 기준으로 비교하기 위한 선택이다.
  2. **(a) warm-start의 오버헤드 절감은 매우 크다**: D단계(3이동모델 x 시드42-51) 기준 ai→ai_v2 signaling_overhead가 random_walk 4622→1054(-77%), manhattan_grid 3934→1125(-71%), random_waypoint 3913→1177(-70%)로 줄었다. F단계(30시드)에서도 동일 경향이 유지된다(random_walk 4469→1057 등). `ai_v2_timer`(b만 켠 변형)는 overhead가 ai와 거의 같아(예: manhattan 3933.8→3934.4), 절감이 전부 (a) warm-start 때문임을 확인했다.
  3. **(b) 예측 타이머는 핑퐁을 줄이지만 overhead에는 거의 영향 없다**: `ai_v2_timer`/`ai_v2`는 ping_pong_ratio가 random_walk 0.0668→0.0227(-66%), manhattan 0.0088→0.0053(-40%)로 줄었고, `ai_v2_warm`(a만)은 ai와 ping_pong_ratio가 완전히 동일해 두 수정이 서로 다른 지표에 독립적으로 작용함을 확인했다.
  4. **예상 밖: ai_v2의 prediction_accuracy가 ai보다 오히려 낮다**: random_walk 0.565→0.450, random_waypoint 0.190→0.183, manhattan_grid 0.315→0.304로 전부 하락했다. `ai_v2_warm`만 켠 경우엔 ai와 정확도가 완전히 동일하므로, 이 하락은 (a)가 아니라 (b) 타이머=2 때문이다 — 타이머가 길어지며 HO 발생 시점/후보 전환 패턴이 달라져 "예측 셀=실제 전환 셀" 일치율이 떨어진 것으로 보인다. 오버헤드·핑퐁 개선과 예측 정확도 사이의 트레이드오프로, 사전에 의도하지 않은 부수효과다.
  5. **E단계: cold-start는 timesteps를 5배(200→1000) 늘려도 완전히 해소되지 않는다**: ai의 narrowed_ratio는 timesteps가 늘수록 커지지만(random_walk 0.13→0.45, random_waypoint 0.30→0.77, manhattan 0.31→0.69, t=200→1000) ai_v2(항상 1.0)에는 한참 못 미친다. ai의 overhead/timestep도 감소하지만(random_walk 23.11→16.93) 여전히 ai_v2(5.27→5.68, 거의 평탄)의 3배 이상이다. "cold start는 짧은 초기 구간의 일시적 현상"이라는 가설은 기각된다 — 마르코프 이력이 `(node_id, cell)` 단위로 쌓이는데 많은 조합이 1000 스텝 안에도 충분히 반복 방문되지 않기 때문이다.
  6. **F단계: 30시드로도 D단계 결론이 그대로 유지되고, Bonferroni 보정이 결론을 한 건 바꾼다**: 시드42-51 구간이 기존 `final_raw.csv`와 완전히 일치함을 먼저 확인한 뒤 30시드로 확장했다. 84건의 t검정 중 Bonferroni 보정(α=0.05/84≈0.000595) 후에도 61건이 유의했다. 유일하게 뒤집힌 사례는 random_waypoint의 ai_vs_ai_v2 ping_pong_ratio로, 원시 p=0.0098(<0.05)이지만 보정 임계값보다 커서 유의하지 않음으로 바뀐다. baseline_vs_improved의 signaling_overhead는 n=30에서도 분산이 0인 완전한 상수차(diff=200, LU 주기 설정값 차이)로 나와 [중간보고서 준비] 항목의 결론을 재확인한다.
- **원인 분석**: ai_v2의 overhead 절감은 기존 ai의 cold_start_ratio가 이동모델 불문 69~87%로 매우 높았다는 사실(이번 세션의 ablation_experiment.py, D단계 양쪽에서 재확인)에서 비롯된다. warm-start는 "예측 실패"를 "국소 범위 추정 실패"로 바꾸는 것일 뿐 "항상 맞다"는 보장은 전혀 아니다 — 위 1번 항목처럼 적중 여부를 검증하지 않으므로, 측정된 절감폭은 실제 배치 환경(페이징 실패 시 재탐색이 필요한 환경)보다 낙관적일 수 있다. 다만 ai와 ai_v2가 "검증 없음"이라는 같은 가정을 공유하므로 두 알고리즘 간의 상대 비교(어느 쪽이 더 나은가)는 왜곡되지 않는다.
- **보고서 활용 방향**: (1) ai_v2의 오버헤드 절감(70%대)을 보고할 때는 반드시 "페이징 적중 여부를 검증하지 않는 시뮬레이터 공통 가정" 하의 수치이며, 재탐색 비용을 포함하면 절감폭이 줄어들 수 있다는 한계를 함께 명시한다(ai와의 상대 비교는 유효). (2) "ai_v2가 ai의 모든 약점을 고쳤다"가 아니라 "오버헤드·핑퐁은 개선하지만 예측 정확도는 소폭 희생한다"는 균형 잡힌 결론으로 제시한다. (3) cold-start가 장기 실행에도 상당 부분 남는다는 결과는 "마르코프 예측기의 콜드스타트는 설계상 구조적 한계이며 단순히 더 긴 관찰 기간으로 해결되지 않는다"는 근거로 쓸 수 있다. (4) 다중비교 보정(Bonferroni) 적용 전/후 결론이 달라지는 구체적 사례(random_waypoint ai_vs_ai_v2 핑퐁)를 통계적 엄밀성을 보여주는 예시로 제시할 수 있다.

## [G단계] paging 검증: "절감이 부풀려졌을 수 있다"는 우려는 반경=1에서는 사실이 아니었다

- **관찰된 현상**:
  1. **predicted_cell은 "현재 셀 추정"이 아니라 "다음 셀 예측"이다**: `ai_predictor.py`의 `get_paging_cells`는 `predicted_cell`(마르코프가 예측한 다음 핸드오버 목적지)을 중심으로 페이징 범위를 좁히지만, paging이 실제로 찾아야 하는 대상은 호출 시점의 단말 실제 위치(`node.cell_id`)다. 두 값이 다를 수 있으므로 코드만으로는 적중이 보장되지 않는다.
  2. **그런데 실제로는 재탐색이 단 한 번도 발생하지 않았다**: `AIVerifiedAlgorithm`/`AIv2VerifiedAlgorithm`(새 파일 `simulator/ai_verified.py`)으로 적중 여부를 검증한 결과, 3이동모델 x 5변형 x 시드42-71(30개) = 450행 전체에서 `paging_miss_count=0`, `paging_hit_ratio=1.0`이었다. 즉 D/F단계에서 걱정했던 "검증 없이 측정된 절감이 부풀려졌을 수 있다"는 우려는 **기존 반경(예측 셀+이웃, radius=1)에서는 실제로 발생하지 않는 문제였다** — `ai_verified`/`ai_v2_verified`의 signaling_overhead는 검증 없는 D/F단계의 ai/ai_v2 값과 소수점까지 동일했다.
  3. **반경 스윕으로 원인을 확인했다**: paging 반경을 0(예측 셀만)/1(기존)/2(2-ring)/full(전체)로 바꿔보니 radius=0에서만 적중률이 0.69~0.84로 떨어졌고(random_walk 0.84, random_waypoint 0.71, manhattan_grid 0.69), 재탐색 비용 때문에 overhead가 오히려 radius=1보다 높아졌다(random_walk: radius=0 1139 > radius=1 1057). radius=1부터는 세 이동모델 모두 적중률이 정확히 1.0이 되고, radius=2/full은 적중률은 그대로인 채 overhead만 커졌다(random_walk: 1057→2123→5075). 즉 **radius=1은 적중을 보장하는 최소 반경이자 비용 최적점**이었다 — 더 좁히면(0) 재탐색 비용이 절감분을 깎아먹고, 더 넓히면(2, full) 적중률 개선 없이 비용만 늘어난다.
  4. **검증을 넣어도 ai/ai_v2가 improved보다 오버헤드가 낮다는 결론은 그대로다**: `ai_verified`/`ai_v2_verified`/`ai_v2_o1_verified` 모두 improved 대비 signaling_overhead가 3모델 전부에서 유의하게 낮다(예: random_walk ai_v2_verified_vs_improved mean_diff=-4017.6, p≈1.6e-35, Bonferroni 보정(α≈0.00083) 후에도 유의). 다만 **ho_count와 ping_pong_ratio는 세 변형·세 이동모델 전부에서 improved보다 유의하게 높다**(예: random_walk ai_verified ping_pong_ratio +0.048, p≈2.9e-9, 보정 후에도 유의) — [확장 4단계]/[최종 단계]에서 이미 확인된 "오버헤드 이득 vs 핑퐁 손실" 트레이드오프가 검증 버전에서도 그대로 재현된다. session_reset_count는 소폭 높아지는 경우가 있지만 Bonferroni 보정 후에는 9건 중 8건이 유의하지 않다(유일하게 유의한 경우는 random_waypoint의 ai_verified_vs_improved, p=0.0002).
- **원인 분석**: radius=1이 항상 적중하는 이유는 두 가지 구조적 사실이 겹친 결과로 보인다 — (i) `MarkovPredictor.update`가 `(현재 셀 → 다음 셀)` 전이만 기록하므로 `predicted_cell`은 항상 예측 시점 기준 "현재 셀"의 인접 셀이고, (ii) `topology.py`의 육각 그리드 인접 관계가 대칭이라(A가 B의 이웃이면 B도 A의 이웃) `predicted_cell`의 이웃 목록에는 다시 그 예측이 나온 원래의 현재 셀이 포함된다. 그래서 `{predicted_cell} ∪ neighbors(predicted_cell)`은 구조적으로 항상 호출 시점의 실제 현재 셀을 포함한다. ai_v2의 cold-start 분기는 처음부터 `node.cell_id` 자신을 중심으로 좁히므로 별도로 항상 적중한다.
- **보고서 활용 방향**: (1) [최종 단계] 항목에서 제기한 "절감이 부풀려졌을 수 있다"는 한계를 "검증해본 결과, 이 시뮬레이터의 설계(반경1, 대칭 인접 그래프)에서는 실제로 발생하지 않음을 확인했다"로 갱신해서 보고서에 쓸 것 — 우려를 제기했다가 검증으로 해소한 과정 자체가 좋은 방법론 서술이 된다. (2) 다만 이 결론은 "이 그리드와 이 예측기 설계에 한정된 결과"이며, 인접 관계가 비대칭이거나 더 긴 예측 호라이즌(예: 2단계 이후 셀 예측)을 쓰는 설계라면 재탐색 비용이 실제로 발생할 수 있다는 일반적 한계로 짚어둘 것. (3) 반경 스윕 결과(radius=0은 재탐색 비용 때문에 역효과, radius=2/full은 과잉 비용)는 "최소 충분 반경" 설계 원칙을 보여주는 좋은 그림(라인 차트: 반경별 overhead/hit_ratio)으로 쓸 수 있다.

## [H단계] 위치 모델 현실화: "등록 셀만 아는 네트워크"에서 LU 주기 트레이드오프가 드러나다

- **배경**: G단계까지는 baseline/improved/ai/ai_v2 전부 paging이 단말의 실제 현재 셀(`node.cell_id`)을 지연 없이 아는 **오라클 가정** 위에 있었다(H_design.md 진단). H단계는 네트워크가 LU·호 처리 시점에만 갱신되는 `registered_cell`만 아는 **"registered" 위치 모델**을 새 파일(5종 `*_registered.py`)로 구현해 비교했다. LU 주기(5/10/20/40/80)를 알고리즘과 독립된 공통 파라미터로 두고, 3이동모델 x 시드42-71(30개)로 실행했다.
- **관찰된 현상**:
  1. **이동모델에 따라 LU 주기 최적점의 존재 여부가 갈린다**: `lu_sweep.csv` 기준, `random_waypoint`는 거의 모든 알고리즘에서 뚜렷한 내부 최적점(LU=10~20)을 보인다(예: improved_registered 1776.6→1516.0→1854.6→2597.2→2987.3, LU10에서 최저). `manhattan_grid`도 baseline/improved/ai_v2_registered 3종이 LU=20에서 내부 최적점을 보인다(improved_registered 1679.2→1317.1→**1281.7**→1461.6→1607.3). 반면 **`random_walk`는 테스트한 LU 5~80 구간 전체에서 overhead가 계속 단조 감소**해 (예: improved_registered 1654.2→1254.8→1060.7→975.4→**954.6**, LU=80이 최저) 범위 안에서 내부 최적점을 찾지 못했다 — 진짜 최적점이 있다면 80보다 긴 LU에 있을 수 있다. 즉 "LU 주기 트레이드오프가 의미를 가지게 만든다"는 설계 목표는 random_waypoint/manhattan_grid에서는 성공했지만 random_walk에서는 이 실험 범위 안에서 확인되지 않았다.
  2. **ai_registered(콜드스타트=즉시 전체페이징 유지)는 단 한 번도 improved_registered보다 낮지 않다**: 3모델 x 5LU주기 = 15개 조합 전부에서 ai_registered의 signaling_overhead가 improved_registered보다 유의하게 높다(Bonferroni 보정 후에도 15/15 전부 유의, `registered_stats.csv`). 예측이 없을 때 전체 25셀을 그대로 페이징하는 오라클 `ai`의 원래 설계가 "등록 셀" 세계에서는 훨씬 더 자주(등록 셀 예측 적중률 자체가 낮아지므로) 발동해 비용을 계속 끌어올린다.
  3. **ai_v2_registered/ai_rollout_registered(콜드스타트=등록 셀 중심 반경1)는 짧은 LU에서는 손해, 긴 LU에서는 이득으로 역전된다**: `manhattan_grid`와 `random_waypoint`에서는 LU=5·10에서 improved_registered보다 오버헤드가 유의하게 높다가(waypoint LU5: ai_v2 1841.1 vs improved 1776.6, p<1e-12), LU=20부터 역전되어 유의하게 낮아지고(waypoint LU20: ai_v2 1566.7 vs improved 1854.6, p=6e-19), LU가 길어질수록 격차가 커진다(waypoint LU80: ai_rollout 1624.8 vs improved 2987.3 — 거의 반토막, p=1.8e-28). **`random_walk`에서는 이 역전이 통계적으로 뒷받침되지 않는다** — LU=80에서 ai_v2_registered(943.9)·ai_rollout_registered(939.7)가 improved_registered(954.6)보다 평균은 낮지만, ai_v2는 Bonferroni 보정 후 유의하지 않고(p=0.086), ai_rollout도 raw p=0.027로 작지만 보정 임계값(0.000123)보다 커서 유의하지 않다. 즉 random_walk에서 ai 계열이 improved_registered를 이긴다고 통계적으로 주장할 근거는 이 실험 범위 안에서는 없다.
  4. **ai_rollout_registered가 ai 계열 중 가장 일관되게 우수하다**: ai_v2_registered보다도 모든 모델·LU에서 같거나 더 낮은 오버헤드를 보였고(특히 waypoint LU80에서 ai_v2 2404.7 vs rollout 1624.8), manhattan_grid에서는 LU가 길어져도 overhead가 거의 평탄하게 유지된다(1231.8→1224.4→1214.6, LU20→40→80) — k단계 마르코프 롤아웃으로 "등록 이후 더 멀리 이동했을 가능성"을 반영하는 설계가 등록 셀이 오래될수록 오히려 더 유리해지는 방향으로 작동한 것으로 보인다.
- **원인 분석**: random_waypoint·manhattan_grid는 한 방향으로 길게 이동하는 구간이 있어(직선 이동/격자 이동) 등록 셀이 오래될수록 실제 위치와의 거리가 체계적으로 벌어지고, 그만큼 링 확장/폴백 비용이 LU 주기에 민감하게 반응한다. random_walk는 경계 반사가 있는 확산적(국소 배회) 이동이라 같은 LU 주기 동안 벗어나는 거리 자체가 작아([확장 1단계]/[7-1단계]에서도 random_walk가 "좁은 영역을 맴돈다"고 이미 관찰됨), 등록 셀이 안 갱신돼도 틀릴 확률이 다른 두 모델보다 훨씬 천천히 커진다 — 그래서 이 실험 범위(LU≤80)에서는 LU를 늘려서 얻는 이득(`lu_cost` 감소)이 paging 쪽 손실을 계속 압도한다.
- **보고서 활용 방향**: (1) "LU 주기와 paging 비용의 트레이드오프"는 이동 패턴에 의존하는 현상이라는 점을 명시 — 직선·방향성 이동(waypoint, manhattan)에서는 뚜렷하고, 국소 배회형 이동(random_walk)에서는 테스트 범위 안에서 드러나지 않는다. "범위를 넓히면 random_walk도 결국 최적점이 나타날 것"이라는 가설은 세울 수 있지만 이번 결과로 확인된 것은 아니다 — 추측과 확인된 사실을 섞지 않는다. (2) ai_registered(콜드스타트 전체페이징 유지)가 이 모델에서 일관되게 최악이라는 점은 "예측이 없을 때의 폴백 전략 선택이 알고리즘 성패를 좌우한다"는 설계 교훈으로 쓸 수 있다. (3) ai_rollout_registered의 일관된 우위는 "등록 지연을 명시적으로 모델링하는 예측(k스텝 롤아웃)"이 "등록 셀을 그대로 쓰는 예측"보다 등록 모델 하에서 더 강건하다는 근거로 제시 가능하되, 구현 중 결정 사항(H_design.md)에 적힌 단순화 가정(오프라인 학습, 롤아웃 스텝 상한 20, HO 비율 추정 방식)을 함께 명시해야 한다.

## [마무리 단계] LU 주기 확장(160/320): random_walk는 LU를 아예 안 할수록 유리했다

- **관찰된 현상**: [H단계]에서 "random_walk는 LU 5~80 구간에서 최적점을 못 찾았다"고 남긴 가설을 LU=160/320까지 넓혀 검증했다(`run_h_lu_extend.py`, baseline/improved/ai_v2/ai_rollout_registered, 3이동모델, 시드42-71). `random_walk`는 4개 알고리즘 **전부** LU=320(테스트 범위의 끝)에서 오버헤드가 최소였다. LU=320은 `num_steps=200`보다 길어 **LU가 시뮬레이션 내내 단 한 번도 발생하지 않는 지점**이다(`lu_cost=0`, `lu_sweep_ext.csv` 확인) — 그런데도 LU=160(lu_cost=20)보다 오버헤드가 더 낮았다(예: ai_rollout_registered 920.5→905.3). 즉 이 설정(cell_size=1.0, speed=0.3)에서는 random_walk에 한해 **LU를 늘릴수록 손해가 없는 정도가 아니라, 아예 안 하는 것(최초 등록 1회 + paging 성공 시 갱신만)이 가장 쌌다.** random_waypoint/manhattan_grid는 기존처럼 LU10~20 부근 내부 최적점이 그대로 유지된다(160/320에서는 오히려 더 나빠짐, 표는 `lu_sweep_ext.csv`).
- **원인 분석**: [H단계]의 원인 분석과 같은 메커니즘이 극단까지 이어진 것이다 — random_walk는 경계 반사가 있는 국소 배회형 이동이라, 등록 이후 아무리 시간이 지나도 실제 위치가 등록 셀에서 멀리 벗어날 확률 자체가 낮고, paging이 트리거될 때마다(call_arrival_prob=0.05로 꽤 자주 발생) registered_cell이 다시 갱신되므로 "LU가 없어도 paging 성공 갱신만으로 충분히 신선하게 유지"되는 것으로 보인다.
- **보고서 활용 방향**: "LU 주기를 늘리는 것이 항상 이득도 아니고 항상 손해도 아니며, 이동 패턴에 따라 LU를 거의 생략해도 되는 경우(random_walk)와 LU가 반드시 필요한 경우(waypoint/manhattan)로 나뉜다"는 결론의 극단 사례로 제시할 수 있다. 다만 이 결과는 "paging이 호출당 평균 10번에 한 번꼴로 등록을 자동 갱신해준다"는 이 시뮬레이터의 가정(H_design.md의 "paging 성공 시 등록 갱신" 규칙) 위에서 성립하며, 호출 빈도가 훨씬 낮은 환경이라면 LU를 아예 생략하는 전략은 위험할 수 있다는 한계도 함께 언급해야 한다.

## [마무리 단계] 판단이 필요했던 사항 (한 줄 기록)

- 토폴로지 확대 그림(`make_topology_figure_large.py`)의 글꼴 크기는 "14cm 인쇄 시 가독성"을 기준으로 임의로 정했다(셀 번호 16pt, 제목 18pt, 범례 13pt) — 정량적 기준(예: 특정 최소 pt)이 주어지지 않아 기존 150dpi/8pt 버전 대비 시각적으로 여유 있게 큰 값을 선택한 것이며, 실제 인쇄물로 확인한 것은 아니다.
- `run_all.sh`의 스크립트별 실행 시간은 `run_experiment.py`(34초)와 `run_h_registered_experiment.py`(66초)만 이 머신에서 실측했고, 나머지는 실행 횟수 비례로 추정한 값이다(README.md에 명시).
