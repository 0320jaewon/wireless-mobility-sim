# wireless-mobility-sim

무선통신망의 위치관리(LM)·핸드오버(HO) 시그널링 오버헤드와, Domain(Access Network) 전환 시 발생하는 세션 커넥티비티(IP 변경) 문제를 함께 측정하는 Python 시뮬레이터입니다. Baseline(임계값 즉시 전환) / 개선된 전통기법(같은 임계값 + 타이머) / AI(마르코프 체인 예측) / AI v2(cold-start warm paging + 예측 타이머) 4가지 알고리즘을 같은 조건에서 비교하고, "네트워크가 아는 위치는 마지막 등록 셀뿐"이라는 현실적인 위치 모델(registered)까지 확장했습니다.

5x5 육각 셀 격자를 2개 Domain으로 나눈 환경에서 단말기 여러 개를 이동시키며, 알고리즘별로 시그널링 오버헤드·핑퐁 HO 비율·콜 드랍 근사치·세션 연속성·(AI의 경우) 예측 정확도를 CSV와 그래프로 비교합니다.

![topology visualization](results/03_special_analysis/topology_visualization_large.png)

## 설치

```bash
pip install -r requirements.txt
```

## 사용법

전체 데이터를 순서대로 재생성하려면 `bash run_all.sh` (의존 관계와 실행 시간 추정은 아래 "전체 재생성" 참고). 개별 스크립트만 실행하려면:

```bash
# 메인 파이프라인: 파라미터 스윕(cell_size × speed × num_nodes) × 3알고리즘, 10시드 반복실험
# → results/05_raw_data/*.csv, results/02_sensitivity/*.png, results/03_special_analysis/heatmap_*.png
python run_experiment.py

# 대표 조합 3알고리즘 막대그래프 스냅샷 → results/01_main_comparison/
python bar_chart_snapshot.py

# 기본 설정(num_nodes=20), seed=42 단일 실행(baseline, improved) → results/05_raw_data/single_run_seed42.csv
python single_run.py

# baseline/improved/ai 쌍체 t-검정 → results/04_validation/statistical_test_results.csv
python statistical_test.py

# num_nodes 100/500/1000 확장성 벤치마크(그래프+CSV) → results/04_validation/scalability_benchmark.png / .csv
python scalability_benchmark.py
python scalability_csv.py

# 중간보고서 그림 3·5·6·7과 본문 수치 재계산 → results/06_report_figures/ (한글 폰트는 Malgun Gothic 등을 자동 탐색, 필요하면 FONT_PATH 환경변수로 지정)
python report_figures.py

# 5x5 토폴로지 + Domain 경계 + 이동 경로 + HO 지점 시각화 → results/03_special_analysis/
python visualize_topology.py            # 기본 크기
python make_topology_figure_large.py    # 14cm 인쇄용 확대판(글꼴 大, 300dpi)

# ai_v2 알고리즘(D) / timesteps 스윕(E) / 시드30개 확대(F) → results/07_final/
python run_ai_v2_comparison.py
python run_timesteps_sweep.py
python run_final30.py

# paging 적중 검증 + 반경 스윕(G) → results/07_final/
python run_verified_comparison.py
python run_paging_radius_sweep.py

# "등록 셀만 아는 네트워크" 위치 모델(H) + LU주기 160/320 확장 → results/07_final/
python run_h_registered_experiment.py
python run_h_lu_extend.py

# 그 외 보조 분석(LU 분리, 설계 민감도, 확장성)
python ablation_experiment.py
python robustness_experiment.py
python final_experiment.py

# 지금까지의 비교 결과를 한 화면에서 보는 대시보드
streamlit run dashboard.py

# 핵심 함수 테스트
pytest tests/ -v
```

## 전체 재생성

`bash run_all.sh`가 아래 순서로 전부 실행합니다(괄호 안은 의존하는 선행 산출물). 시간은 이 머신에서 1회 실측(run_experiment.py, run_h_registered_experiment.py)하거나 실행 횟수로 추정한 값으로, 하드웨어에 따라 달라집니다.

