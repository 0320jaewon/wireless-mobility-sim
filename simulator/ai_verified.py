from simulator.ai_predictor import AIAlgorithm
from simulator.ai_v2 import AIv2Algorithm


def _cells_within_radius(topology, center_cell, radius):
    visited = {center_cell}
    frontier = {center_cell}
    for _ in range(radius):
        next_frontier = set()
        for cell_id in frontier:
            next_frontier.update(topology.get_neighbors(cell_id))
        next_frontier -= visited
        visited.update(next_frontier)
        frontier = next_frontier
    return visited


def _verified_trigger_paging(algorithm, node, topology, timestep):
    cells = algorithm.get_paging_cells(node, topology)
    hit = node.cell_id in cells
    result_cells = cells
    retry_cell_count = 0
    if not hit:
        result_cells = topology.all_cell_ids()
        retry_cell_count = len(result_cells)

    algorithm.paging_log.append({
        "node_id": node.node_id,
        "timestep": timestep,
        "cell_count": len(cells),
        "hit": hit,
        "retry_cell_count": retry_cell_count,
    })
    return result_cells


class AIVerifiedAlgorithm(AIAlgorithm):
    def trigger_paging(self, node, topology, timestep):
        return _verified_trigger_paging(self, node, topology, timestep)


class AIv2VerifiedAlgorithm(AIv2Algorithm):
    def __init__(self, *args, paging_radius=1, **kwargs):
        super().__init__(*args, **kwargs)
        self.paging_radius = paging_radius

    def get_paging_cells(self, node, topology):
        if self.paging_radius == "full":
            return topology.all_cell_ids()

        context = self._context(node.node_id, node.cell_id)
        predicted_cell = self.predictor.predict_next(node.node_id, context)

        if predicted_cell is None:
            if self.warm_start_cold_paging:
                center = node.cell_id
            else:
                return topology.all_cell_ids()
        else:
            center = predicted_cell

        return list(_cells_within_radius(topology, center, self.paging_radius))

    def trigger_paging(self, node, topology, timestep):
        return _verified_trigger_paging(self, node, topology, timestep)
