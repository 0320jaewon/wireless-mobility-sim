from simulator.ai_v2 import AIv2Algorithm
from simulator.paging_utils import RegisteredLocationMixin


MAX_ROLLOUT_STEPS = 20


class AIRolloutRegisteredAlgorithm(RegisteredLocationMixin, AIv2Algorithm):
    def __init__(self, *args, fallback="ring", **kwargs):
        kwargs["predictor_order"] = "zero"
        super().__init__(*args, **kwargs)
        self.fallback = fallback
        self.registered_cell = {}
        self.last_registration_timestep = {}
        self.ho_count_by_node = {}

    def init_node(self, node):
        super().init_node(node)
        self._init_registered(node)
        self.ho_count_by_node[node.node_id] = 0

    def step_handover(self, node, topology, timestep):
        happened = super().step_handover(node, topology, timestep)
        if happened:
            self.ho_count_by_node[node.node_id] = self.ho_count_by_node.get(node.node_id, 0) + 1
        return happened

    def step_lm(self, node, timestep):
        happened = super().step_lm(node, timestep)
        if happened:
            self._update_registered(node, timestep)
        return happened

    def _transition_probs(self, node_id, cell):
        node_transitions = self.predictor.transitions.get(node_id)
        if not node_transitions:
            return None
        counts = node_transitions.get(cell)
        if not counts:
            return None
        total = sum(counts.values())
        return {next_cell: count / total for next_cell, count in counts.items()}

    def _rollout_distribution(self, node_id, start_cell, steps):
        distribution = {start_cell: 1.0}
        for _ in range(steps):
            next_distribution = {}
            for cell, prob in distribution.items():
                probs = self._transition_probs(node_id, cell)
                if probs is None:
                    next_distribution[cell] = next_distribution.get(cell, 0.0) + prob
                    continue
                for next_cell, p in probs.items():
                    next_distribution[next_cell] = next_distribution.get(next_cell, 0.0) + prob * p
            distribution = next_distribution
        return distribution

    def trigger_paging(self, node, topology, timestep):
        node_id = node.node_id
        registered = self.registered_cell[node_id]

        if self._transition_probs(node_id, registered) is None:
            return self._page_with_ring_search(
                node, topology, timestep, registered, start_radius=1, fallback=self.fallback
            )

        elapsed = timestep - self.last_registration_timestep[node_id]
        ho_rate = (self.ho_count_by_node.get(node_id, 0) / timestep) if timestep > 0 else 0.0
        k = max(1, min(MAX_ROLLOUT_STEPS, round(elapsed * ho_rate)))

        distribution = self._rollout_distribution(node_id, registered, k)
        center = max(distribution.items(), key=lambda item: (item[1], -item[0]))[0]

        return self._page_with_ring_search(
            node, topology, timestep, center, start_radius=1, fallback=self.fallback
        )
