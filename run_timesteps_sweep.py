import csv
import os
import statistics

from run_experiment import DEFAULT_CONFIG
from run_ai_v2_comparison import run_variant_single


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
ALGORITHMS = ["improved", "ai", "ai_v2"]
TIMESTEPS_LIST = [200, 500, 1000]
SEEDS = list(range(42, 52))

OUT_DIR = "results/07_final"


def run_sweep():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for timesteps in TIMESTEPS_LIST:
            for algorithm_name in ALGORITHMS:
                for seed in SEEDS:
                    config = dict(DEFAULT_CONFIG)
                    config["mobility_model"] = mobility_model
                    config["num_steps"] = timesteps
                    result = run_variant_single(algorithm_name, config, seed)

                    raw_rows.append({
                        "mobility_model": mobility_model,
                        "algorithm": algorithm_name,
                        "timesteps": timesteps,
                        "seed": seed,
                        "ho_count": result["ho_count"],
                        "ping_pong_ratio": result["ping_pong_ratio"],
                        "lu_count": result["lu_count"],
                        "signaling_overhead": result["signaling_overhead"],
                        "signaling_overhead_per_timestep": result["signaling_overhead"] / timesteps,
                        "narrowed_ratio": result["narrowed_ratio"],
                        "cold_start_ratio": result["cold_start_ratio"],
                    })
    return raw_rows


def add_lu_diff(raw_rows):
    by_key = {
        (r["mobility_model"], r["timesteps"], r["seed"], r["algorithm"]): r
        for r in raw_rows
    }
    for row in raw_rows:
        improved_row = by_key[(row["mobility_model"], row["timesteps"], row["seed"], "improved")]
        row["lu_count_diff_vs_improved"] = row["lu_count"] - improved_row["lu_count"]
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
    raw_rows = add_lu_diff(raw_rows)
    save_csv(raw_rows, f"{OUT_DIR}/timesteps_sweep.csv")

    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["algorithm"], row["timesteps"])
        groups.setdefault(key, []).append(row)

    print("[E단계] timesteps 스윕 완료 (3모델 x 3알고리즘 x 3timesteps x 10시드)")
    for mobility_model in MOBILITY_MODELS:
        parts = []
        for timesteps in TIMESTEPS_LIST:
            ai_rows = groups[(mobility_model, "ai", timesteps)]
            ai_v2_rows = groups[(mobility_model, "ai_v2", timesteps)]
            ai_mean = statistics.mean(r["signaling_overhead_per_timestep"] for r in ai_rows)
            ai_v2_mean = statistics.mean(r["signaling_overhead_per_timestep"] for r in ai_v2_rows)
            narrowed_mean = statistics.mean(r["narrowed_ratio"] for r in ai_rows if r["narrowed_ratio"] is not None)
            parts.append(f"t={timesteps}:ai/step={ai_mean:.2f},ai_v2/step={ai_v2_mean:.2f},ai_narrowed={narrowed_mean:.2f}")
        print(f"  {mobility_model}: " + " | ".join(parts))
    print(f"  저장: {OUT_DIR}/timesteps_sweep.csv")


if __name__ == "__main__":
    main()