| 순서 | 스크립트 | 비고 | 추정 시간 |
|---|---|---|---|
| 1 | run_experiment.py | | **34초(실측)** |
| 2 | single_run.py | | <5초 |
| 3 | bar_chart_snapshot.py | 1 필요 | <5초 |
| 4 | statistical_test.py | 1 필요 | <5초 |
| 5 | scalability_benchmark.py | | ~20초 |
| 6 | scalability_csv.py | | ~20초 |
| 7 | visualize_topology.py | | <5초 |
| 8 | make_topology_figure_large.py | | <5초 |
| 9 | report_figures.py | 1·2 필요 | ~10초 |
| 10 | final_experiment.py | | ~10초 |
| 11 | ablation_experiment.py | | ~10초 |
| 12 | robustness_experiment.py | | ~15초 |
| 13 | run_ai_v2_comparison.py | | ~20초 |
| 14 | run_timesteps_sweep.py | | ~30초 |
| 15 | run_final30.py | 10 필요(final_raw.csv) | ~20초 |
| 16 | run_verified_comparison.py | | ~20초 |
| 17 | run_paging_radius_sweep.py | | ~15초 |
| 18 | run_h_registered_experiment.py | 15 필요(final30_summary.csv) | **66초(실측)** |
| 19 | run_h_lu_extend.py | 18 필요(lu_sweep.csv) | ~30초 |
| 20 | pytest tests/ -v | | <5초 |

**합계 대략 5~6분.**

## 프로젝트 구조

```
simulator/
  topology.py                육각 셀 격자 생성, 셀 인접관계, Domain 분할
  mobility.py                 MobileNode 상태, 이동모델 3종(random_walk/random_waypoint/manhattan_grid), 신호세기
  baseline.py                  Baseline: 임계값(5.0) 즉시 전환 HO + LU 주기 10 + 통화 발생 시 전체 셀 페이징
  improved.py                   개선된 전통기법: 같은 임계값 + 타이머(3) HO + LU 주기 20
  ai_predictor.py                마르코프 예측(0차/1차) + AI LM/HO (예측 방향 히스테리시스 완화, 페이징 범위 축소)
  ai_v2.py                        AI v2: cold-start warm paging + 예측 HO 타이머 + 1차 마르코프 선택 옵션 (D단계)
  ai_verified.py                   AI/AI v2의 paging 적중 여부를 실제로 검증하는 변형 (G단계)
  paging_utils.py                   반경 기반 ring 탐색 + "등록 셀만 아는 네트워크" 위치 모델 공용 mixin (H단계)
  baseline_registered.py             baseline의 registered 위치모델 변형 (H단계)
  improved_registered.py              improved의 registered 위치모델 변형 (H단계)
  ai_registered.py                     ai의 registered 위치모델 변형, 콜드스타트=전체페이징 유지 (H단계)
  ai_v2_registered.py                   ai_v2의 registered 위치모델 변형, 콜드스타트=등록셀 중심 반경1 (H단계)
  ai_rollout_registered.py               k단계 마르코프 롤아웃으로 도달 확률이 가장 높은 셀부터 탐색 (H단계)
  session.py                             세션 커넥티비티: (application_id, port, ip_address) 튜플, domain 변경 시 IP 재할당
  metrics.py                              시그널링 오버헤드/핑퐁 비율/콜 드랍 근사치/예측 정확도/세션 지표 계산

루트 스크립트:
  run_experiment.py, bar_chart_snapshot.py, statistical_test.py, scalability_benchmark.py,
  scalability_csv.py, visualize_topology.py, make_topology_figure_large.py, single_run.py,
  report_figures.py, dashboard.py
  ablation_experiment.py, robustness_experiment.py, final_experiment.py                       (보조 분석)
  run_ai_v2_comparison.py, run_timesteps_sweep.py, run_final30.py                             (D/E/F단계)
  run_verified_comparison.py, run_paging_radius_sweep.py                                      (G단계)
  run_h_registered_experiment.py, run_h_lu_extend.py                                          (H단계)
  run_all.sh                                                                                   (전체 재생성)

tests/
```

## 결과

`results/`는 7개 폴더(01_main_comparison ~ 07_final)로 정리되어 있습니다. 파일별 설명은 **[results/INDEX.md](results/INDEX.md)** 참고. `results/07_final/H_design.md`에는 위치 모델 설계 진단·설계안·구현 중 판단 사항이 정리되어 있습니다.

## 더 보기

- **[CLAUDE.md](CLAUDE.md)** — 프로젝트 개요, 핵심 개념(LM/HO, 세션 커넥티비티, CBN/PBN 배경), 진행 현황
- **[FINDINGS.md](FINDINGS.md)** — 실험 중 나온 예상 밖 결과·트레이드오프 기록
