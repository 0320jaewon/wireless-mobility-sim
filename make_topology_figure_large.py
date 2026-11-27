import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

from visualize_topology import CELL_SIZE, DOMAIN_COLORS, NODE_COLORS, hexagon_vertices, shared_edge, run_and_collect


def plot_topology_large(topology, paths, ho_log, out_path):
    fig, ax = plt.subplots(figsize=(8, 8))

    for cell in topology.cells.values():
        vertices = hexagon_vertices(cell.x, cell.y, CELL_SIZE)
        polygon = Polygon(
            vertices, closed=True,
            facecolor=DOMAIN_COLORS[cell.domain_id], edgecolor="gray", linewidth=1.5, zorder=1,
        )
        ax.add_patch(polygon)
        ax.text(cell.x, cell.y, str(cell.cell_id), ha="center", va="center", fontsize=16, fontweight="bold", zorder=3)

    drawn_pairs = set()
    for cell in topology.cells.values():
        cell_vertices = hexagon_vertices(cell.x, cell.y, CELL_SIZE)
        for neighbor_id in cell.neighbor_ids:
            neighbor = topology.get_cell(neighbor_id)
            pair = tuple(sorted((cell.cell_id, neighbor_id)))
            if neighbor.domain_id == cell.domain_id or pair in drawn_pairs:
                continue
            drawn_pairs.add(pair)
            neighbor_vertices = hexagon_vertices(neighbor.x, neighbor.y, CELL_SIZE)
            edge = shared_edge(cell_vertices, neighbor_vertices)
            if len(edge) == 2:
                xs = [p[0] for p in edge]
                ys = [p[1] for p in edge]
                ax.plot(xs, ys, color="red", linewidth=4, zorder=2)

    for i, (node_id, path) in enumerate(paths.items()):
        color = NODE_COLORS[i % len(NODE_COLORS)]
        xs = [p[0] for p in path]
        ys = [p[1] for p in path]
        ax.plot(xs, ys, color=color, linewidth=2.0, alpha=0.85, zorder=4, label=f"node {node_id} path")
        ax.scatter([xs[0]], [ys[0]], color=color, marker="o", s=160, zorder=5, edgecolor="black", linewidth=1.5)
        ax.scatter([xs[-1]], [ys[-1]], color=color, marker="s", s=160, zorder=5, edgecolor="black", linewidth=1.5)

    ho_xs, ho_ys = [], []
    for event in ho_log:
        node_id = event["node_id"]
        timestep = event["timestep"]
        pos = paths[node_id][timestep + 1]
        ho_xs.append(pos[0])
        ho_ys.append(pos[1])
    if ho_xs:
        ax.scatter(ho_xs, ho_ys, color="black", marker="x", s=180, linewidth=2.5, zorder=6, label="HO event")

    ax.set_aspect("equal")
    ax.set_title("5x5 hex grid, Domain boundary(red), node path, HO events(x)", fontsize=18)
    ax.set_xlabel("x", fontsize=15)
    ax.set_ylabel("y", fontsize=15)
    ax.tick_params(axis="both", labelsize=12)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=13)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    topology, paths, ho_log = run_and_collect()
    out_path = "results/03_special_analysis/topology_visualization_large.png"
    plot_topology_large(topology, paths, ho_log, out_path)
    print(f"saved {out_path} (HO events: {len(ho_log)})")


if __name__ == "__main__":
    main()
