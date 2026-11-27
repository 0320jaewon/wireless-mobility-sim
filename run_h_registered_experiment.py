import csv
import os
import random
import statistics
import sys

import numpy as np
from scipy import stats

from run_experiment import DEFAULT_CONFIG
from run_ai_v2_comparison import run_variant_single as run_oracle_variant_single
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node, signal_strength
from simulator.session import SessionManager
from simulator.metrics import compute_basic_metrics, compute_session_metrics, compute_prediction_accuracy
from simulator.baseline_registered import BaselineRegisteredAlgorithm
from simulator.improved_registered import ImprovedRegisteredAlgorithm
from simulator.ai_registered import AIRegisteredAlgorithm
from simulator.ai_v2_registered import AIv2RegisteredAlgorithm
from simulator.ai_rollout_registered import AIRolloutRegisteredAlgorithm


OUT_DIR = "results/07_final"
MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
SEEDS = list(range(42, 72))
LU_PERIODS = [5, 10, 20, 40, 80]

REGISTERED_ALGORITHMS = [
    "baseline_registered",
    "improved_registered",
    "ai_registered",
    "ai_v2_registered",
    "ai_rollout_registered",
]
STATS_COMPARISONS = [
    ("ai_registered", "improved_registered"),
    ("ai_v2_registered", "improved_registered"),
    ("ai_rollout_registered", "improved_registered"),
]

RAW_METRICS = [
    "ho_count",
    "ping_pong_ratio",
    "lu_count",
    "paging_count",
    "signaling_overhead",
    "call_drop_approx",
    "session_reset_count",
    "session_continuity_rate",
    "prediction_accuracy",
    "lu_cost",
    "paging_cost",
    "first_try_hit_ratio",
    "avg_rings_expanded",
]

ORACLE_DEFAULT_LU = {"baseline": 10, "improved": 20, "ai": 20, "ai_v2": 20}

BOOTSTRAP_RESAMPLES = 10000
BOOTSTRAP_SEED = 20261128


def build_registered_algorithm(name, lu_period, fallback="ring"):
    if name == "baseline_registered":
        return BaselineRegisteredAlgorithm(ho_threshold=5.0, lu_period=lu_period, fallback=fallback)
    if name == "improved_registered":
        return ImprovedRegisteredAlgorithm(ho_threshold=5.0, ho_timer=3, lu_period=lu_period, fallback=fallback)
    if name == "ai_registered":
        return AIRegisteredAlgorithm(
            ho_threshold=5.0, ho_timer=3, ho_threshold_predicted=2.5, ho_timer_predicted=1,
            lu_period=lu_period, predictor_order="zero", fallback=fallback,
        )
    if name == "ai_v2_registered":
        return AIv2RegisteredAlgorithm(
            ho_threshold=5.0, ho_timer=3, ho_threshold_predicted=2.5, ho_timer_predicted=2,
            lu_period=lu_period, predictor_order="zero", warm_start_cold_paging=True, fallback=fallback,
        )
    if name == "ai_rollout_registered":
        return AIRolloutRegisteredAlgorithm(
            ho_threshold=5.0, ho_timer=3, ho_threshold_predicted=2.5, ho_timer_predicted=2,
            lu_period=lu_period, warm_start_cold_paging=True, fallback=fallback,
        )
    raise ValueError(f"unknown algorithm: {name}")


def run_registered_single(algorithm_name, config, seed, lu_period, fallback="ring"):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_registered_algorithm(algorithm_name, lu_period, fallback=fallback)
    session_manager = SessionManager()
    for node in nodes:
        algorithm.init_node(node)
        session_manager.init_session(node)

    signal_log = []
    for timestep in range(config["num_steps"]):
        for node in nodes:
            step_node(node, topology, rng, model=config["mobility_model"])
            algorithm.step_handover(node, topology, timestep)
            algorithm.step_lm(node, timestep)
            if rng.random() < config["call_arrival_prob"]:
                algorithm.trigger_paging(node, topology, timestep)
            session_manager.update(node, timestep)

            distance = topology.distance_to_cell(node.cell_id, node.x, node.y)
            signal_log.append({
                "node_id": node.node_id,
                "timestep": timestep,
                "signal": signal_strength(distance),
            })

    basic_metrics = compute_basic_metrics(
        algorithm.lu_log, algorithm.paging_log, algorithm.ho_log, signal_log,
        config["drop_threshold"], pingpong_window=config["pingpong_window"],
    )
    session_metrics = compute_session_metrics(session_manager.reset_log, len(nodes), config["num_steps"])

    prediction_log = getattr(algorithm, "prediction_log", None)
    prediction_accuracy = compute_prediction_accuracy(prediction_log) if prediction_log is not None else None

    call_count = len(algorithm.paging_log)
    lu_cost = len(algorithm.lu_log)
    paging_cost = sum(e["total_cell_count"] for e in algorithm.paging_log)
    signaling_overhead = lu_cost + paging_cost

    if call_count:
        first_try_hit_ratio = sum(1 for e in algorithm.paging_log if e["first_try_hit"]) / call_count
        avg_rings_expanded = sum(e["rings_expanded"] for e in algorithm.paging_log) / call_count
    else:
        first_try_hit_ratio = None
        avg_rings_expanded = None

    result = dict(basic_metrics)
    result.update(session_metrics)
    result["signaling_overhead"] = signaling_overhead
    result["lu_cost"] = lu_cost
    result["paging_cost"] = paging_cost
    result["prediction_accuracy"] = prediction_accuracy
    result["first_try_hit_ratio"] = first_try_hit_ratio
    result["avg_rings_expanded"] = avg_rings_expanded
    return result


