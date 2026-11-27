import csv
import os
import random
import statistics

from run_experiment import DEFAULT_CONFIG, build_algorithm, run_single
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node, signal_strength
from simulator.session import SessionManager


OUT_DIR = "results/05_raw_data"
MOBILITY_MODEL = "random_walk"
SEEDS = list(range(42, 52))

DESIGN_ALGORITHMS = ["improved", "ai"]
HO_TIMERS = [1, 3, 5]
HO_THRESHOLDS = [2.5, 5.0, 7.5]
DESIGN_METRICS = ["ping_pong_ratio", "call_drop_approx", "session_reset_count", "signaling_overhead"]


def run_design_sensitivity():
    raw_rows = []
    for algorithm_name in DESIGN_ALGORITHMS:
        for ho_timer in HO_TIMERS:
            for ho_threshold in HO_THRESHOLDS:
                for seed in SEEDS:
                    config = dict(DEFAULT_CONFIG)
                    config["algorithm"] = algorithm_name
                    config["mobility_model"] = MOBILITY_MODEL
                    config["ho_timer"] = ho_timer
                    config["ho_threshold"] = ho_threshold
                    result = run_single(config, seed)

                    row = {
                        "algorithm": algorithm_name,
                        "ho_timer": ho_timer,
                        "ho_threshold": ho_threshold,
                        "seed": seed,
                    }
                    for metric in DESIGN_METRICS:
                        row[metric] = result.get(metric)
                    raw_rows.append(row)
    return raw_rows


def summarize_design_sensitivity(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["algorithm"], row["ho_timer"], row["ho_threshold"])
        groups.setdefault(key, []).append(row)

    summary_rows = []
    for (algorithm_name, ho_timer, ho_threshold), rows in sorted(groups.items()):
        summary = {
            "algorithm": algorithm_name,
            "ho_timer": ho_timer,
            "ho_threshold": ho_threshold,
            "n": len(rows),
        }
        for metric in DESIGN_METRICS:
            values = [r[metric] for r in rows if r[metric] is not None]
            if values:
                summary[f"{metric}_mean"] = statistics.mean(values)
                summary[f"{metric}_std"] = statistics.stdev(values) if len(values) > 1 else 0.0
            else:
                summary[f"{metric}_mean"] = None
                summary[f"{metric}_std"] = None
        summary_rows.append(summary)
    return summary_rows


def run_and_get_algorithm(algorithm_name, config, seed):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_algorithm(algorithm_name, config)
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

    return algorithm


def find_most_ho_node(algorithm):
    counts = {}
    for event in algorithm.ho_log:
        counts[event["node_id"]] = counts.get(event["node_id"], 0) + 1
    if not counts:
        return None
    return max(counts.items(), key=lambda kv: kv[1])[0]


def simulate_target_node_log(algorithm_name, config, seed, target_node_id):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_algorithm(algorithm_name, config)
    session_manager = SessionManager()
    for node in nodes:
        algorithm.init_node(node)
        session_manager.init_session(node)

    log_rows = []
    for timestep in range(config["num_steps"]):
        for node in nodes:
            step_node(node, topology, rng, model=config["mobility_model"])

            if node.node_id == target_node_id:
                current_signal = signal_strength(topology.distance_to_cell(node.cell_id, node.x, node.y))
                neighbor_signals = [
                    signal_strength(topology.distance_to_cell(neighbor_id, node.x, node.y))
                    for neighbor_id in topology.get_neighbors(node.cell_id)
                ]
                best_neighbor_signal = max(neighbor_signals) if neighbor_signals else None
                ho_occurred = algorithm.step_handover(node, topology, timestep)
                log_rows.append({
                    "node_id": target_node_id,
                    "timestep": timestep,
                    "current_cell_signal": current_signal,
                    "best_neighbor_signal": best_neighbor_signal,
                    "ho_occurred": ho_occurred,
                })
            else:
                algorithm.step_handover(node, topology, timestep)

            algorithm.step_lm(node, timestep)
            if rng.random() < config["call_arrival_prob"]:
                algorithm.trigger_paging(node, topology, timestep)
            session_manager.update(node, timestep)

    return log_rows


def run_ho_log_export():
    seed = 42

    baseline_config = dict(DEFAULT_CONFIG)
    baseline_config["algorithm"] = "baseline"
    baseline_algorithm = run_and_get_algorithm("baseline", baseline_config, seed)
    target_node_id = find_most_ho_node(baseline_algorithm)

    baseline_log = simulate_target_node_log("baseline", baseline_config, seed, target_node_id)

    improved_config = dict(DEFAULT_CONFIG)
    improved_config["algorithm"] = "improved"
    improved_log = simulate_target_node_log("improved", improved_config, seed, target_node_id)

    return target_node_id, baseline_log, improved_log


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
    design_raw = run_design_sensitivity()
    design_summary = summarize_design_sensitivity(design_raw)
    design_path = f"{OUT_DIR}/design_sensitivity.csv"
    save_csv(design_summary, design_path)
    print_first_lines(design_path)

    target_node_id, baseline_log, improved_log = run_ho_log_export()
    print(f"baseline 기준 HO 최다 단말기 node_id = {target_node_id}")

    baseline_path = f"{OUT_DIR}/ho_log_baseline.csv"
    improved_path = f"{OUT_DIR}/ho_log_improved.csv"
    save_csv(baseline_log, baseline_path)
    save_csv(improved_log, improved_path)
    print_first_lines(baseline_path)
    print_first_lines(improved_path)


if __name__ == "__main__":
    main()
