import csv
import os
import random
import statistics

import numpy as np
from scipy import stats

from run_experiment import DEFAULT_CONFIG, build_algorithm
from simulator.ai_verified import AIVerifiedAlgorithm, AIv2VerifiedAlgorithm
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node, signal_strength
from simulator.session import SessionManager
from simulator.metrics import compute_basic_metrics, compute_session_metrics, compute_prediction_accuracy


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
SEEDS = list(range(42, 72))
OUT_DIR = "results/07_final"

VARIANT_NAMES = ["baseline", "improved", "ai_verified", "ai_v2_verified", "ai_v2_o1_verified"]
STATS_COMPARISONS = [
    ("ai_verified", "improved"),
    ("ai_v2_verified", "improved"),
    ("ai_v2_o1_verified", "improved"),
]

BOOTSTRAP_RESAMPLES = 10000
BOOTSTRAP_SEED = 20261128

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
    "narrowed_ratio",
    "cold_start_ratio",
    "paging_hit_ratio",
    "paging_miss_count",
]


def build_variant_algorithm(variant_name, config):
    if variant_name in ("baseline", "improved"):
        return build_algorithm(variant_name, config)
    if variant_name == "ai_verified":
        return AIVerifiedAlgorithm(
            ho_threshold=config["ho_threshold"],
            ho_timer=config["ho_timer"],
            ho_threshold_predicted=config["ho_threshold_predicted"],
            ho_timer_predicted=config["ho_timer_predicted"],
            lu_period=config["ai_lu_period"],
            predictor_order=config.get("predictor_order", "zero"),
        )
    if variant_name == "ai_v2_verified":
        return AIv2VerifiedAlgorithm(
            ho_threshold=config["ho_threshold"],
            ho_timer=config["ho_timer"],
            ho_threshold_predicted=config["ho_threshold_predicted"],
            ho_timer_predicted=2,
            lu_period=config["ai_lu_period"],
            predictor_order="zero",
            warm_start_cold_paging=True,
            paging_radius=1,
        )
    if variant_name == "ai_v2_o1_verified":
        return AIv2VerifiedAlgorithm(
            ho_threshold=config["ho_threshold"],
            ho_timer=config["ho_timer"],
            ho_threshold_predicted=config["ho_threshold_predicted"],
            ho_timer_predicted=2,
            lu_period=config["ai_lu_period"],
            predictor_order="first",
            warm_start_cold_paging=True,
            paging_radius=1,
        )
    raise ValueError(f"unknown variant: {variant_name}")


def run_variant_single(variant_name, config, seed):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_variant_algorithm(variant_name, config)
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

    total_cells = len(topology.all_cell_ids())

    basic_metrics = compute_basic_metrics(
        algorithm.lu_log, algorithm.paging_log, algorithm.ho_log, signal_log,
        config["drop_threshold"], pingpong_window=config["pingpong_window"],
    )

    paging_messages_total = sum(
        e["cell_count"] + e.get("retry_cell_count", 0) for e in algorithm.paging_log
    )
    basic_metrics["signaling_overhead"] = len(algorithm.lu_log) + paging_messages_total

    session_metrics = compute_session_metrics(session_manager.reset_log, len(nodes), config["num_steps"])

    prediction_log = getattr(algorithm, "prediction_log", None)
    prediction_accuracy = compute_prediction_accuracy(prediction_log) if prediction_log is not None else None

    call_count = len(algorithm.paging_log)
    if call_count:
        narrowed_count = sum(1 for e in algorithm.paging_log if e["cell_count"] < total_cells)
        narrowed_ratio = narrowed_count / call_count
        cold_start_ratio = (call_count - narrowed_count) / call_count
        has_hit_field = "hit" in algorithm.paging_log[0]
        if has_hit_field:
            hit_count = sum(1 for e in algorithm.paging_log if e["hit"])
        else:
            hit_count = call_count
        paging_hit_ratio = hit_count / call_count
        paging_miss_count = call_count - hit_count
    else:
        narrowed_ratio = None
        cold_start_ratio = None
        paging_hit_ratio = None
        paging_miss_count = None

    result = dict(basic_metrics)
    result.update(session_metrics)
    result["prediction_accuracy"] = prediction_accuracy
    result["narrowed_ratio"] = narrowed_ratio
    result["cold_start_ratio"] = cold_start_ratio
    result["paging_hit_ratio"] = paging_hit_ratio
    result["paging_miss_count"] = paging_miss_count
    return result


