import csv
import os

from scalability_benchmark import ALGORITHMS, NODE_COUNTS, benchmark


def save_csv(timings, path):
    rows = []
    for algorithm in ALGORITHMS:
        for num_nodes, elapsed in zip(NODE_COUNTS, timings[algorithm]):
            rows.append({
                "algorithm": algorithm,
                "num_nodes": num_nodes,
                "mean_elapsed_seconds": elapsed,
            })

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["algorithm", "num_nodes", "mean_elapsed_seconds"])
        writer.writeheader()
        writer.writerows(rows)


def main():
    timings = benchmark()
    out_path = "results/04_validation/scalability_benchmark.csv"
    save_csv(timings, out_path)
    print(f"saved {out_path}")


if __name__ == "__main__":
    main()
