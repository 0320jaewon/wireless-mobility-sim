# H단계 1단계: 진단 + 설계안 (실험 실행 없음, 코드 수정 없음)

> **H2단계 갱신(구현 완료)**: 아래 설계안은 H2단계에서 실제로 구현되었다 (`simulator/paging_utils.py`, `*_registered.py` 5종, `run_h_registered_experiment.py`). 구현 중 확정한 판단 사항은 문서 맨 아래 "구현 중 결정 사항(H2단계)" 참고. 실험 결과는 `FINDINGS.md`의 "[H단계] 위치 모델 현실화" 참고.

## 진단: 코드를 읽고 사실만 답함

### 1. paging 대상 셀을 정할 때 사용하는 단말 위치 정보 — 실제 현재 셀(`node.cell_id`)인가, 네트워크가 아는 마지막 등록 위치인가?

| 알고리즘 | 파일 | 함수 | 줄 | 사용하는 위치 정보 |
|---|---|---|---|---|
| baseline | `simulator/baseline.py` | `get_paging_cells` | 54-55 | 없음 — `topology.all_cell_ids()`를 무조건 반환 |
| baseline | `simulator/baseline.py` | `step_handover` | 16-17, 21, 31, 33 | HO 판정에 `node.cell_id`(실제 현재 셀)를 직접 사용 |
| improved | `simulator/improved.py` | `get_paging_cells` | 74-75 | 없음 — `topology.all_cell_ids()`를 무조건 반환 |
| improved | `simulator/improved.py` | `step_handover` | 21, 23, 27, 48, 50 | HO 판정에 `node.cell_id`를 직접 사용 |
| ai | `simulator/ai_predictor.py` | `get_paging_cells` | 172-180 | 173줄 `context = self._context(node.node_id, node.cell_id)` — `node.cell_id`(실제 현재 셀)를 예측기 질의 컨텍스트로 바로 사용, 그 출력(`predicted_cell`, 다음 셀 예측)을 중심으로 좁힘 |
| ai_v2 | `simulator/ai_v2.py` | `get_paging_cells` | 120-133 | 121줄에서 ai와 동일하게 `node.cell_id`를 질의 컨텍스트로 사용. 예측이 없으면(124줄) 124-129줄에서 `node.cell_id` 자신(126-127줄)을 중심으로 좁힘(warm-start) |

**결론**: 4개 알고리즘 전부 "네트워크가 LU/호 처리로 갱신한 등록 위치"라는 상태를 어디에도 갖고 있지 않다. `simulator/mobility.py`의 `MobileNode`에도 그런 필드가 없다(`node_id, x, y, speed, cell_id, domain_id, ip_address, waypoint, pause_remaining, direction, segment_remaining`뿐). `node.cell_id`는 HO가 확정되는 즉시 그 자리에서 갱신되는 값이고(baseline 33줄, improved 50줄, ai 140줄, ai_v2 88줄: `node.cell_id = best_cell`), paging은 이 값(또는 거기서 바로 유도한 `predicted_cell`)만 참조한다. 즉 네 알고리즘 모두 "네트워크가 단말 위치를 지연 없이 정확히 아는" **오라클 가정** 위에서 동작한다.

### 2. `MarkovPredictor.predict_next`의 입력 셀은 실제 현재 셀인가?

`simulator/ai_predictor.py` 173줄: `context = self._context(node.node_id, node.cell_id)` → `_context`(99-102줄)는 `predictor_order="zero"`면 `current_cell`(=`node.cell_id`)을 그대로 반환(102줄), `"first"`면 `(prev_cell, current_cell)` 튜플(101줄)을 반환하지만 `current_cell`도 여전히 그 순간의 `node.cell_id`다. `predict_next`(14-22줄 / 41-56줄)는 이 값을 그대로 키로 조회한다.

**결론**: 맞다. 입력은 실제 현재 셀이며, 등록/지연된 값이 아니다.

### 3. ai_v2의 cold-start paging은 `node.cell_id`를 중심으로 좁히는가?

`simulator/ai_v2.py` 124-129줄: `predicted_cell is None`이고 `warm_start_cold_paging=True`면 `cells = {node.cell_id}`(126줄)로 시작해 `topology.get_neighbors(node.cell_id)`(127줄)를 더한다.

**결론**: 맞다. `node.cell_id`(실제 현재 셀) 중심이다.

