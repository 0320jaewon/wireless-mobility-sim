# results/ 폴더 인덱스

보고서 작성용 참조 인덱스. 재생성 방법은 각 행의 "생성 스크립트" 참고.

## 01_main_comparison — 3종 알고리즘 핵심 비교

대표 조합(cell_size=1.0, speed=0.3, num_nodes=30, mean ± std, n=10시드) 기준 막대그래프.

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| bar_signaling_overhead.png | baseline/improved/ai의 signaling_overhead 평균±표준편차 막대비교 | bar_chart_snapshot.py 도입 시점, 정리 작업에서 대표 조합 필터링 방식으로 재작성 |
| bar_ping_pong_ratio.png | 3알고리즘 ping_pong_ratio 비교 | 〃 |
| bar_call_drop_approx.png | 3알고리즘 call_drop_approx 비교 | 〃 |
| bar_session_reset_count.png | 3알고리즘 session_reset_count 비교 | 〃 |
| bar_session_continuity_rate.png | 3알고리즘 session_continuity_rate 비교 | 〃 |

## 02_sensitivity — 파라미터 민감도 분석 (3알고리즘 공통 5개 지표)

한 번에 파라미터 1개만 변화시키고 나머지는 기준값 고정(one-at-a-time), mean ± std(n=10시드) 에러바 포함. 기준값은 각 파라미터 격자의 첫 값(cell_size=0.5, speed=0.1, num_nodes=10)이며, 01_main_comparison의 대표 조합(1.0 / 0.3 / 30)과 다르다.

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| signaling_overhead_vs_cell_size.png | cell_size 변화에 따른 signaling_overhead | 7-2단계(파라미터 스윕) 도입, 확장 1단계(반복실험)에서 에러바 추가 |
| signaling_overhead_vs_speed.png | speed 변화에 따른 signaling_overhead | 〃 |
| signaling_overhead_vs_num_nodes.png | num_nodes 변화에 따른 signaling_overhead | 〃 |
| ping_pong_ratio_vs_cell_size.png | cell_size 변화에 따른 ping_pong_ratio | 〃 |
| ping_pong_ratio_vs_speed.png | speed 변화에 따른 ping_pong_ratio (FINDINGS [확장 1단계] 근거 그래프) | 〃 |
| ping_pong_ratio_vs_num_nodes.png | num_nodes 변화에 따른 ping_pong_ratio | 〃 |
| call_drop_approx_vs_cell_size.png | cell_size 변화에 따른 call_drop_approx | 〃 |
| call_drop_approx_vs_speed.png | speed 변화에 따른 call_drop_approx | 〃 |
| call_drop_approx_vs_num_nodes.png | num_nodes 변화에 따른 call_drop_approx | 〃 |
| session_reset_count_vs_cell_size.png | cell_size 변화에 따른 session_reset_count | 〃 |
| session_reset_count_vs_speed.png | speed 변화에 따른 session_reset_count | 〃 |
| session_reset_count_vs_num_nodes.png | num_nodes 변화에 따른 session_reset_count | 〃 |
| session_continuity_rate_vs_cell_size.png | cell_size 변화에 따른 session_continuity_rate | 〃 |
| session_continuity_rate_vs_speed.png | speed 변화에 따른 session_continuity_rate | 〃 |
| session_continuity_rate_vs_num_nodes.png | num_nodes 변화에 따른 session_continuity_rate | 〃 |

