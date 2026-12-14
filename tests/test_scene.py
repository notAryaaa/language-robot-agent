"""Scene randomisation: reproducible and physically sensible (no PyBullet needed)."""
import numpy as np

from sim.scene import SIZES, _far_enough, sample_blocks


def test_same_seed_gives_same_scene():
    a = sample_blocks(np.random.default_rng(42))
    b = sample_blocks(np.random.default_rng(42))
    assert a == b


def test_different_seeds_give_different_scenes():
    a = sample_blocks(np.random.default_rng(1))
    b = sample_blocks(np.random.default_rng(2))
    assert a != b


def test_blocks_are_valid_for_many_seeds():
    for seed in range(200):
        blocks = sample_blocks(np.random.default_rng(seed), 3, 6)
        assert 3 <= len(blocks) <= 6
        assert len({b.color for b in blocks}) == len(blocks)      # colours are unique
        assert all(b.size <= max(SIZES.values()) for b in blocks)  # fits the gripper
        for i, a in enumerate(blocks):                             # no overlaps
            for b in blocks[i + 1:]:
                assert _far_enough(a.x, a.y, a.size, b)
