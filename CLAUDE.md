# CLAUDE.md

이 파일은 Claude Code가 이 프로젝트를 다시 열었을 때 맥락을 빠르게 파악하기 위한 요약이다. 실험 결과·발견은 여기 복사하지 않고 [FINDINGS.md](FINDINGS.md)와 [results/INDEX.md](results/INDEX.md)를 참조한다.

## 1. 프로젝트 개요

무선통신망의 위치관리(LM)와 핸드오버(HO) 과정에서 발생하는 시그널링 오버헤드를 Baseline(임계값 5.0 즉시 전환+LU 주기 10) / 개선된 전통기법(같은 임계값+타이머 3+LU 주기 20) / AI(마르코프 체인 예측) 3종으로 비교하고, 여기에 더해 Domain(Access Network) 전환 시 발생하는 세션 커넥티비티(IP 변경) 문제를 같은 시뮬레이터 안에서 함께 측정하는 Python 시뮬레이터다. 5x5 육각 셀 격자를 2개 Domain으로 나눈 환경에서 단말기 여러 개를 이동시키며, 알고리즘별로 시그널링 오버헤드/핑퐁 HO 비율/예측 정확도/콜 드랍 근사치/세션 연속성 지표를 CSV와 그래프로 비교한다.

## 2. 핵심 개념

**LM(위치관리)/HO(핸드오버)**: 세 알고리즘 각각 `step_handover()`(HO 결정)와 `step_lm()`(주기적 위치갱신)을 구현한다. Baseline은 임계값(5.0) 즉시 전환 + 고정 주기 LU(10), improved는 같은 임계값에 타이머(3)를 더해 핑퐁을 억제하고 LU 주기는 20, ai는 마르코프 예측 방향으로 히스테리시스를 낮춰 더 빠르게 전환하고 페이징 범위도 예측 셀 중심으로 축소한다.

**세션 커넥티비티 (Triple Tuple)**: `session.py`의 `Session` 클래스가 `(application_id, port, ip_address)` 튜플로 세션을 모델링한다. `SessionManager`가 단말기의 `domain_id`가 바뀔 때만 `ip_address`를 재할당하고, 이를 "세션 재설정" 이벤트로 카운트한다(`session_reset_count`, `session_continuity_rate` 지표로 집계).

**CBN/PBN (배경 개념, 코드에 직접 구현되지 않음)**: CBN(Circuit-Based Network, 2G~3G 회선교환, 통화 전 SS7 시그널링으로 경로를 미리 고정)과 PBN(Packet-Based Network, 4G~5G 패킷교환, IP 패킷 단위로 데이터 송수신)은 이 프로젝트가 전제하는 배경 지식이다. 4G부터 데이터 인프라가 IP 기반으로 전환되면서 CBN → PBN으로 넘어갔고, **본 시뮬레이터는 PBN(IP 기반) 환경을 가정한다** — `session.py`의 `ip_address` 필드 기반 세션 모델링이 바로 이 PBN 전제 위에서 설계된 것이다. CBN 자체(회선교환, SS7 시그널링)는 코드로 구현되어 있지 않다.

## 3. 진행 현황

스펙 1~7단계(topology/mobility → baseline+metrics → session 연동 → run_experiment 단일 실행 → improved 3종 비교 → ai_predictor(마르코프) → 이동모델 2종 추가+파라미터 스윕)와 확장 작업(반복실험+신뢰구간, cell_size×speed 히트맵, 1차 마르코프 예측기, Streamlit 대시보드, baseline/improved/ai 쌍체 t-검정, num_nodes 100/500/1000 확장성 벤치마크, pytest 핵심 함수 테스트, 토폴로지+이동경로+HO 시각화, results/ 폴더 정리) **전부 완료**됐고, 그 뒤로 D~H단계가 추가됐다(**전부 완료**):

- **D단계**: `ai_v2.py` — 기존 ai의 두 약점(콜드스타트 전체페이징, 예측 HO 핑퐁)을 고친 변형. 5종 비교.
- **E단계**: timesteps(200/500/1000) 스윕으로 cold-start 가설 검증.
- **F단계**: baseline/improved/ai/ai_v2 메인 비교를 시드 30개로 확대, 부트스트랩 CI + Bonferroni.
- **G단계**: `ai_verified.py` — paging이 좁힌 범위 안에 단말이 실제로 있는지 검증 + 빗나가면 재탐색 비용 포함. 반경 스윕.
- **H단계**: `paging_utils.py` + `*_registered.py` 5종 — "네트워크는 LU/호 처리 시점에만 갱신되는 등록 셀만 안다"는 현실적 위치 모델. LU 주기(5~320) 스윕으로 LU-paging 트레이드오프 검증.

세부 발견은 전부 `FINDINGS.md`, 재생성 순서는 `README.md`의 "전체 재생성" 표 참고.

## 4. 파일 구조 — `simulator/`