## 03_special_analysis — AI 예측기 관련 특수 분석 + 토폴로지 시각화

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| heatmap_signaling_overhead.png | ai 알고리즘의 cell_size×speed 조합별 signaling_overhead 히트맵 (num_nodes=10 고정) | 확장 2단계 (run_experiment.py의 plot_heatmap) |
| prediction_accuracy_vs_cell_size.png | ai 예측정확도가 cell_size에 따라 어떻게 변하는지 | 7-2단계 도입, 확장 1단계에서 에러바 추가 |
| prediction_accuracy_vs_speed.png | ai 예측정확도가 speed에 따라 어떻게 변하는지 | 〃 |
| prediction_accuracy_vs_num_nodes.png | ai 예측정확도가 num_nodes에 따라 어떻게 변하는지 | 〃 |
| mobility_ai_comparison.csv | random_walk/random_waypoint/manhattan_grid 3종 이동모델별 ai(0차 마르코프) 예측정확도·HO횟수·오버헤드 원본 데이터 | 7-1단계 |
| predictor_order_comparison.csv | 0차 vs 1차(방향성 포함) 마르코프 예측기의 이동모델별 예측정확도 비교(5시드 평균) | 확장 3단계 (ai_predictor.py의 FirstOrderMarkovPredictor 추가) |
| topology_visualization.png | 5x5 육각 셀 격자 + Domain 경계선 + 단말기 2개 이동 경로 + HO 발생 지점 다이어그램 | 토폴로지 시각화 요청 (visualize_topology.py) |
| topology_visualization_large.png | 위와 동일 내용, 14cm 인쇄용 확대판(글꼴 大, 300dpi) | 마무리 단계 (make_topology_figure_large.py, visualize_topology.py 미수정) |

## 04_validation — 통계적 검증

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| statistical_test_results.csv | baseline/improved/ai 쌍체(paired) t-검정 15건 (대표 조합, n=10시드): 지표별 평균/t통계량/p값/유의여부 | 확장 4단계 (statistical_test.py) |
| scalability_benchmark.png | num_nodes 100/500/1000에서 3알고리즘 실행 시간(wall-clock) 벤치마크, 3회 평균 | 확장성 벤치마크 요청 (scalability_benchmark.py) |
| scalability_benchmark.csv | 위와 동일 데이터를 CSV로(알고리즘, num_nodes, 평균 실행시간) | 마무리 단계 (scalability_csv.py, scalability_benchmark.py의 benchmark() 재사용) |

## 05_raw_data — 원본/집계 데이터

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| results.csv | 27개 파라미터 조합(cell_size×speed×num_nodes) × 3알고리즘 = 81행, 지표별 mean/std 집계 (n=10시드) | 확장 1단계 (run_experiment.py aggregate_repeats) |
| results_raw.csv | 위 81개 조합 × 10시드 = 810행, 시드별 개별 실행 원본 결과 (집계 전) | 〃 |
| single_run_seed42.csv | 기본 설정(num_nodes=20), seed=42로 baseline/improved를 1회씩 실행한 지표 2행 (중간보고서 표 5 출처) | single_run.py |
| ablation_lu_raw.csv / ablation_lu.csv | LU 주기를 baseline(10)/improved(10,20)/ai(10,20)로 통일해 HO 로직과 LU 주기 효과를 분리(random_walk, 시드42-51) | ablation_experiment.py |
| ablation_overhead.csv | baseline/improved/ai의 lu_count·통화횟수·페이징 메시지 합·통화당 평균 페이징 셀수·(ai만)narrowed_ratio/cold_start_ratio | 〃 |
| design_sensitivity.csv | improved/ai의 ho_timer(1/3/5)×ho_threshold(2.5/5.0/7.5) 설계 파라미터 민감도(random_walk, 시드42-51) | robustness_experiment.py |
| ho_log_baseline.csv / ho_log_improved.csv | seed=42에서 baseline 기준 HO 최다 단말기 1대의 timestep별 (현재 셀 신호, 최강 이웃 셀 신호, HO 발생 여부) | 〃 |
| final_raw.csv / final_summary.csv | baseline/improved/ai x 3이동모델 x 시드42-51 원본/집계(D단계 이전 기준선, final30_*.csv로 30시드 확장됨) | final_experiment.py |
| final_predictor_order.csv | ai의 0차 vs 1차 마르코프 예측기 비교(3이동모델 x 시드42-51) | 〃 |
| final_stats.csv | baseline/improved/ai 쌍체 t검정(3이동모델별, 분산0은 constant_diff) | 〃 |
| final_notes.txt | 예측 정확도가 계산되지 않거나 0으로 처리된 경우 집계 | 〃 |

## 06_report_figures — 중간보고서 그림·수치 재현

`report_figures.py`가 `05_raw_data/results.csv`와 `single_run_seed42.csv`를 읽어 생성한다. 보고서 그림 1·4·8은 설명용 개념도, 그림 2는 `visualize_topology.py` 출력이라 이 폴더의 대상이 아니다.