### 4. LU는 paging 비용을 줄이는 데 쓰이는가, 아니면 오버헤드에 더해지기만 하는가?

`simulator/metrics.py` `compute_signaling_overhead`(1-4줄): `lu_count = len(lu_log)`와 `paging_messages = sum(event["cell_count"] for event in paging_log)`를 **단순히 더하기만** 한다. 둘 사이에 참조 관계가 없다. 네 알고리즘의 `step_lm`(baseline 46-52, improved 66-72, ai 164-170, ai_v2 112-118줄)은 `last_lu_step` 딕셔너리만 갱신하고 `lu_log`에는 `{node_id, timestep}`만 적재한다 — 어느 셀에서 LU가 일어났는지조차 기록하지 않는다. `get_paging_cells`(네 알고리즘 전부)는 `lu_log`/`last_lu_step`을 어디서도 참조하지 않는다.

**결론**: LU는 현재 모델에서 paging 비용을 전혀 줄이지 않는다. `lu_count`는 순수하게 오버헤드에 더해지기만 하는 비용이다. 이것이 FINDINGS([중간보고서 준비] 항목)에서 "improved의 오버헤드 절감(300)은 LU 주기 설정 차이일 뿐"이라고 정리된 이유이기도 하다 — LU 주기가 바뀌어도 paging 쪽 비용엔 아무 영향이 없으니, LU 주기를 길게 할수록 손해 없이 오버헤드만 준다(트레이드오프가 없다).

### 5. HO 시 네트워크가 새 서빙 셀을 아는가 / 호가 없어도 HO가 일어나는가?

- 네 알고리즘 모두 HO가 확정되면 `step_handover` 안에서 바로 `node.cell_id = best_cell`을 대입한다(baseline 33줄, improved 50줄, ai 140줄, ai_v2 88줄). 이게 "네트워크가 아는 위치"의 유일한 소스이므로, HO 즉시 네트워크도 100% 정확히 안다.
- `run_experiment.py`의 `run_single` 메인 루프(76-91줄): 77-84줄에서 매 timestep·모든 단말에 대해 `step_node`(이동, 79줄) → `step_handover`(HO 판정, 80줄) → `step_lm`(LU 판정, 81줄) → `call_arrival_prob` 확률로 `trigger_paging`(82-83줄) 순으로 실행한다. **`step_handover`(80줄)는 호출 발생 여부(82줄의 `rng.random() < call_arrival_prob`)와 무관하게 매 timestep·모든 단말에 대해 무조건 실행된다.**

**결론**: 맞다. HO는 호 발생과 완전히 독립적으로, 이동 중 신호세기 비교만으로 계속 일어난다. HO가 일어나는 즉시 네트워크(=`node.cell_id`)도 지연 없이 갱신된다.

---

## 설계안: "네트워크가 아는 위치는 마지막 등록 셀뿐" (코드 수정 없음, 계획만)

### 핵심 구조: `location_model` 플래그

- `location_model="oracle"` (기본값, 현재 동작 그대로): paging이 `node.cell_id`(혹은 그 즉시파생값)를 직접 참조. **코드 변경 없음.**
- `location_model="registered"` (신규): 네트워크는 각 단말에 대해 `registered_cell`이라는 상태만 알고, 이 값은 **(a) LU 성공 시점**과 **(b) paging 성공(=호 처리 완료) 시점**에만 그 순간의 `node.cell_id`로 갱신된다. **HO만으로는 갱신되지 않는다** — 실제 망에서 셀간 HO가 반드시 위치등록을 트리거하진 않는 것과 대응.

### 등록 셀 갱신 규칙 (명시)

```
registered_cell[node] 초기값 = 생성 시점의 node.cell_id (최초 등록)

매 timestep, 각 node에 대해:
  if step_lm(node)가 True를 반환 (LU 발생):
      registered_cell[node] = node.cell_id   # (a) LU 갱신

  if 이 timestep에 paging이 트리거됨 (호 도착):
      paging 절차 수행 (아래 "알고리즘별 paging 방식" 참고), 비용 누적
      -> 어떤 단계(1차 탐색 혹은 폴백)에서든 결국 node.cell_id를 찾아낸 뒤:
      registered_cell[node] = node.cell_id   # (b) 호 처리 성공 갱신
```

