import csv
import os
import random

from run_experiment import DEFAULT_CONFIG, build_algorithm
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node, signal_strength
from simulator.session import SessionManager
from simulator.metrics import compute_basic_metrics, compute_session_metrics


OUTPUT_PATH = "results/05_raw_data/single_run_seed42.csv"
COLUMNS = [
    "algorithm",
    "ho_count",
    "ping_pong_ratio",
    "lu_count",
    "paging_count",
    "signaling_overhead",
    "call_drop_approx",
    "session_reset_count",
    "session_continuity_rate",
]


def run_single_with_domain_ho(config, seed):
    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = build_algorithm(config["algorithm"], config)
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
        algorithm.lu_log,
        algorithm.paging_log,
        algorithm.ho_log,
        signal_log,
        config["drop_threshold"],
        pingpong_window=config["pingpong_window"],
    )
    session_metrics = compute_session_metrics(session_manager.reset_log, len(nodes), config["num_steps"])

    domain_change_ho_count = sum(
        1 for event in algorithm.ho_log if event["from_domain"] != event["to_domain"]
    )

    result = {"algorithm": config["algorithm"]}
    result.update(basic_metrics)
    result.update(session_metrics)
    result["domain_change_ho_count"] = domain_change_ho_count
    return result


def main():
    seed = 42
    rows = []
    for algorithm_name in ["baseline", "improved"]:
        config = dict(DEFAULT_CONFIG)
        config["algorithm"] = algorithm_name
        config["num_nodes"] = 20

        result = run_single_with_domain_ho(config, seed)
        rows.append(result)

        match = result["domain_change_ho_count"] == result["session_reset_count"]
        print(
            f"{algorithm_name}: domain_change_ho_count={result['domain_change_ho_count']}, "
            f"session_reset_count={result['session_reset_count']}, match={match}"
        )

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({col: row[col] for col in COLUMNS})

    print(f"saved {len(rows)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