| 파일명 | 무엇을 보여주는지 | 생성 스크립트 |
|---|---|---|
| fig3_single_run.png | 보고서 그림 3: 기본 설정(num_nodes=20), seed=42 단일 실행 Baseline vs 개선기법 5개 지표 | report_figures.py |
| fig5_repeated.png | 그림 5: 대표 조합(cell_size=1.0, speed=0.3, num_nodes=30) 10시드 평균±표준편차 | 〃 |
| fig6_sensitivity.png | 그림 6: 셀 크기·이동 속도별 핑퐁/콜 드랍/세션 재설정 민감도 (2×3, 고정 파라미터는 축 라벨에 표기) | 〃 |
| fig7_tradeoff.png | 그림 7: 27개 조합의 핑퐁–콜 드랍 산점도 | 〃 |
| report_numbers.txt | 본문에 인용된 수치(감소율, 슬라이스 값, 27개 조합 통계, 오버헤드 불변성)를 CSV에서 다시 계산한 목록 | 〃 |

## 07_final — ai_v2 알고리즘 비교 + timesteps 스윕 + 30시드 확대 (D/E/F 단계)

새 알고리즘 `simulator/ai_v2.py`(`AIv2Algorithm`)는 기존 ai의 두 가지 약점을 고치는 변형이다: (a) cold start 시 25셀 전체 대신 현재 셀+이웃만 페이징(warm start), (b) 예측 기반 HO 타이머(기본 2)로 핑퐁 억제, (c) 1차 마르코프 예측기를 선택 옵션으로 지원. 기존 `baseline.py`/`improved.py`/`ai_predictor.py`는 수정하지 않았다.

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| ai_v2_raw.csv | ai/ai_v2_warm/ai_v2_timer/ai_v2/ai_v2_o1 5종 x 3이동모델 x 시드42-51 원본(narrowed_ratio/cold_start_ratio 포함) | D단계 (run_ai_v2_comparison.py) |
| ai_v2_summary.csv | 위 평균/표준편차 집계 | 〃 |
| ai_v2_stats.csv | ai_v2 vs improved, ai_v2 vs ai 쌍체 t검정(분산0은 note=constant_diff) | 〃 |
| timesteps_sweep.csv | improved/ai/ai_v2 x 3이동모델 x timesteps(200/500/1000) x 시드42-51, cold-start 가설 검증 + LU횟수 improved 대비 차이 | E단계 (run_timesteps_sweep.py) |
| final30_raw.csv | baseline/improved/ai/ai_v2 x 3이동모델 x 시드42-71(30개) 원본 | F단계 (run_final30.py) |
| final30_summary.csv | 위 평균/표준편차 집계 | 〃 |
| final30_stats.csv | 4개 비교쌍 쌍체 t검정 + 부트스트랩 95% CI(10000회, 시드고정) + Bonferroni 보정 임계값/유의여부 | 〃 |

재생성 순서: `run_ai_v2_comparison.py`(D) → `run_timesteps_sweep.py`(E, D의 `run_variant_single`을 import) → `run_final30.py`(F, 먼저 시드42-51이 `05_raw_data/final_raw.csv`와 일치하는지 자체 검증 후 진행). 세부 발견과 한계점은 `FINDINGS.md`의 "[최종 단계] D/E/F 발견" 참고.

## G단계 — paging 적중 검증 + 반경 스윕

D단계 FINDINGS에서 "ai/ai_v2는 좁힌 paging 범위 안에 단말이 실제로 있는지 검증하지 않아 절감이 부풀려졌을 수 있다"는 한계를 지적했다. G단계는 `simulator/ai_verified.py`(새 파일, `AIVerifiedAlgorithm`/`AIv2VerifiedAlgorithm`)로 실제 검증을 추가해 그 우려가 맞는지 확인한다. 검증 결과는 `FINDINGS.md`의 "[G단계] paging 검증" 참고.

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| verified_raw.csv | baseline/improved/ai_verified/ai_v2_verified/ai_v2_o1_verified x 3이동모델 x 시드42-71(30개) 원본(paging_hit_ratio/paging_miss_count 포함) | G-2단계 (run_verified_comparison.py) |
| verified_summary.csv | 위 평균/표준편차 집계 | 〃 |
| verified_stats.csv | ai_verified/ai_v2_verified/ai_v2_o1_verified 각각 vs improved 쌍체 t검정 + 부트스트랩 95% CI(10000회) + Bonferroni 보정(final30_stats.csv와 동일 형식) | 〃 |
| paging_radius_sweep.csv | ai_v2_verified의 paging 반경(0/예측 셀만, 1/기존, 2/2-ring, full/전체) x 3이동모델 x 시드42-71 x timesteps=200, paging_hit_ratio/overhead/재탐색횟수 | G-3단계 (run_paging_radius_sweep.py) |

