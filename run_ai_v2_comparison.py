import csv
import os
import random
import statistics

from scipy import stats

from run_experiment import DEFAULT_CONFIG, build_algorithm
from simulator.ai_v2 import AIv2Algorithm
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node, signal_strength
from simulator.session import SessionManager
from simulator.metrics import compute_basic_metrics, compute_session_metrics, compute_prediction_accuracy


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
SEEDS = list(range(42, 52))
OUT_DIR = "results/07_final"

AI_V2_VARIANTS = {
    "ai_v2_warm": {"warm_start_cold_paging": True, "ho_timer_predicted": 1, "predictor_order": "zero"},
    "ai_v2_timer": {"warm_start_cold_paging": False, "ho_timer_predicted": 2, "predictor_order": "zero"},
    "ai_v2": {"warm_start_cold_paging": True, "ho_timer_predicted": 2, "predictor_order": "zero"},
    "ai_v2_o1": {"warm_start_cold_paging": True, "ho_timer_predicted": 2, "predictor_order": "first"},
}
VARIANT_NAMES = ["ai"] + list(AI_V2_VARIANTS.keys())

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
]

STATS_COMPARISONS = [("ai_v2", "improved"), ("ai_v2", "ai")]


def build_variant_algorithm(variant_name, config):
    if variant_name in ("baseline", "improved", "ai"):
        return build_algorithm(variant_name, config)
    params = AI_V2_VARIANTS[variant_name]
    return AIv2Algorithm(
        ho_threshold=config["ho_threshold"],
        ho_timer=config["ho_timer"],
        ho_threshold_predicted=config["ho_threshold_predicted"],
        ho_timer_predicted=params["ho_timer_predicted"],
        lu_period=config["ai_lu_period"],
        predictor_order=params["predictor_order"],
        warm_start_cold_paging=params["warm_start_cold_paging"],
    )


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
    session_metrics = compute_session_metrics(session_manager.reset_log, len(nodes), config["num_steps"])

    prediction_log = getattr(algorithm, "prediction_log", None)
    prediction_accuracy = compute_prediction_accuracy(prediction_log) if prediction_log is not None else None

    call_count = len(algorithm.paging_log)
    if call_count:
        narrowed_count = sum(1 for e in algorithm.paging_log if e["cell_count"] < total_cells)
        narrowed_ratio = narrowed_count / call_count
        cold_start_ratio = (call_count - narrowed_count) / call_count
    else:
        narrowed_ratio = None
        cold_start_ratio = None

    result = dict(basic_metrics)
    result.update(session_metrics)
    result["prediction_accuracy"] = prediction_accuracy
    result["narrowed_ratio"] = narrowed_ratio
    result["cold_start_ratio"] = cold_start_ratio
    return result


def run_raw(variant_names):
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for variant_name in variant_names:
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


def run_stats(all_rows):
    by_key = {(r["mobility_model"], r["algorithm"], r["seed"]): r for r in all_rows}

    stats_rows = []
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
                    "note": "",
                }
                if any(v is None for v in values_a) or any(v is None for v in values_b):
                    row["note"] = "not_applicable"
                    stats_rows.append(row)
                    continue

                diffs = [a - b for a, b in zip(values_a, values_b)]
                mean_diff = statistics.mean(diffs)
                variance = statistics.pvariance(diffs)
                row["mean_diff"] = mean_diff

                if variance == 0:
                    row["note"] = "constant_diff"
                else:
                    t_stat, p_value = stats.ttest_rel(values_a, values_b)
                    row["t_statistic"] = t_stat
                    row["p_value"] = p_value
                stats_rows.append(row)
    return stats_rows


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
    raw_rows = run_raw(VARIANT_NAMES)
    save_csv(raw_rows, f"{OUT_DIR}/ai_v2_raw.csv")

    summary_rows = summarize(raw_rows)
    save_csv(summary_rows, f"{OUT_DIR}/ai_v2_summary.csv")

    improved_rows = run_raw(["improved"])
    stats_rows = run_stats(raw_rows + improved_rows)
    save_csv(stats_rows, f"{OUT_DIR}/ai_v2_stats.csv")

    overhead_summary = {
        (r["mobility_model"], r["algorithm"]): r["signaling_overhead_mean"]
        for r in summary_rows
    }
    print("[D단계] ai_v2 5종 비교 완료 (3모델 x 5변형 x 10시드)")
    print(f"  random_walk  ai={overhead_summary[('random_walk','ai')]:.0f}  ai_v2={overhead_summary[('random_walk','ai_v2')]:.0f}  ai_v2_o1={overhead_summary[('random_walk','ai_v2_o1')]:.0f}")
    print(f"  manhattan_grid  ai={overhead_summary[('manhattan_grid','ai')]:.0f}  ai_v2={overhead_summary[('manhattan_grid','ai_v2')]:.0f}")
    sig_rows = [r for r in stats_rows if r["comparison"] == "ai_v2_vs_ai" and r["metric"] == "signaling_overhead"]
    print(f"  ai_v2 vs ai signaling_overhead t-test (예시, {len(sig_rows)}건): {sig_rows[0] if sig_rows else 'N/A'}")
    print(f"  저장: {OUT_DIR}/ai_v2_raw.csv, ai_v2_summary.csv, ai_v2_stats.csv")


if __name__ == "__main__":
    main()
