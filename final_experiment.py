import csv
import itertools
import os
import statistics

from scipy import stats

from run_experiment import DEFAULT_CONFIG, run_single


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
ALGORITHMS = ["baseline", "improved", "ai"]
SEEDS = list(range(42, 52))
PAIR_COMBINATIONS = list(itertools.combinations(ALGORITHMS, 2))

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
COMPARISON_METRICS = [m for m in RAW_METRICS if m != "prediction_accuracy"]
PREDICTOR_METRICS = ["prediction_accuracy", "ho_count", "signaling_overhead"]

OUT_DIR = "results/05_raw_data"


def run_part1():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for algorithm_name in ALGORITHMS:
            for seed in SEEDS:
                config = dict(DEFAULT_CONFIG)
                config["algorithm"] = algorithm_name
                config["mobility_model"] = mobility_model
                result = run_single(config, seed)

                row = {"mobility_model": mobility_model, "algorithm": algorithm_name, "seed": seed}
                for metric in RAW_METRICS:
                    row[metric] = result.get(metric)
                raw_rows.append(row)
    return raw_rows


def summarize_part1(raw_rows):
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


def run_part2():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for predictor_order in ["zero", "first"]:
            for seed in SEEDS:
                config = dict(DEFAULT_CONFIG)
                config["algorithm"] = "ai"
                config["mobility_model"] = mobility_model
                config["predictor_order"] = predictor_order
                result = run_single(config, seed)

                raw_rows.append({
                    "mobility_model": mobility_model,
                    "predictor_order": predictor_order,
                    "seed": seed,
                    "prediction_accuracy": result["prediction_accuracy"],
                    "ho_count": result["ho_count"],
                    "signaling_overhead": result["signaling_overhead"],
                })
    return raw_rows


def summarize_part2(raw_rows):
    groups = {}
    for row in raw_rows:
        key = (row["mobility_model"], row["predictor_order"])
        groups.setdefault(key, []).append(row)

    summary_rows = []
    for (mobility_model, predictor_order), rows in sorted(groups.items()):
        summary = {"mobility_model": mobility_model, "predictor_order": predictor_order, "n": len(rows)}
        for metric in PREDICTOR_METRICS:
            values = [r[metric] for r in rows if r[metric] is not None]
            summary[f"{metric}_mean"] = statistics.mean(values) if values else None
            summary[f"{metric}_std"] = (
                (statistics.stdev(values) if len(values) > 1 else 0.0) if values else None
            )
        summary_rows.append(summary)
    return summary_rows


def run_part3(part1_raw_rows):
    by_key = {
        (row["mobility_model"], row["algorithm"], row["seed"]): row
        for row in part1_raw_rows
    }

    stats_rows = []
    for mobility_model in MOBILITY_MODELS:
        for metric in COMPARISON_METRICS:
            for algo_a, algo_b in PAIR_COMBINATIONS:
                values_a = [by_key[(mobility_model, algo_a, seed)][metric] for seed in SEEDS]
                values_b = [by_key[(mobility_model, algo_b, seed)][metric] for seed in SEEDS]
                diffs = [a - b for a, b in zip(values_a, values_b)]
                mean_diff = statistics.mean(diffs)
                variance = statistics.pvariance(diffs)

                row = {
                    "mobility_model": mobility_model,
                    "metric": metric,
                    "comparison": f"{algo_a}_vs_{algo_b}",
                    "n": len(diffs),
                    "mean_diff": mean_diff,
                    "t_statistic": "",
                    "p_value": "",
                    "note": "",
                }
                if variance == 0:
                    row["note"] = "constant_diff"
                else:
                    t_stat, p_value = stats.ttest_rel(values_a, values_b)
                    row["t_statistic"] = t_stat
                    row["p_value"] = p_value
                stats_rows.append(row)
    return stats_rows


def run_part4(part1_raw_rows):
    ai_rows = [r for r in part1_raw_rows if r["algorithm"] == "ai"]
    zero_rows = [r for r in ai_rows if r["prediction_accuracy"] == 0.0]

    lines = []
    lines.append(f"ai 알고리즘 총 실행 수: {len(ai_rows)}")
    lines.append(f"prediction_accuracy == 0.0 인 경우 수: {len(zero_rows)}")
    lines.append("")
    lines.append("이동 모델별 집계:")
    for mobility_model in MOBILITY_MODELS:
        subset = [r for r in zero_rows if r["mobility_model"] == mobility_model]
        no_ho = sum(1 for r in subset if r["ho_count"] == 0)
        zero_with_ho = len(subset) - no_ho
        lines.append(
            f"  {mobility_model}: {len(subset)}건 (HO 없어서 계산 안 됨: {no_ho}건, "
            f"HO는 있었지만 정확도 0: {zero_with_ho}건)"
        )
    lines.append("")
    lines.append("상세 목록 (mobility_model, seed, ho_count, prediction_accuracy, reason):")
    for r in sorted(zero_rows, key=lambda r: (r["mobility_model"], r["seed"])):
        reason = "no_ho" if r["ho_count"] == 0 else "computed_zero"
        lines.append(
            f"  {r['mobility_model']:16} seed={r['seed']:>3}  ho_count={r['ho_count']:>4}  "
            f"prediction_accuracy={r['prediction_accuracy']}  reason={reason}"
        )
    return "\n".join(lines)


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
    part1_raw = run_part1()
    save_csv(part1_raw, f"{OUT_DIR}/final_raw.csv")

    part1_summary = summarize_part1(part1_raw)
    save_csv(part1_summary, f"{OUT_DIR}/final_summary.csv")

    part2_summary = summarize_part2(run_part2())
    save_csv(part2_summary, f"{OUT_DIR}/final_predictor_order.csv")

    part3_stats = run_part3(part1_raw)
    save_csv(part3_stats, f"{OUT_DIR}/final_stats.csv")

    notes_text = run_part4(part1_raw)
    notes_path = f"{OUT_DIR}/final_notes.txt"
    with open(notes_path, "w", encoding="utf-8") as f:
        f.write(notes_text + "\n")

    for path in [
        f"{OUT_DIR}/final_raw.csv",
        f"{OUT_DIR}/final_summary.csv",
        f"{OUT_DIR}/final_predictor_order.csv",
        f"{OUT_DIR}/final_stats.csv",
    ]:
        print_first_lines(path)

    print(f"--- {notes_path} ---")
    print(notes_text)


if __name__ == "__main__":
    main()