## H단계 — "네트워크가 아는 위치는 마지막 등록 셀뿐" 위치 모델 현실화

G단계까지는 네 알고리즘(baseline/improved/ai/ai_v2) 모두 paging이 단말의 실제 현재 셀(`node.cell_id`)을 지연 없이 참조하는 **오라클 가정** 위에서 동작했다(H_design.md 진단 1~5 참고). H단계는 이 가정을 깨고, 네트워크가 아는 위치를 LU/호 처리 시점에만 갱신되는 `registered_cell`로 제한한 **"registered" 위치 모델**을 새 파일(`simulator/paging_utils.py` + `*_registered.py` 5종)로 추가한다. 설계 배경·진단·구현 중 판단 사항은 **[results/07_final/H_design.md](07_final/H_design.md)**, 실험 결과는 `FINDINGS.md`의 "[H단계] 위치 모델 현실화" 참고.

| 파일명 | 무엇을 보여주는지 | 생성 단계 / 스크립트 |
|---|---|---|
| H_design.md | 진단(5개 질문) + registered 위치모델 설계안 + 구현 중 결정 사항 | H1단계 (문서만), H2단계에서 구현 결정 사항 추가 |
| registered_raw.csv | baseline_registered/improved_registered/ai_registered/ai_v2_registered/ai_rollout_registered x 3이동모델 x LU주기(5/10/20/40/80) x 시드42-71(30개) 원본 | H2-B (run_h_registered_experiment.py) |
| registered_summary.csv | 위 평균/표준편차 집계 + 오라클(baseline/improved/ai/ai_v2) 참조행(`location_model=oracle`, final30_summary.csv에서 가져옴) | 〃 |
| registered_stats.csv | 같은 LU주기에서 improved_registered vs {ai_registered, ai_v2_registered, ai_rollout_registered} 쌍체 t검정 + 부트스트랩 95% CI(10000회) + Bonferroni | 〃 |
| lu_sweep.csv | registered_summary.csv에서 LU-오버헤드 분석에 필요한 열만 추린 파생 뷰(재실행 아님) | 〃 |
| lu_sweep_ext.csv | LU 주기 160/320 추가 실행(baseline/improved/ai_v2/ai_rollout_registered, ai_registered 제외) + lu_sweep.csv와 합쳐 전체 구간 최적 LU 탐색 | 마무리 단계 (run_h_lu_extend.py) |

## 참고

- **전체 재생성**: `bash run_all.sh`가 올바른 순서(의존관계 포함)로 전부 실행한다. 스크립트별 소요시간 추정은 **[README.md](../README.md)**의 "전체 재생성" 표 참고(합계 대략 5~6분).
- 개별로 실행할 경우 순서: `run_experiment.py` → `single_run.py` → `bar_chart_snapshot.py`/`statistical_test.py`(1 필요) → `report_figures.py`(1·2 필요) → `final_experiment.py` → `run_final30.py`(final_experiment.py의 final_raw.csv 필요) → `run_h_registered_experiment.py`(run_final30.py의 final30_summary.csv 필요) → `run_h_lu_extend.py`(run_h_registered_experiment.py의 lu_sweep.csv 필요). 나머지(scalability_*, visualize_topology*, ablation/robustness_experiment, run_ai_v2_comparison, run_timesteps_sweep, run_verified_comparison, run_paging_radius_sweep)는 순서 무관.
- 실시간으로 훑어보려면 `streamlit run dashboard.py` — 01~05 구획을 탭으로 매핑해뒀다(06~07은 미포함).
- 예상과 다르거나 보고서에 쓸 만한 발견은 프로젝트 루트의 `FINDINGS.md`에 별도 기록되어 있다.