def regression_check():
    expected = {"baseline": 5080, "improved": 4880, "ai": 4663, "ai_v2": 962}
    ok = True
    for name, exp in expected.items():
        config = dict(DEFAULT_CONFIG)
        result = run_oracle_variant_single(name, config, 42)
        status = "OK" if result["signaling_overhead"] == exp else "MISMATCH"
        if result["signaling_overhead"] != exp:
            ok = False
        print(f"[regression] {name:10} overhead={result['signaling_overhead']} (expected {exp}) {status}")
    return ok


def smoke_test():
    config = dict(DEFAULT_CONFIG)
    config["mobility_model"] = "random_walk"

    results = {}
    for name in REGISTERED_ALGORITHMS:
        results[name] = run_registered_single(name, config, 42, lu_period=10, fallback="ring")

    print("[smoke] location_model=registered, random_walk, seed=42, LU=10")
    for name in REGISTERED_ALGORITHMS:
        r = results[name]
        print(
            f"  {name:24} overhead={r['signaling_overhead']:.0f} "
            f"first_try_hit={r['first_try_hit_ratio']:.2f} avg_rings={r['avg_rings_expanded']:.2f}"
        )

    overheads = {name: results[name]["signaling_overhead"] for name in REGISTERED_ALGORITHMS}
    if len(set(overheads.values())) == 1:
        print("[smoke] 경고: 모든 알고리즘의 overhead가 동일함 — 원인 조사 필요")
        return False
    return True


def run_registered_raw():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for lu_period in LU_PERIODS:
            for algorithm_name in REGISTERED_ALGORITHMS:
                for seed in SEEDS:
                    config = dict(DEFAULT_CONFIG)
                    config["mobility_model"] = mobility_model
                    result = run_registered_single(algorithm_name, config, seed, lu_period, fallback="ring")

                    row = {
                        "mobility_model": mobility_model,
                        "algorithm": algorithm_name,
                        "lu_period": lu_period,
                        "seed": seed,
                    }
                    for metric in RAW_METRICS:
                        row[metric] = result.get(metric)
                    raw_rows.append(row)
    return raw_rows


def summarize_registered(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["algorithm"], row["lu_period"])
        groups.setdefault(key, []).append(row)

    summary_rows = []
    for (mobility_model, algorithm_name, lu_period), rows in sorted(groups.items()):
        summary = {
            "mobility_model": mobility_model,
            "algorithm": algorithm_name,
            "lu_period": lu_period,
            "location_model": "registered",
            "n": len(rows),
        }
        for metric in RAW_METRICS:
            values = [r[metric] for r in rows if r[metric] is not None]
            if values:
                summary[f"{metric}_mean"] = statistics.mean(values)
                summary[f"{metric}_std"] = statistics.stdev(values) if len(values) > 1 else 0.0
            else:
                summary[f"{metric}_mean"] = None
                summary[f"{metric}_std"] = None
        summary_rows.append(summary)
    return summary_rows