(b)는 "paging이 성공하면 그 시점에 단말과 망 사이에 시그널링이 오가므로 위치가 재확인된다"는 가정이다. paging은 반드시 (fallback까지 포함해) 결국 전체 셀 탐색으로 끝나 100% 성공하므로, 모든 호는 등록 갱신 기회가 된다 — 단, **그 갱신이 일어나기 전까지 쓰인 paging 비용(1차 시도 + 폴백)은 그대로 오버헤드에 남는다.**

### 알고리즘별 paging 방식 (전부 `registered_cell` 기반)

공통 메커니즘: 반경 기반 확장 탐색(G단계 `simulator/ai_verified.py`에 이미 있는 `_cells_within_radius(topology, center, radius)` 헬퍼와 동일한 개념)을 쓰되, 중심 셀 선택만 알고리즘별로 다르다.

| 알고리즘 | 1차 탐색 중심 | 1차 반경 | 예측 사용 여부 |
|---|---|---|---|
| baseline | `registered_cell` | 1 (등록 셀 + 이웃) | 없음 |
| improved | `registered_cell` | 1 (등록 셀 + 이웃) | 없음 |
| ai | `predict_next(registered_cell)` (예측 없으면 `registered_cell` 자신) | 1 | 있음 — 단, 예측기 질의 입력이 `node.cell_id`가 아니라 `registered_cell`로 바뀜 |
| ai_v2 | 위 ai와 동일 + cold-start는 `registered_cell` 중심(warm-start 유지) | 1 (radius 플래그로 조정 가능, G단계와 동일 옵션) | 있음, 입력은 `registered_cell` |

**빗나가면**: 확장 링(반경을 1→2→full로 단계적으로 넓혀가며 재탐색) 방식을 기본으로 제안한다. 매 단계의 셀 수를 전부 오버헤드에 누적하고(1차 비용 + 2차 비용 + ... ), 최종적으로 `node.cell_id`가 포함되는 단계에서 종료한다(`full`=전체 25셀은 항상 적중이 보장되므로 탐색은 유한하게 끝난다). 구현 단순화가 필요하면 "1차 시도 실패 시 바로 전체 25셀로 폴백"(G단계 `ai_verified.py`와 동일한 1-step 폴백)도 대안으로 둔다 — 확장 링보다 구현이 쉽지만 "링을 하나씩 넓혀가는" 현실적 디테일은 덜 반영한다. **1단계 구현은 1-step 폴백으로 시작하고, 여유가 되면 확장 링으로 확장하는 단계적 접근을 권장한다.**

ai/ai_v2의 예측기 자체는 기존처럼 실제 HO 전이(오프라인 집계라고 가정)로 학습하되, **질의 시점의 입력만 `registered_cell`로 바뀐다** — "네트워크가 모델은 갖고 있지만, 그 모델에 넣을 수 있는 입력은 마지막으로 등록된 위치뿐"이라는 설정이다. 이 절충은 설계 문서에 명시해야 하는 가정이다(아래 "위험" 참고).

### LU 주기가 paging 비용에 영향을 주는 메커니즘

`registered_cell`은 LU 시점에만 최신화되므로, LU 주기가 짧을수록(자주 갱신) `registered_cell`이 `node.cell_id`에 더 가깝게 유지되어 1차 탐색(반경1)이 적중할 확률이 높아지고, 폴백 비용이 줄어든다. LU 주기가 길수록 그 사이 여러 번 HO가 일어나 `registered_cell`이 더 "낡아지고(stale)", 1차 탐색이 빗나가 더 큰 반경/전체 폴백으로 이어질 확률이 올라간다. 즉 **"LU를 자주 하면 LU 비용은 늘지만 paging 비용은 준다"는 진짜 트레이드오프가 처음으로 생긴다** — 지금 모델(oracle)에서는 LU 주기가 paging 비용과 완전히 무관해서 이 트레이드오프가 존재하지 않았다(진단 4번 참고).

### 구현 계획 (수정할 파일, 클래스, 함수 — 실행은 하지 않음)

기존 `baseline.py`/`improved.py`/`ai_predictor.py`/`ai_v2.py`는 **수정하지 않는다.** 전부 새 파일·새 클래스로 상속해 추가한다(G단계 `ai_verified.py`와 동일한 패턴).

