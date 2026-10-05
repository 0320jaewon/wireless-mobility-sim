import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager as fm

RAW_DIR = "results/05_raw_data"
OUT_DIR = "results/06_report_figures"
REP = {"cell_size": 1.0, "speed": 0.3, "num_nodes": 30}
KEYS = ["cell_size", "speed", "num_nodes"]
COLORS = {"baseline": "#8A8D91", "improved": "#2E5FA3"}
LABELS = {"baseline": "Baseline", "improved": "개선기법"}


def setup_font():
    path = os.environ.get("FONT_PATH")
    if path and os.path.exists(path):
        fm.fontManager.addfont(path)
    names = {f.name for f in fm.fontManager.ttflist}
    for name in ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans CJK JP"]:
        if name in names:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


def fmt(value):
    if value >= 100:
        return f"{value:.0f}"
    if value >= 1:
        return f"{value:g}"
    return f"{value:.4f}"


def load():
    results = pd.read_csv(f"{RAW_DIR}/results.csv")
    results = results[results.algorithm.isin(["baseline", "improved"])]
    single = pd.read_csv(f"{RAW_DIR}/single_run_seed42.csv").set_index("algorithm")
    return results, single


def paired(results):
    base = results[results.algorithm == "baseline"].sort_values(KEYS).reset_index(drop=True)
    imp = results[results.algorithm == "improved"].sort_values(KEYS).reset_index(drop=True)
    return base, imp


def slice_rows(results, param, fixed):
    rows = results.copy()
    for key, value in fixed.items():
        rows = rows[rows[key] == value]
    return rows.sort_values(param)


def fig_single_run(single):
    metrics = [
        ("ho_count", "HO 발생 횟수"),
        ("ping_pong_ratio", "핑퐁 HO 비율"),
        ("signaling_overhead", "시그널링 오버헤드"),
        ("call_drop_approx", "콜 드랍 근사치"),
        ("session_reset_count", "세션 재설정 횟수"),
    ]
    fig, axes = plt.subplots(1, 5, figsize=(15, 3.2))
    for ax, (col, title) in zip(axes, metrics):
        values = [single.loc["baseline", col], single.loc["improved", col]]
        bars = ax.bar(["Baseline", "개선기법"], values, color=list(COLORS.values()), width=0.55)
        ax.set_title(title, fontsize=11)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), fmt(value),
                    ha="center", va="bottom", fontsize=9)
        ax.set_ylim(0, max(values) * 1.25)
    fig.suptitle("Baseline vs 개선된 전통기법 (5×5 셀, Domain 2개, 단말기 20개, 200 timestep)", fontsize=12)
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(f"{OUT_DIR}/fig3_single_run.png", dpi=200)
    plt.close(fig)