def run_raw():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for variant_name in VARIANT_NAMES:
            for seed in SEEDS:
                config = dict(DEFAULT_CONFIG)
                config["mobility_model"] = mobility_model
                result = run_variant_single(variant_name, config, seed)

                row = {"mobility_model": mobility_model, "algorithm": variant_name, "seed": seed}
                for metric in RAW_METRICS:
                    row[metric] = result.get(metric)
                raw_rows.append(row)
    return raw_rows


def summarize(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["algorithm"])
        groups.setdefault(key, []).append(row)

    summary_rows = []
    for (mobility_model, algorithm_name), rows in sorted(groups.items()):
        summary = {"mobility_model": mobility_model, "algorithm": algorithm_name, "n": len(rows)}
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


def bootstrap_ci(diffs, rng, num_resamples=BOOTSTRAP_RESAMPLES, ci=0.95):
    diffs = np.asarray(diffs, dtype=float)
    n = len(diffs)
    indices = rng.integers(0, n, size=(num_resamples, n))
    resampled_means = diffs[indices].mean(axis=1)
    lower = float(np.percentile(resampled_means, (1 - ci) / 2 * 100))
    upper = float(np.percentile(resampled_means, (1 + ci) / 2 * 100))
    return lower, upper


def run_stats(raw_rows):
    by_key = {(r["mobility_model"], r["algorithm"], r["seed"]): r for r in raw_rows}
    rng = np.random.default_rng(BOOTSTRAP_SEED)

    rows = []
    for mobility_model in MOBILITY_MODELS:
        for metric in RAW_METRICS:
            for algo_a, algo_b in STATS_COMPARISONS:
                values_a = [by_key[(mobility_model, algo_a, seed)][metric] for seed in SEEDS]
                values_b = [by_key[(mobility_model, algo_b, seed)][metric] for seed in SEEDS]

                row = {
                    "mobility_model": mobility_model,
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
    raw_rows = run_raw()
    save_csv(raw_rows, f"{OUT_DIR}/verified_raw.csv")

    summary_rows = summarize(raw_rows)
    save_csv(summary_rows, f"{OUT_DIR}/verified_summary.csv")

    stats_rows = run_stats(raw_rows)
    save_csv(stats_rows, f"{OUT_DIR}/verified_stats.csv")

    overhead = {(r["mobility_model"], r["algorithm"]): r["signaling_overhead_mean"] for r in summary_rows}
    hit_ratio = {(r["mobility_model"], r["algorithm"]): r["paging_hit_ratio_mean"] for r in summary_rows}

    print("[G-2] verified 비교 완료 (3모델 x 5변형 x 30시드)")
    for mobility_model in MOBILITY_MODELS:
        print(
            f"  {mobility_model}: improved={overhead[(mobility_model,'improved')]:.0f} "
            f"ai_verified={overhead[(mobility_model,'ai_verified')]:.0f}(hit={hit_ratio[(mobility_model,'ai_verified')]:.2f}) "
            f"ai_v2_verified={overhead[(mobility_model,'ai_v2_verified')]:.0f}(hit={hit_ratio[(mobility_model,'ai_v2_verified')]:.2f})"
        )
    print(f"  저장: {OUT_DIR}/verified_raw.csv, verified_summary.csv, verified_stats.csv")


if __name__ == "__main__":
    main()
