from simulator.ai_predictor import AIAlgorithm
from simulator.paging_utils import RegisteredLocationMixin


class AIRegisteredAlgorithm(RegisteredLocationMixin, AIAlgorithm):
    def __init__(self, *args, fallback="ring", **kwargs):
        super().__init__(*args, **kwargs)
        self.fallback = fallback
        self.registered_cell = {}
        self.last_registration_timestep = {}

    def init_node(self, node):
        super().init_node(node)
        self._init_registered(node)

    def step_lm(self, node, timestep):
        happened = super().step_lm(node, timestep)
        if happened:
            self._update_registered(node, timestep)
        return happened

    def trigger_paging(self, node, topology, timestep):
        node_id = node.node_id
        registered = self.registered_cell[node_id]
        context = self._context(node_id, registered)
        predicted_cell = self.predictor.predict_next(node_id, context)

        if predicted_cell is None:
            total_cells = topology.all_cell_ids()
            actual_cell = node.cell_id
            self.paging_log.append({
                "node_id": node_id,
                "timestep": timestep,
                "cell_count": len(total_cells),
                "total_cell_count": len(total_cells),
                "rings_expanded": 0,
                "first_try_hit": actual_cell in total_cells,
            })
            self._update_registered(node, timestep)
            return total_cells

        return self._page_with_ring_search(
            node, topology, timestep, predicted_cell, start_radius=1, fallback=self.fallback
        )
