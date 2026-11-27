import csv
import os
import random
import statistics

from run_experiment import DEFAULT_CONFIG
from simulator.ai_verified import AIv2VerifiedAlgorithm
from simulator.topology import create_hex_grid, assign_domains
from simulator.mobility import create_nodes, step_node


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
SEEDS = list(range(42, 72))
TIMESTEPS = 200
RADII = [0, 1, 2, "full"]

OUT_DIR = "results/07_final"


def run_single_radius(mobility_model, radius, seed):
    config = dict(DEFAULT_CONFIG)
    config["mobility_model"] = mobility_model
    config["num_steps"] = TIMESTEPS

    rng = random.Random(seed)
    topology = create_hex_grid(rows=config["rows"], cols=config["cols"], cell_size=config["cell_size"])
    assign_domains(topology, num_domains=config["num_domains"])
    nodes = create_nodes(topology, num_nodes=config["num_nodes"], speed=config["speed"], rng=rng)

    algorithm = AIv2VerifiedAlgorithm(
        ho_threshold=config["ho_threshold"],
        ho_timer=config["ho_timer"],
        ho_threshold_predicted=config["ho_threshold_predicted"],
        ho_timer_predicted=2,
        lu_period=config["ai_lu_period"],
        predictor_order="zero",
        warm_start_cold_paging=True,
        paging_radius=radius,
    )
    for node in nodes:
        algorithm.init_node(node)

    for timestep in range(config["num_steps"]):
        for node in nodes:
            step_node(node, topology, rng, model=config["mobility_model"])
            algorithm.step_handover(node, topology, timestep)
            algorithm.step_lm(node, timestep)
            if rng.random() < config["call_arrival_prob"]:
                algorithm.trigger_paging(node, topology, timestep)

    call_count = len(algorithm.paging_log)
    paging_messages_total = sum(
        e["cell_count"] + e.get("retry_cell_count", 0) for e in algorithm.paging_log
    )
    signaling_overhead = len(algorithm.lu_log) + paging_messages_total
    hit_count = sum(1 for e in algorithm.paging_log if e["hit"])
    retry_count = call_count - hit_count

    return {
        "mobility_model": mobility_model,
        "paging_radius": radius,
        "seed": seed,
        "call_count": call_count,
        "signaling_overhead": signaling_overhead,
        "paging_hit_ratio": (hit_count / call_count) if call_count else None,
        "retry_count": retry_count,
    }


def run_sweep():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for radius in RADII:
            for seed in SEEDS:
                raw_rows.append(run_single_radius(mobility_model, radius, seed))
    return raw_rows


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
    raw_rows = run_sweep()
    save_csv(raw_rows, f"{OUT_DIR}/paging_radius_sweep.csv")

    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["paging_radius"])
        groups.setdefault(key, []).append(row)

    print("[G-3] paging 반경 스윕 완료 (3모델 x 4반경 x 30시드, timesteps=200)")
    for mobility_model in MOBILITY_MODELS:
        parts = []
        for radius in RADII:
            rows = groups[(mobility_model, radius)]
            hit_mean = statistics.mean(r["paging_hit_ratio"] for r in rows)
            overhead_mean = statistics.mean(r["signaling_overhead"] for r in rows)
            retry_mean = statistics.mean(r["retry_count"] for r in rows)
            parts.append(f"r={radius}:hit={hit_mean:.2f},overhead={overhead_mean:.0f},retry={retry_mean:.1f}")
        print(f"  {mobility_model}: " + " | ".join(parts))
    print(f"  저장: {OUT_DIR}/paging_radius_sweep.csv")


if __name__ == "__main__":
    main()