1. **`simulator/paging_utils.py`** (신규) — 공용 헬퍼만 담는다.
   - `cells_within_radius(topology, center_cell, radius)`: `ai_verified.py`의 `_cells_within_radius`와 동일 로직(중복 허용, 기존 파일은 건드리지 않으므로).
   - `expanding_ring_paging(topology, center_cell, actual_cell, start_radius=1)`: 반경을 `start_radius`부터 1씩 늘려가며 `actual_cell`이 포함되는지 확인, 각 단계의 `(radius, cell_count, hit)`을 리스트로 반환(마지막 단계는 항상 hit=True가 되도록 `full`까지 확장).

2. **`simulator/baseline_registered.py`** (신규) — `BaselineRegisteredAlgorithm(BaselineAlgorithm)`.
   - `__init__`에서 `self.registered_cell = {}` 추가.
   - `init_node` 오버라이드: 부모 호출 + `self.registered_cell[node.node_id] = node.cell_id`.
   - `step_lm` 오버라이드: 부모 호출 결과가 `True`면 `self.registered_cell[node.node_id] = node.cell_id`도 갱신.
   - `get_paging_cells`/`trigger_paging` 오버라이드: `registered_cell` 중심 반경1 탐색 + `paging_utils.expanding_ring_paging` 호출, 성공 시 `registered_cell` 갱신.

3. **`simulator/improved_registered.py`** (신규) — `ImprovedRegisteredAlgorithm(ImprovedAlgorithm)`. 구조는 2번과 동일.

4. **`simulator/ai_registered.py`** (신규) — `AIRegisteredAlgorithm(AIAlgorithm)`. 2번과 동일한 `registered_cell` 추적 + `get_paging_cells`에서 `self._context(node_id, self.registered_cell[node_id])`로 예측기 질의(= `node.cell_id` 대신 `registered_cell` 전달). `step_handover`의 HO 판정 로직(신호세기 비교)은 그대로 둔다 — 이건 단말 자체 측정이라 오라클 가정과 무관.

5. **`simulator/ai_v2_registered.py`** (신규) — `AIv2RegisteredAlgorithm(AIv2Algorithm)`. 4번과 동일한 변경 + cold-start 중심도 `node.cell_id` 대신 `registered_cell`로.

6. **`run_h_registered_experiment.py`** (신규 루트 스크립트) — `location_model` 플래그가 실제로 사는 곳. `build_variant_algorithm(name, config)`가 `config["location_model"]`을 보고 `"oracle"`이면 기존 `build_algorithm`/`run_ai_v2_comparison.build_variant_algorithm`(변경 없음)을, `"registered"`면 2~5번의 신규 클래스를 선택. 회귀 검사(`location_model="oracle"` 선택 시 D/F/G단계 수치와 완전히 동일한지)부터 먼저 돌리는 구조를 권장.

### 예상되는 결과 방향 (가설일 뿐, 실행 전까지는 추측)

- baseline(LU10) vs improved(LU20): 지금까지는 LU 주기가 짧을수록 손해만 있었는데(오버헤드만 더 큼), 이 모델에서는 improved가 `registered_cell`을 덜 자주 갱신해 paging 비용이 올라갈 수 있어 "improved가 항상 오버헤드에서 유리하다"는 기존 결론이 약해지거나 뒤집힐 가능성이 있다 — 이게 이 설계의 핵심 검증 포인트다.
- ai/ai_v2: 예측기 입력이 `registered_cell`로 바뀌면서 예측 적중률이 떨어질 가능성이 높다 — G단계에서 확인한 "반경1에서 100% 적중"이 이 모델에서는 깨질 것으로 예상된다(그게 이 설계를 도입하는 이유이기도 하다).
- 숫자는 실행 전까지 모른다 — 위 방향은 메커니즘상의 기대일 뿐 확정이 아니다.

### 위험

