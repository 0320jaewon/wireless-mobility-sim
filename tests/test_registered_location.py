from simulator.baseline_registered import BaselineRegisteredAlgorithm
from simulator.mobility import MobileNode
from simulator.topology import create_hex_grid, assign_domains


def _make_topology():
    topology = create_hex_grid(rows=5, cols=5, cell_size=1.0)
    assign_domains(topology, num_domains=2)
    return topology


def test_registered_cell_not_updated_by_ho_alone():
    topology = _make_topology()
    algorithm = BaselineRegisteredAlgorithm(ho_threshold=5.0, lu_period=1000)

    node = MobileNode(0, x=0.0, y=0.0, speed=0.3, cell_id=12, domain_id=0)
    algorithm.init_node(node)
    assert algorithm.registered_cell[0] == 12

    node.cell_id = 13
    assert algorithm.registered_cell[0] == 12


def test_registered_cell_updated_by_lu_success():
    topology = _make_topology()
    algorithm = BaselineRegisteredAlgorithm(ho_threshold=5.0, lu_period=5)

    node = MobileNode(0, x=0.0, y=0.0, speed=0.3, cell_id=12, domain_id=0)
    algorithm.init_node(node)

    node.cell_id = 13
    algorithm.step_lm(node, timestep=5)
    assert algorithm.registered_cell[0] == 13


def test_registered_cell_updated_by_paging_success():
    topology = _make_topology()
    algorithm = BaselineRegisteredAlgorithm(ho_threshold=5.0, lu_period=1000)

    node = MobileNode(0, x=0.0, y=0.0, speed=0.3, cell_id=12, domain_id=0)
    algorithm.init_node(node)

    node.cell_id = 13
    algorithm.trigger_paging(node, topology, timestep=1)
    assert algorithm.registered_cell[0] == 13


def test_expanding_ring_search_always_hits():
    topology = _make_topology()
    algorithm = BaselineRegisteredAlgorithm(ho_threshold=5.0, lu_period=1000)

    node = MobileNode(0, x=0.0, y=0.0, speed=0.3, cell_id=24, domain_id=0)
    algorithm.init_node(node)
    algorithm.registered_cell[0] = 0

    returned_cells = algorithm._page_with_ring_search(
        node, topology, timestep=0, center_cell=0, start_radius=1
    )
    assert node.cell_id in returned_cells
    assert algorithm.paging_log[-1]["first_try_hit"] is False
    assert algorithm.paging_log[-1]["rings_expanded"] > 0
