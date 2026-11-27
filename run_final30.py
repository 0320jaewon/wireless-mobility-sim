import csv
import os
import statistics
import sys

import numpy as np
from scipy import stats

from run_experiment import DEFAULT_CONFIG
from run_ai_v2_comparison import run_variant_single, RAW_METRICS


MOBILITY_MODELS = ["random_walk", "random_waypoint", "manhattan_grid"]
ALGORITHMS = ["baseline", "improved", "ai", "ai_v2"]
SEEDS = list(range(42, 72))

VERIFY_SEEDS = list(range(42, 52))
VERIFY_ALGORITHMS = ["baseline", "improved", "ai"]
VERIFY_METRICS = [
    "ho_count", "ping_pong_ratio", "lu_count", "paging_count",
    "signaling_overhead", "call_drop_approx",
    "session_reset_count", "session_continuity_rate",
]

OUT_DIR = "results/07_final"
EXISTING_FINAL_RAW = "results/05_raw_data/final_raw.csv"

BOOTSTRAP_RESAMPLES = 10000
BOOTSTRAP_SEED = 20261128

STATS_COMPARISONS = [
    ("baseline", "improved"),
    ("improved", "ai"),
    ("improved", "ai_v2"),
    ("ai", "ai_v2"),
]


def load_existing_final_raw():
    with open(EXISTING_FINAL_RAW, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {(r["mobility_model"], r["algorithm"], int(r["seed"])): r for r in rows}


def verify_against_existing():
    existing = load_existing_final_raw()
    mismatches = []
    for mobility_model in MOBILITY_MODELS:
        for algorithm_name in VERIFY_ALGORITHMS:
            for seed in VERIFY_SEEDS:
                config = dict(DEFAULT_CONFIG)
                config["mobility_model"] = mobility_model
                result = run_variant_single(algorithm_name, config, seed)
                existing_row = existing[(mobility_model, algorithm_name, seed)]

                for metric in VERIFY_METRICS:
                    new_value = result[metric]
                    old_raw = existing_row[metric]
                    if old_raw in ("", None):
                        continue
                    old_value = float(old_raw)
                    if abs(new_value - old_value) > 1e-9:
                        mismatches.append((mobility_model, algorithm_name, seed, metric, new_value, old_value))
    return mismatches


def run_raw():
    raw_rows = []
    for mobility_model in MOBILITY_MODELS:
        for algorithm_name in ALGORITHMS:
            for seed in SEEDS:
                config = dict(DEFAULT_CONFIG)
                config["mobility_model"] = mobility_model
                result = run_variant_single(algorithm_name, config, seed)

                row = {"mobility_model": mobility_model, "algorithm": algorithm_name, "seed": seed}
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
    mismatches = verify_against_existing()
    if mismatches:
        print(f"[F단계] 중단: 시드42-51 기존 final_raw.csv와 불일치 {len(mismatches)}건")
        for m in mismatches[:10]:
            print(f"  {m}")
        sys.exit(1)
    print("[F단계] 검증 통과: 시드42-51 결과가 기존 final_raw.csv와 완전히 일치")

    raw_rows = run_raw()
    save_csv(raw_rows, f"{OUT_DIR}/final30_raw.csv")

    summary_rows = summarize(raw_rows)
    save_csv(summary_rows, f"{OUT_DIR}/final30_summary.csv")

    stats_rows = run_stats(raw_rows)
    save_csv(stats_rows, f"{OUT_DIR}/final30_stats.csv")

    num_tests = sum(1 for r in stats_rows if r["note"] not in ("constant_diff", "not_applicable"))
    sig_count = sum(1 for r in stats_rows if r["significant_bonferroni"] is True)
    print(f"[F단계] 30시드 확대 완료 (3모델 x 4알고리즘 x 30시드), t-검정 {num_tests}건 중 Bonferroni 보정 후 유의 {sig_count}건")
    print(f"  저장: {OUT_DIR}/final30_raw.csv, final30_summary.csv, final30_stats.csv")


if __name__ == "__main__":
    main()
