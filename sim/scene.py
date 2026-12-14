"""Seeded random scene layouts: which blocks exist and where they start.

Kept separate from PyBullet so the layout logic is easy to test and explain:
the same seed always gives the same list of BlockSpecs.
"""
from dataclasses import dataclass

import numpy as np

# RGBA colours. Each scene uses each colour at most once, so a colour names a block.
COLORS = {
    "red": [0.85, 0.15, 0.15, 1],
    "green": [0.15, 0.65, 0.2, 1],
    "blue": [0.15, 0.3, 0.85, 1],
    "yellow": [0.95, 0.8, 0.1, 1],
    "purple": [0.55, 0.2, 0.7, 1],
    "orange": [0.95, 0.5, 0.1, 1],
}

# Cube edge lengths in metres. The Panda gripper opens to 8 cm, so 5 cm is the safe maximum.
SIZES = {"small": 0.03, "medium": 0.04, "large": 0.05}

# Region of the table (in the robot's base frame) where blocks may start.
WORKSPACE_X = (0.35, 0.68)
WORKSPACE_Y = (-0.28, 0.12)

# Minimum free space between block edges, so the open fingers fit between neighbours.
MIN_GAP = 0.07


@dataclass
class BlockSpec:
    name: str        # e.g. "red_block"
    color: str       # e.g. "red"
    size_name: str   # "small" | "medium" | "large"
    size: float      # edge length in metres
    x: float
    y: float
    yaw: float       # rotation around the vertical axis, radians
    shape: str = "cube"  # "cube" or "can" (a cylinder as tall as it is wide)


def sample_blocks(rng, min_blocks=3, max_blocks=6):
    """Return a random, non-overlapping list of BlockSpecs drawn from `rng`."""
    n = int(rng.integers(min_blocks, max_blocks + 1))
    colors = rng.choice(list(COLORS), size=n, replace=False)
    blocks = []
    for color in colors:
        size_name = str(rng.choice(list(SIZES)))
        size = SIZES[size_name]
        # Rejection sampling: draw positions until one is far enough from all others.
        for _ in range(1000):
            x = rng.uniform(*WORKSPACE_X)
            y = rng.uniform(*WORKSPACE_Y)
            if all(_far_enough(x, y, size, b) for b in blocks):
                break
        else:
            raise RuntimeError("Could not place all blocks; workspace too crowded.")
        # Cubes look the same every 90 degrees, so yaw in [-45, 45] covers every case.
        yaw = rng.uniform(-np.pi / 4, np.pi / 4)
        blocks.append(BlockSpec(f"{color}_block", str(color), size_name, size, x, y, yaw))
    return blocks



# Rich scene: three plates in a row on the robot's right, out of the way of the objects.
PLATE_SPOTS = [(0.32, -0.42), (0.47, -0.42), (0.62, -0.42)]
PLATE_HALF = 0.065  # plates are 13 cm squares


def sample_rich_scene(rng):
    """Return (objects, plates): 7 cubes and cans, and 3 coloured plates {name: (x, y)}.

    The plate colours each get a cube, two of them also get a can of the same colour (so colour
    alone no longer names an object), plus one cube and one can without a matching plate.
    """
    colors = [str(c) for c in rng.permutation(list(COLORS))]
    plates = {f"{c}_plate": spot for c, spot in zip(colors[:3], PLATE_SPOTS)}
    kinds = [(c, "cube") for c in colors[:4]] + [(c, "can") for c in (colors[0], colors[1], colors[4])]
    while True:  # start over if the random positions leave no room for the last objects
        objects = []
        for color, shape in kinds:
            size_name = str(rng.choice(list(SIZES)))
            for _ in range(300):
                x, y = rng.uniform(*WORKSPACE_X), rng.uniform(*WORKSPACE_Y)
                if all(_far_enough(x, y, SIZES[size_name], o) for o in objects):
                    yaw = rng.uniform(-np.pi / 4, np.pi / 4)
                    name = f"{color}_{'block' if shape == 'cube' else 'can'}"
                    objects.append(BlockSpec(name, color, size_name, SIZES[size_name], x, y, yaw, shape))
                    break
        if len(objects) == len(kinds):
            return objects, plates


def _far_enough(x, y, size, other):
    # Use the half-diagonal so rotated cubes cannot overlap.
    min_dist = (size + other.size) / 2 * np.sqrt(2) + MIN_GAP
    return np.hypot(x - other.x, y - other.y) >= min_dist
