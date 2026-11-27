import csv
import os
import random
import statistics

from run_experiment import DEFAULT_CONFIG, build_algorithm, run_single
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node
from simulator.session import SessionManager


MOBILITY_MODEL = "random_walk"
SEEDS = list(range(42, 52))

VARIANTS = [
    {"label": "baseline_lu10", "algorithm": "baseline", "lu_period": 10, "config_key": "lu_period"},
    {"label": "improved_lu10", "algorithm": "improved", "lu_period": 10, "config_key": "improved_lu_period"},
    {"label": "improved_lu20", "algorithm": "improved", "lu_period": 20, "config_key": "improved_lu_period"},
    {"label": "ai_lu10", "algorithm": "ai", "lu_period": 10, "config_key": "ai_lu_period"},
    {"label": "ai_lu20", "algorithm": "ai", "lu_period": 20, "config_key": "ai_lu_period"},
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
]

OUT_DIR = "results/05_raw_data"


def run_ablation():
    raw_rows = []
    for variant in VARIANTS:
        for seed in SEEDS:
            config = dict(DEFAULT_CONFIG)
            config["algorithm"] = variant["algorithm"]
            config["mobility_model"] = MOBILITY_MODEL
            config[variant["config_key"]] = variant["lu_period"]
            result = run_single(config, seed)

            row = {
                "variant": variant["label"],
                "algorithm": variant["algorithm"],
                "lu_period": variant["lu_period"],
                "seed": seed,
            }
            for metric in RAW_METRICS:
                row[metric] = result.get(metric)
            raw_rows.append(row)
    return raw_rows


def summarize_ablation(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["variant"], row["algorithm"], row["lu_period"])
        groups.setdefault(key, []).append(row)

    summary_rows = []
    for (variant, algorithm_name, lu_period), rows in sorted(groups.items(), key=lambda kv: kv[0][0]):
        summary = {
            "variant": variant,
            "algorithm": algorithm_name,
            "lu_period": lu_period,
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


OVERHEAD_ALGORITHMS = ["baseline", "improved", "ai"]
OVERHEAD_METRICS = [
    "lu_count",
    "call_count",
    "paging_message_sum",
    "avg_paging_cells_per_call",
    "narrowed_ratio",
    "cold_start_ratio",
]


def run_single_with_paging_breakdown(config, seed):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_algorithm(config["algorithm"], config)
    session_manager = SessionManager()
    for node in nodes:
        algorithm.init_node(node)
        session_manager.init_session(node)

    for timestep in range(config["num_steps"]):
        for node in nodes:
            step_node(node, topology, rng, model=config["mobility_model"])
            algorithm.step_handover(node, topology, timestep)
            algorithm.step_lm(node, timestep)
            if rng.random() < config["call_arrival_prob"]:
                algorithm.trigger_paging(node, topology, timestep)
            session_manager.update(node, timestep)

    total_cells = len(topology.all_cell_ids())
    call_count = len(algorithm.paging_log)
    paging_message_sum = sum(event["cell_count"] for event in algorithm.paging_log)

    result = {
        "algorithm": config["algorithm"],
        "seed": seed,
        "lu_count": len(algorithm.lu_log),
        "call_count": call_count,
        "paging_message_sum": paging_message_sum,
        "avg_paging_cells_per_call": (paging_message_sum / call_count) if call_count else None,
        "narrowed_ratio": None,
        "cold_start_ratio": None,
    }

    if config["algorithm"] == "ai" and call_count:
        narrowed_count = sum(1 for e in algorithm.paging_log if e["cell_count"] < total_cells)
        cold_start_count = sum(1 for e in algorithm.paging_log if e["cell_count"] == total_cells)
        result["narrowed_ratio"] = narrowed_count / call_count
        result["cold_start_ratio"] = cold_start_count / call_count

    return result


def run_overhead_breakdown():
    raw_rows = []
    for algorithm_name in OVERHEAD_ALGORITHMS:
        for seed in SEEDS:
            config = dict(DEFAULT_CONFIG)
            config["algorithm"] = algorithm_name
            config["mobility_model"] = MOBILITY_MODEL
            raw_rows.append(run_single_with_paging_breakdown(config, seed))
    return raw_rows


def summarize_overhead(raw_rows):
    groups = {}
    for row in raw_rows:
        groups.setdefault(row["algorithm"], []).append(row)

    summary_rows = []
    for algorithm_name in OVERHEAD_ALGORITHMS:
        rows = groups[algorithm_name]
        summary = {"algorithm": algorithm_name, "n": len(rows)}
        for metric in OVERHEAD_METRICS:
            values = [r[metric] for r in rows if r[metric] is not None]
            if values:
                summary[f"{metric}_mean"] = statistics.mean(values)
                summary[f"{metric}_std"] = statistics.stdev(values) if len(values) > 1 else 0.0
            else:
                summary[f"{metric}_mean"] = None
                summary[f"{metric}_std"] = None
        summary_rows.append(summary)
    return summary_rows


def save_csv(rows, path):
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_first_lines(path, n=5):
    print(f"--- {path} (first {n} lines) ---")
    with open(path, encoding="utf-8") as f:
        for _ in range(n):
            line = f.readline()
            if not line:
                break
            print(line.rstrip())
    print()


def main():
    raw_rows = run_ablation()
    save_csv(raw_rows, f"{OUT_DIR}/ablation_lu_raw.csv")

    summary_rows = summarize_ablation(raw_rows)
    save_csv(summary_rows, f"{OUT_DIR}/ablation_lu.csv")

    print_first_lines(f"{OUT_DIR}/ablation_lu_raw.csv")
    print_first_lines(f"{OUT_DIR}/ablation_lu.csv")

    overhead_raw = run_overhead_breakdown()
    overhead_summary = summarize_overhead(overhead_raw)
    save_csv(overhead_summary, f"{OUT_DIR}/ablation_overhead.csv")
    print_first_lines(f"{OUT_DIR}/ablation_overhead.csv")


if __name__ == "__main__":
    main()
