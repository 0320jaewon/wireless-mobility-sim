from simulator.baseline import BaselineAlgorithm
from simulator.paging_utils import RegisteredLocationMixin


class BaselineRegisteredAlgorithm(RegisteredLocationMixin, BaselineAlgorithm):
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
        center = self.registered_cell[node.node_id]
        return self._page_with_ring_search(
            node, topology, timestep, center, start_radius=1, fallback=self.fallback
        )