| 파일 | 역할 |
|---|---|
| `topology.py` | 육각 셀 격자 생성, 셀 인접관계, Domain 분할 |
| `mobility.py` | MobileNode 상태, 이동모델 3종(random_walk/random_waypoint/manhattan_grid), 신호세기 함수 |
| `baseline.py` | Baseline 알고리즘: 임계값(5.0) 즉시 전환 HO + LU 주기 10 + 통화 발생 시 전체 셀 페이징 |
| `improved.py` | 개선된 전통기법: 같은 임계값 + 타이머(3) HO + LU 주기 20 (페이징은 baseline과 동일) |
| `ai_predictor.py` | 마르코프 예측(0차/1차) + AI LM/HO (예측 방향 히스테리시스 완화, 페이징 범위 축소) |
| `ai_v2.py` | AI v2(D단계): cold-start warm paging + 예측 HO 타이머(기본2) + 1차 마르코프 선택 옵션 |
| `ai_verified.py` | AI/AI v2의 paging 적중 여부 검증 + 빗나가면 전체 재탐색(G단계) |
| `paging_utils.py` | 반경 기반 ring 확장 탐색 + registered 위치모델 공용 mixin(H단계) |
| `baseline_registered.py` / `improved_registered.py` / `ai_registered.py` / `ai_v2_registered.py` / `ai_rollout_registered.py` | 각 알고리즘의 "등록 셀만 아는 네트워크" 변형(H단계). `ai_rollout_registered`는 k단계 마르코프 롤아웃으로 도달확률 최고 셀부터 탐색 |
| `session.py` | 세션 커넥티비티: (application_id, port, ip_address) 튜플, domain 변경 시 IP 재할당 및 재설정 카운트 |
| `metrics.py` | 시그널링 오버헤드/핑퐁 비율/콜 드랍 근사치/예측 정확도/세션 지표 계산 |

**루트 스크립트**: `run_experiment.py`(파라미터 스윕+반복실험+CSV+그래프 메인 파이프라인), `bar_chart_snapshot.py`, `statistical_test.py`, `scalability_benchmark.py`/`scalability_csv.py`, `visualize_topology.py`/`make_topology_figure_large.py`(14cm 인쇄용 확대판), `dashboard.py`(Streamlit), `tests/`(pytest), `single_run.py`, `report_figures.py`, `ablation_experiment.py`/`robustness_experiment.py`/`final_experiment.py`(보조 분석), `run_ai_v2_comparison.py`/`run_timesteps_sweep.py`/`run_final30.py`(D/E/F), `run_verified_comparison.py`/`run_paging_radius_sweep.py`(G), `run_h_registered_experiment.py`/`run_h_lu_extend.py`(H), `run_all.sh`(전체 재생성, 순서·의존관계는 README 참고).

## 5. results/ 폴더 구조

`results/`는 7개 하위 폴더(01_main_comparison ~ 07_final)로 정리되어 있다. 파일별 설명과 생성 단계는 **[results/INDEX.md](results/INDEX.md)** 참고. `07_final/H_design.md`에 위치 모델 진단·설계안·구현 중 판단 사항이 있다.

## 6. 보고서 진행 상황 — 최종보고서 단계

- **기획서**: 제출 완료
- **중간보고서**: 완료(전통기법 2종 + 세션 커넥티비티 결과 중심).
- **최종보고서 작성 중**: AI(마르코프)/AI v2/롤아웃 비교, 이동 모델별 비교, 통계 검증(쌍체 t검정+부트스트랩 CI+Bonferroni)은 D~H단계로 이미 전부 구현·실행됐다. 남은 일은 이 결과들을 보고서 본문·그림으로 정리하는 것뿐이다. 특히 다룰 만한 축:
  1. ai_v2가 ai 대비 오버헤드·핑퐁은 개선하지만 예측 정확도는 소폭 희생하는 트레이드오프 ([최종 단계] FINDINGS)
  2. paging 적중 검증 결과 반경1 설계에서는 재탐색이 전혀 발생하지 않았다는 점 ([G단계] FINDINGS)
  3. registered 위치모델에서 LU 주기 트레이드오프가 이동모델에 따라 다르게(심지어 random_walk는 LU=320까지도 손해가 없게) 나타난다는 점 ([H단계] FINDINGS)

## 7. 세션을 다시 열면 가장 먼저 확인할 것

1. **[FINDINGS.md](FINDINGS.md)** — 예상과 다르거나 보고서에 쓸 만한 발견 전부 기록됨 (단계별로 계속 추가 중, 최신은 "[마무리 단계]")
2. **[results/INDEX.md](results/INDEX.md)** — 어느 파일이 뭘 보여주는지, 어느 단계에서 만들어졌는지
3. **[results/07_final/H_design.md](results/07_final/H_design.md)** — D단계 이후 알고리즘·위치모델 설계 배경과 구현 중 판단 사항