1. **CSV 스키마가 또 늘어난다** — paging 비용이 이제 "반경 단계 수 + 각 단계 셀 수"에 의존한다. 기존 파이프라인(final_raw.csv 등)과 절대 같은 파일을 공유하지 말고 완전히 새 스크립트·새 CSV로 분리해야 한다([결과 폴더 정리] FINDINGS가 남긴 교훈과 동일).
2. **`registered_cell` 갱신 규칙의 현실성 논쟁 소지** — "paging 성공 시 등록 갱신"은 실제 LTE/5G의 Tracking Area Update/페이징 응답 절차를 정확히 모사한 것이 아니라 단순화된 가정이다. 보고서에 명시해야 한다.
3. **예측기 학습-조회 불일치** — ai/ai_v2의 예측기는 실제 HO 전이(사실상 오라클 정보)로 학습되지만 조회만 `registered_cell`로 제한한다. "네트워크가 이 모델을 어떻게 학습했는가"라는 질문에는 "오프라인 집계 학습"이라는 가정으로만 답할 수 있다 — 한계로 명시 필요.
4. **baseline/improved도 paging 전략이 바뀐다** — "baseline=즉시 HO, improved=타이머 HO"라는 원래 HO 로직 차이와 별개로 paging 전략까지 달라지므로, 결과 차이가 "HO 로직 때문"인지 "paging 전략 때문"인지 혼동하지 않도록 해석 시 분리해야 한다(기존 FINDINGS가 "overhead 차이는 LU주기 때문이지 HO로직 때문이 아니다"를 강조해온 것과 같은 함정).
5. **확장 링 폴백의 구현 복잡도** — 반경을 단계적으로 늘려가는 전체 절차를 정확히 구현·검증하는 데 G단계의 1-step 폴백보다 테스트 케이스가 늘어난다.

### 구현 난이도 (대략적인 시간, 숫자는 가늠일 뿐)

| 작업 | 예상 시간 |
|---|---|
| `paging_utils.py` (반경 헬퍼 + 확장 링 탐색) | 0.5~1시간 |
| `baseline_registered.py`, `improved_registered.py` | 각 0.5시간, 합 1시간 |
| `ai_registered.py`, `ai_v2_registered.py` | 각 1~1.5시간, 합 2~3시간 |
| 회귀 검사(`location_model="oracle"`이 기존 D/F/G 수치와 동일한지) | 0.5시간 |
| 신규 실험 스크립트(LU 주기 스윕 포함) + 통계 | 2~3시간 |
| 디버깅/엣지케이스(초기 timestep 등록 셀 없음 등) | 1시간 |
| **합계** | **대략 6~9시간 (반나절~하루)** |

---

## 구현 중 결정 사항 (H2단계, 질문 없이 진행하며 내린 판단)

사용자 수정사항 5·6에서 명시적으로 지시된 두 가지부터 확인:
- **`registered_cell`은 HO만으로는 절대 갱신되지 않는다.** LU 성공 시점(`step_lm`이 `True`를 반환할 때)과 paging 성공 시점(모든 `trigger_paging` 호출은 확장 링/전체 폴백으로 결국 100% 성공하므로, 성공 직후 항상)에만 갱신된다. `simulator/paging_utils.py`의 `RegisteredLocationMixin._update_registered`가 유일한 갱신 경로다. 초기 등록은 `init_node`에서 `t=0`에 그 시점의 `node.cell_id`로 설정된다(`_init_registered`).
- **예측기(마르코프)는 기존 그대로 실제 HO 전이로 학습된다** — `ai_registered`/`ai_v2_registered`/`ai_rollout_registered`는 `step_handover`를 오버라이드하지 않으므로(또는 `ai_rollout_registered`처럼 카운터만 얹어 오버라이드하므로) `self.predictor.update(...)` 호출은 그대로 `AIAlgorithm`/`AIv2Algorithm`의 코드가 실제 `node.cell_id` 기준으로 수행한다. **질의만** `trigger_paging`에서 `registered_cell`로 바뀐다. "네트워크가 이 모델을 오프라인으로 집계 학습했다"는 가정이 성립해야 이 설계가 말이 되며, 이 문서에 그 가정을 명시해둔다 — 온라인으로 실시간 학습한다면 학습 자체도 `registered_cell` 기준이어야 앞뒤가 맞다는 반론이 가능하다.

