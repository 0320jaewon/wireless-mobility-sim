def cells_within_radius(topology, center_cell, radius):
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


class RegisteredLocationMixin:
    def _init_registered(self, node):
        self.registered_cell[node.node_id] = node.cell_id
        self.last_registration_timestep[node.node_id] = 0

    def _update_registered(self, node, timestep):
        self.registered_cell[node.node_id] = node.cell_id
        self.last_registration_timestep[node.node_id] = timestep

    def _page_with_ring_search(self, node, topology, timestep, center_cell, start_radius=1, fallback="ring"):
        total_cells = topology.all_cell_ids()
        actual_cell = node.cell_id

        attempts = []
        if fallback == "full":
            first_cells = list(cells_within_radius(topology, center_cell, start_radius))
            attempts.append(first_cells)
            if actual_cell not in first_cells:
                attempts.append(total_cells)
        else:
            radius = start_radius
            while True:
                cells = list(cells_within_radius(topology, center_cell, radius))
                attempts.append(cells)
                if actual_cell in cells or len(cells) >= len(total_cells):
                    break
                radius += 1

        rings_expanded = len(attempts) - 1
        first_try_hit = actual_cell in attempts[0]
        total_cell_count = sum(len(a) for a in attempts)

        self.paging_log.append({
            "node_id": node.node_id,
            "timestep": timestep,
            "cell_count": len(attempts[0]),
            "total_cell_count": total_cell_count,
            "rings_expanded": rings_expanded,
            "first_try_hit": first_try_hit,
        })

        self._update_registered(node, timestep)
        return attempts[-1]
