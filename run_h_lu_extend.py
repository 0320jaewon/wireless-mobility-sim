import csv
import os
import statistics
import sys

from run_experiment import DEFAULT_CONFIG
from run_h_registered_experiment import run_registered_single, OUT_DIR


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
SEEDS = list(range(42, 72))
LU_PERIODS = [160, 320]
ALGORITHMS = ["baseline_registered", "improved_registered", "ai_v2_registered", "ai_rollout_registered"]

REGRESSION_EXPECTED = {
    "baseline_registered": 978,
    "improved_registered": 974,
    "ai_v2_registered": 967,
    "ai_rollout_registered": 967,
}

LU_SWEEP_COLUMNS = [
    "mobility_model", "algorithm", "lu_period",
    "signaling_overhead_mean", "signaling_overhead_std",
    "lu_cost_mean", "paging_cost_mean",
    "first_try_hit_ratio_mean", "avg_rings_expanded_mean",
]


def regression_check():
    config = dict(DEFAULT_CONFIG)
    config["mobility_model"] = "random_walk"

    ok = True
    for name, expected in REGRESSION_EXPECTED.items():
        result = run_registered_single(name, config, 42, lu_period=20, fallback="ring")
        status = "OK" if result["signaling_overhead"] == expected else "MISMATCH"
        if result["signaling_overhead"] != expected:
            ok = False
        print(f"[regression] {name:24} overhead={result['signaling_overhead']} (expected {expected}) {status}")
    return ok


def run_raw():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for lu_period in LU_PERIODS:
            for algorithm_name in ALGORITHMS:
                for seed in SEEDS:
                    config = dict(DEFAULT_CONFIG)
                    config["mobility_model"] = mobility_model
                    result = run_registered_single(algorithm_name, config, seed, lu_period, fallback="ring")
                    raw_rows.append({
                        "mobility_model": mobility_model,
                        "algorithm": algorithm_name,
                        "lu_period": lu_period,
                        "seed": seed,
                        "signaling_overhead": result["signaling_overhead"],
                        "lu_cost": result["lu_cost"],
                        "paging_cost": result["paging_cost"],
                        "first_try_hit_ratio": result["first_try_hit_ratio"],
                        "avg_rings_expanded": result["avg_rings_expanded"],
                    })
    return raw_rows


def summarize(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["algorithm"], row["lu_period"])
        groups.setdefault(key, []).append(row)

    metrics = ["signaling_overhead", "lu_cost", "paging_cost", "first_try_hit_ratio", "avg_rings_expanded"]
    summary_rows = []
    for (mobility_model, algorithm_name, lu_period), rows in sorted(groups.items()):
        summary = {"mobility_model": mobility_model, "algorithm": algorithm_name, "lu_period": lu_period}
        for metric in metrics:
            values = [r[metric] for r in rows if r[metric] is not None]
            summary[f"{metric}_mean"] = statistics.mean(values) if values else None
            summary[f"{metric}_std"] = (statistics.stdev(values) if len(values) > 1 else 0.0) if values else None
        summary_rows.append(summary)
    return summary_rows


def load_existing_lu_sweep():
    with open(f"{OUT_DIR}/lu_sweep.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["lu_period"] = int(row["lu_period"])
        for key in [
            "signaling_overhead_mean", "signaling_overhead_std", "lu_cost_mean",
            "paging_cost_mean", "first_try_hit_ratio_mean", "avg_rings_expanded_mean",
        ]:
            row[key] = float(row[key]) if row[key] not in ("", None) else None
    return [row for row in rows if row["algorithm"] in ALGORITHMS]


def save_csv(rows, path):
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def find_optimum(all_rows):
    groups = {}
    for row in all_rows:
        key = (row["mobility_model"], row["algorithm"])
        groups.setdefault(key, []).append(row)

    optimum_rows = []
    for (mobility_model, algorithm_name), rows in sorted(groups.items()):
        best = min(rows, key=lambda r: r["signaling_overhead_mean"])
        optimum_rows.append({
            "mobility_model": mobility_model,
            "algorithm": algorithm_name,
            "best_lu_period": best["lu_period"],
            "min_signaling_overhead": round(best["signaling_overhead_mean"], 1),
        })
    return optimum_rows


def main():
    if not regression_check():
        print("[LU확장] 회귀 검사 실패 — 중단")
        sys.exit(1)

    raw_rows = run_raw()
    summary_rows = summarize(raw_rows)

    ext_rows = [{col: r[col] for col in LU_SWEEP_COLUMNS} for r in summary_rows]
    ext_rows.sort(key=lambda r: (r["mobility_model"], r["algorithm"], r["lu_period"]))
    save_csv(ext_rows, f"{OUT_DIR}/lu_sweep_ext.csv")

    existing_rows = load_existing_lu_sweep()
    all_rows = existing_rows + ext_rows
    optimum_rows = find_optimum(all_rows)

    print(f"[LU확장] 완료: lu_sweep_ext.csv {len(ext_rows)}행 저장")
    print("[LU확장] 이동모델별 알고리즘 최적 LU 주기 (기존 5/10/20/40/80 + 신규 160/320 전체 기준)")
    for row in optimum_rows:
        print(
            f"  {row['mobility_model']:16} {row['algorithm']:24} "
            f"best_lu={row['best_lu_period']:4} overhead={row['min_signaling_overhead']}"
        )

    random_walk_rows = [r for r in optimum_rows if r["mobility_model"] == "random_walk"]
    in_ext_range = [r for r in random_walk_rows if r["best_lu_period"] in LU_PERIODS]
    print(f"[질문] random_walk에서 최적 LU가 160/320 안에 있는 알고리즘: "
          f"{[r['algorithm'] for r in in_ext_range] if in_ext_range else '없음'}")


if __name__ == "__main__":
    main()