그 외 코드 작성 중 직접 판단한 사항:
1. **"확률이 높은 셀부터 확장 링으로 탐색한다"(수정사항 4)의 해석**: 셀을 확률 순으로 하나씩 개별 페이징하는 것이 아니라, k단계 롤아웃 분포에서 **확률이 가장 높은 단일 셀을 중심**으로 잡고 그 중심에서 기존과 동일한 반경1→2→full 링 확장을 수행하는 것으로 구현했다(`ai_rollout_registered.py`의 `trigger_paging`). "확장 링으로 탐색한다"는 표현이 "링 탐색 메커니즘 자체"를 가리킨다고 읽었다.
2. **롤아웃 스텝 수 k의 상한**: `MAX_ROLLOUT_STEPS=20`으로 상한을 뒀다. LU 주기가 길고(예: 80) 해당 단말의 누적 HO 비율이 높으면 `elapsed × ho_rate`가 매우 커질 수 있는데, 상한 없이 두면 분포가 거의 균등분포로 퍼져 중심 선택이 무의미해지고 계산량도 불필요하게 늘어난다고 판단했다.
3. **HO 비율(ho_rate)의 분모**: "그 단말의 지금까지 HO 비율"을 "등록 이후 경과"가 아니라 **시뮬레이션 시작부터 지금까지 누적된 HO 횟수 / 현재 timestep**(장기 평균 비율)으로 해석했다. "경과 timestep"(= 등록 이후 경과)과 "HO 비율"(= 전체 누적 비율)을 서로 다른 기준 구간으로 읽은 것 — 지시문의 "마지막 등록 후 경과 timestep × 그 단말의 지금까지 HO 비율"이라는 문구를 가장 자연스럽게 직역한 결과다.
4. **롤아웃 분포에서 전이 이력이 없는 셀의 처리**: k단계를 굴리는 도중 특정 셀에 도달했는데 그 셀에서 나가는 전이 이력이 전혀 없으면, 그 확률 질량은 "그 자리에 머무른다"(흡수 상태)로 처리했다(`_rollout_distribution`). 질량을 버리면 분포 합이 1보다 작아지는 손실이 생기므로, "어디로 갈지 모르면 그 자리에 있다고 본다"는 보수적 기본값을 택했다.
5. **`ai_registered`의 콜드스타트(예측 없음) 처리**: 오라클 `ai`(ai_predictor.py)의 콜드스타트가 원래 "전체 25셀 페이징"이었던 것을 그대로 계승해, `ai_registered`도 예측이 없으면 등록 셀 중심 링 탐색이 아니라 **즉시 전체 페이징**을 한다. 반면 `ai_v2_registered`/`ai_rollout_registered`는 각각 오라클 `ai_v2`의 warm-start, 그리고 명시적 지시(수정사항 4의 "이력이 없으면 등록 셀 중심 반경 1로 시작한다")를 따라 등록 셀 중심 반경1 링 탐색으로 시작한다. 이 비대칭을 의도적으로 유지한 이유는 ai_registered와 ai_v2_registered/ai_rollout_registered를 구분 짓는 특성(콜드스타트 처리 차이)이 오라클 버전에서도 핵심 차별점이었기 때문이다 — 둘을 같게 만들면 "registered" 세계에서 ai_registered와 ai_v2_registered의 차이가 사실상 사라진다.
6. **`fallback="full"` 옵션은 구현만 해두고 2-B 본실험에서는 쓰지 않았다** — 수정사항 1이 "기본은 확장 링, full은 민감도분석용 옵션으로 남겨둔다"고 했으므로, `_page_with_ring_search(..., fallback="full")`로 호출 가능하지만 이번 2-B 실행은 전부 `fallback="ring"`(기본값)만 사용했다. `fallback="full"` 민감도 비교는 이번 범위에 포함하지 않았다(필요하면 후속 작업으로 분리).
7. **`lu_sweep.csv`는 독립 실행이 아니라 `registered_summary.csv`에서 뽑아낸 파생 뷰**다 — 별도로 다시 시뮬레이션을 돌리지 않고, `registered_summary.csv`의 `location_model="registered"` 행 중 LU-오버헤드 분석에 필요한 열만 추려 정렬했다. 데이터는 동일하고 보기 편하게 재구성한 것뿐이다.
8. **오라클 참조행(`registered_summary.csv`의 `location_model="oracle"` 행)은 재실행하지 않고 `final30_summary.csv`(F단계 산출물)에서 그대로 불러왔다** — baseline/improved/ai/ai_v2의 원래 LU 주기(10/20/20/20)를 `lu_period` 열에 표기했다. `lu_cost`/`paging_cost`/`first_try_hit_ratio`/`avg_rings_expanded`처럼 "등록 모델"에만 있는 개념은 오라클 행에서는 공란이다.