def load_oracle_reference():
    with open(f"{OUT_DIR}/final30_summary.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    reference_rows = []
    for row in rows:
        algorithm_name = row["algorithm"]
        if algorithm_name not in ORACLE_DEFAULT_LU:
            continue
        ref = {
            "mobility_model": row["mobility_model"],
            "algorithm": algorithm_name,
            "lu_period": ORACLE_DEFAULT_LU[algorithm_name],
            "location_model": "oracle",
            "n": row["n"],
        }
        for metric in RAW_METRICS:
            mean_key = f"{metric}_mean"
            std_key = f"{metric}_std"
            ref[mean_key] = float(row[mean_key]) if row.get(mean_key) not in (None, "") else None
            ref[std_key] = float(row[std_key]) if row.get(std_key) not in (None, "") else None
        reference_rows.append(ref)
    return reference_rows


def bootstrap_ci(diffs, rng, num_resamples=BOOTSTRAP_RESAMPLES, ci=0.95):
    diffs = np.asarray(diffs, dtype=float)
    n = len(diffs)
    indices = rng.integers(0, n, size=(num_resamples, n))
    resampled_means = diffs[indices].mean(axis=1)
    lower = float(np.percentile(resampled_means, (1 - ci) / 2 * 100))
    upper = float(np.percentile(resampled_means, (1 + ci) / 2 * 100))
    return lower, upper


def run_stats(raw_rows):
    by_key = {(r["mobility_model"], r["algorithm"], r["lu_period"], r["seed"]): r for r in raw_rows}
    rng = np.random.default_rng(BOOTSTRAP_SEED)

    rows = []
    for mobility_model in MOBILITY_MODELS:
        for lu_period in LU_PERIODS:
            for metric in RAW_METRICS:
                for algo_a, algo_b in STATS_COMPARISONS:
                    values_a = [by_key[(mobility_model, algo_a, lu_period, seed)][metric] for seed in SEEDS]
                    values_b = [by_key[(mobility_model, algo_b, lu_period, seed)][metric] for seed in SEEDS]

                    row = {
                        "mobility_model": mobility_model,
                        "lu_period": lu_period,
                        "metric": metric,
                        "comparison": f"{algo_a}_vs_{algo_b}",
                        "n": len(SEEDS),
                        "mean_diff": "",
                        "t_statistic": "",
                        "p_value": "",
                        "ci_95_lower": "",
                        "ci_95_upper": "",
                        "note": "",
                        "_is_t_test": False,
                    }

                    if any(v is None for v in values_a) or any(v is None for v in values_b):
                        row["note"] = "not_applicable"
                        rows.append(row)
                        continue

                    diffs = [a - b for a, b in zip(values_a, values_b)]
                    mean_diff = statistics.mean(diffs)
                    variance = statistics.pvariance(diffs)
                    row["mean_diff"] = mean_diff

                    ci_lower, ci_upper = bootstrap_ci(diffs, rng)
                    row["ci_95_lower"] = ci_lower
                    row["ci_95_upper"] = ci_upper

                    if variance == 0:
                        row["note"] = "constant_diff"
                    else:
                        t_stat, p_value = stats.ttest_rel(values_a, values_b)
                        row["t_statistic"] = t_stat
                        row["p_value"] = p_value
                        row["_is_t_test"] = True
                    rows.append(row)

    num_tests = sum(1 for r in rows if r["_is_t_test"])
    bonferroni_alpha = 0.05 / num_tests if num_tests else None

    for row in rows:
        row["bonferroni_alpha"] = bonferroni_alpha
        if row["_is_t_test"]:
            row["significant_bonferroni"] = bool(row["p_value"] < bonferroni_alpha)
        else:
            row["significant_bonferroni"] = ""
        del row["_is_t_test"]

    return rows


def build_lu_sweep(summary_rows):
    columns = [
        "mobility_model", "algorithm", "lu_period",
        "signaling_overhead_mean", "signaling_overhead_std",
        "lu_cost_mean", "paging_cost_mean",
        "first_try_hit_ratio_mean", "avg_rings_expanded_mean",
    ]
    rows = [
        {col: r[col] for col in columns}
        for r in summary_rows
        if r["location_model"] == "registered"
    ]
    rows.sort(key=lambda r: (r["mobility_model"], r["algorithm"], r["lu_period"]))
    return rows


def save_csv(rows, path):
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not regression_check():
        print("[H2-A] 회귀 검사 실패 — 중단")
        sys.exit(1)

    if not smoke_test():
        print("[H2-A] 스모크 테스트 이상 — 중단")
        sys.exit(1)

    raw_rows = run_registered_raw()
    save_csv(raw_rows, f"{OUT_DIR}/registered_raw.csv")

    summary_rows = summarize_registered(raw_rows)
    oracle_rows = load_oracle_reference()
    save_csv(summary_rows + oracle_rows, f"{OUT_DIR}/registered_summary.csv")

    stats_rows = run_stats(raw_rows)
    save_csv(stats_rows, f"{OUT_DIR}/registered_stats.csv")

    lu_sweep_rows = build_lu_sweep(summary_rows)
    save_csv(lu_sweep_rows, f"{OUT_DIR}/lu_sweep.csv")

    print(f"[H2-B] 완료: raw {len(raw_rows)}행, summary {len(summary_rows)+len(oracle_rows)}행, "
          f"stats {len(stats_rows)}행, lu_sweep {len(lu_sweep_rows)}행")
    print(f"  저장: {OUT_DIR}/registered_raw.csv, registered_summary.csv, registered_stats.csv, lu_sweep.csv")


if __name__ == "__main__":
    main()