def fig_repeated(results):
    rep = results.copy()
    for key, value in REP.items():
        rep = rep[rep[key] == value]
    rep = rep.set_index("algorithm")
    metrics = [
        ("signaling_overhead", "시그널링 오버헤드"),
        ("ping_pong_ratio", "핑퐁 HO 비율"),
        ("call_drop_approx", "콜 드랍 근사치"),
        ("session_reset_count", "세션 재설정 횟수"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
    for ax, (col, title) in zip(axes, metrics):
        means = [rep.loc["baseline", col + "_mean"], rep.loc["improved", col + "_mean"]]
        stds = [rep.loc["baseline", col + "_std"], rep.loc["improved", col + "_std"]]
        bars = ax.bar(["Baseline", "개선기법"], means, yerr=stds, capsize=5,
                      color=list(COLORS.values()), width=0.55)
        ax.set_title(title, fontsize=11)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for bar, mean in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(means) * 0.05,
                    f"{mean:.3g}", ha="center", va="bottom", fontsize=9)
        ax.set_ylim(0, max(m + s for m, s in zip(means, stds)) * 1.35)
    fig.suptitle("Baseline vs 개선된 전통기법 — 10시드 반복실험 평균±표준편차\n"
                 "(cell_size=1.0, speed=0.3, num_nodes=30)", fontsize=11)
    plt.tight_layout(rect=[0, 0, 1, 0.86])
    plt.savefig(f"{OUT_DIR}/fig5_repeated.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_sensitivity(results):
    metrics = [
        ("ping_pong_ratio", "핑퐁 HO 비율"),
        ("call_drop_approx", "콜 드랍 근사치"),
        ("session_reset_count", "세션 재설정 횟수"),
    ]
    sweeps = [
        ("cell_size", "셀 크기 (speed=0.3, 단말기 30개 고정)", {"speed": 0.3, "num_nodes": 30}),
        ("speed", "이동 속도 (cell_size=1.0, 단말기 30개 고정)", {"cell_size": 1.0, "num_nodes": 30}),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for row, (param, xlabel, fixed) in enumerate(sweeps):
        rows = slice_rows(results, param, fixed)
        for col, (metric, title) in enumerate(metrics):
            ax = axes[row][col]
            for algo in ["baseline", "improved"]:
                part = rows[rows.algorithm == algo]
                ax.errorbar(part[param], part[metric + "_mean"], yerr=part[metric + "_std"],
                            marker="o", capsize=4, color=COLORS[algo], label=LABELS[algo])
            ax.set_xlabel(xlabel, fontsize=9)
            ax.set_xticks(sorted(rows[param].unique()))
            if row == 0:
                ax.set_title(title, fontsize=11)
            if row == 0 and col == 0:
                ax.legend(fontsize=8)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
    fig.suptitle("Baseline vs 개선된 전통기법 — 파라미터별 민감도 (평균±표준편차, n=10)", fontsize=12)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(f"{OUT_DIR}/fig6_sensitivity.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_tradeoff(results):
    base, imp = paired(results)
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for k in range(len(base)):
        ax.annotate("", xy=(imp.ping_pong_ratio_mean[k], imp.call_drop_approx_mean[k]),
                    xytext=(base.ping_pong_ratio_mean[k], base.call_drop_approx_mean[k]),
                    arrowprops=dict(arrowstyle="-", color="#BBBBBB", lw=0.8))
    ax.scatter(base.ping_pong_ratio_mean, base.call_drop_approx_mean, s=36, color=COLORS["baseline"],
               label="Baseline", zorder=3)
    ax.scatter(imp.ping_pong_ratio_mean, imp.call_drop_approx_mean, s=36, color=COLORS["improved"],
               label="개선기법", zorder=3)
    ax.set_xlabel("핑퐁 HO 비율 (평균)")
    ax.set_ylabel("콜 드랍 근사치 (평균)")
    ax.set_title("27개 파라미터 조합별 핑퐁–콜 드랍 관계 (연결선: 동일 조합)", fontsize=10.5)
    ax.legend(fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/fig7_tradeoff.png", dpi=200)
    plt.close(fig)


def report_numbers(results, single):
    base, imp = paired(results)
    lines = []

    def add(text):
        lines.append(text)

    b, i = single.loc["baseline"], single.loc["improved"]
    add("[표 5] 단일 실행 (single_run_seed42.csv)")
    add(f"  HO 횟수 {b.ho_count:.0f} -> {i.ho_count:.0f} ({(1 - i.ho_count / b.ho_count) * 100:.1f}% 감소)")
    add(f"  핑퐁 비율 {b.ping_pong_ratio:.4f} -> {i.ping_pong_ratio:.4f} ({(1 - i.ping_pong_ratio / b.ping_pong_ratio) * 100:.1f}% 감소)")
    add(f"  LU {b.lu_count:.0f} -> {i.lu_count:.0f}, 페이징 {b.paging_count:.0f} / {i.paging_count:.0f}")
    add(f"  오버헤드 {b.signaling_overhead:.0f} -> {i.signaling_overhead:.0f} (차이 {b.signaling_overhead - i.signaling_overhead:.0f}, LU 차이 {b.lu_count - i.lu_count:.0f})")
    add(f"  콜 드랍 {b.call_drop_approx:.4f} -> {i.call_drop_approx:.4f}, 세션 재설정 {b.session_reset_count:.0f} -> {i.session_reset_count:.0f}")

    rep = results.copy()
    for key, value in REP.items():
        rep = rep[rep[key] == value]
    rep = rep.set_index("algorithm")
    add("[그림 5] 대표 조합 10시드 평균±표준편차")
    for metric in ["signaling_overhead", "ping_pong_ratio", "call_drop_approx", "session_reset_count"]:
        add(f"  {metric}: baseline {rep.loc['baseline', metric + '_mean']:.4g}±{rep.loc['baseline', metric + '_std']:.3g}"
            f" / improved {rep.loc['improved', metric + '_mean']:.4g}±{rep.loc['improved', metric + '_std']:.3g}")

    add("[그림 6] 민감도 (평균)")
    for param, fixed in [("cell_size", {"speed": 0.3, "num_nodes": 30}), ("speed", {"cell_size": 1.0, "num_nodes": 30})]:
        rows = slice_rows(results, param, fixed)
        for metric in ["signaling_overhead", "ping_pong_ratio", "call_drop_approx", "session_reset_count"]:
            for algo in ["baseline", "improved"]:
                part = rows[rows.algorithm == algo]
                values = ", ".join(f"{x}:{y:.4g}" for x, y in zip(part[param], part[metric + "_mean"]))
                add(f"  {param} 스윕 {metric} {algo}: {values}")

    add("[그림 7] 27개 조합")
    add(f"  핑퐁 개선>baseline 조합 수: {(imp.ping_pong_ratio_mean > base.ping_pong_ratio_mean).sum()}")
    add(f"  핑퐁 평균 {base.ping_pong_ratio_mean.mean():.4f} -> {imp.ping_pong_ratio_mean.mean():.4f}"
        f" ({(1 - imp.ping_pong_ratio_mean.mean() / base.ping_pong_ratio_mean.mean()) * 100:.1f}% 감소)")
    diff = imp.call_drop_approx_mean - base.call_drop_approx_mean
    add(f"  콜 드랍 차이 평균 {diff.mean():.4f}, 최대 {diff.max():.4f}, 음수 조합 수 {(diff < 0).sum()}")
    add(f"  세션 재설정 감소 조합 수: {(imp.session_reset_count_mean < base.session_reset_count_mean).sum()} / {len(base)}")
    by_cell = results.groupby(["cell_size", "algorithm"]).call_drop_approx_mean.mean().round(4)
    add(f"  셀 크기별 콜 드랍 평균: {by_cell.to_dict()}")
    for algo in ["baseline", "improved"]:
        for n in sorted(results.num_nodes.unique()):
            part = results[(results.algorithm == algo) & (results.num_nodes == n)]
            add(f"  오버헤드 {algo} num_nodes={n}: 최소 {part.signaling_overhead_mean.min():.1f}, 최대 {part.signaling_overhead_mean.max():.1f}")

    text = "\n".join(lines)
    with open(f"{OUT_DIR}/report_numbers.txt", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


def main():
    setup_font()
    os.makedirs(OUT_DIR, exist_ok=True)
    results, single = load()
    fig_single_run(single)
    fig_repeated(results)
    fig_sensitivity(results)
    fig_tradeoff(results)
    report_numbers(results, single)
    print(f"saved figures to {OUT_DIR}")


if __name__ == "__main__":
    main()
