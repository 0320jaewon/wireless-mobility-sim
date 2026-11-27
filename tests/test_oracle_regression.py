from run_experiment import DEFAULT_CONFIG
from run_ai_v2_comparison import run_variant_single


def test_oracle_regression_random_walk_seed42():
    config = dict(DEFAULT_CONFIG)
    expected = {"baseline": 5080, "improved": 4880, "ai": 4663, "ai_v2": 962}
    for name, expected_overhead in expected.items():
        result = run_variant_single(name, config, 42)
        assert result["signaling_overhead"] == expected_overhead


def test_paging_count_identical_across_algorithms_same_seed():
    config = dict(DEFAULT_CONFIG)
    paging_counts = {
        name: run_variant_single(name, config, 42)["paging_count"]
        for name in ["baseline", "improved", "ai", "ai_v2"]
    }
    assert len(set(paging_counts.values())) == 1
