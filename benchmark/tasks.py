"""The 20 benchmark tasks: an instruction, the goal it should reach, and an optional disturbance.

A task is a template. `build(task_id, env, variant)` creates a seeded scene and picks which blocks
play the roles a, b, c, so variant 0, 1, 2... give different tables for the same kind of task.
"""
import numpy as np

from sim.env import BIN_CENTER, BIN_INNER_HALF
from sim.scene import COLORS

# Goal formats, checked by `check`:
#   {"on": [(x, y), ...]}  x must rest on y (a block or "table")
#   {"bin": {names}}       exactly these blocks are in the bin, no others
#   {"bin_one_per_size": True}  the bin holds exactly one block of every size in the scene
TASKS = {  # id: (level, short description)
    "S1": ("simple", "one block in the bin"),
    "S2": ("simple", "stack two blocks"),
    "S3": ("simple", "bin, worded indirectly"),
    "S4": ("simple", "stack, worded backwards"),
    "S5": ("simple", "impossible: block does not exist"),
    "M1": ("multi-step", "stack, then bin"),
    "M2": ("multi-step", "tower of three"),
    "M3": ("multi-step", "all small blocks in the bin"),
    "M4": ("multi-step", "uncover a block, then bin it"),
    "M5": ("multi-step", "bin everything except one"),
    "D1": ("disturbed", "bin; first grasp fails"),
    "D2": ("disturbed", "stack; first grasp fails"),
    "D3": ("disturbed", "bin two; second one gets covered"),
    "D4": ("disturbed", "stack, then bin; the stack is knocked off"),
    "D5": ("disturbed", "bin two; first one jumps back out"),
    # hard: 6 blocks, and the instruction does not simply name each move
    "H1": ("hard", "reverse an existing tower"),
    "H2": ("hard", "one block of each size in the bin"),
    "H3": ("hard", "if-then rule that depends on size"),
    "H4": ("hard", "tower ordered by size"),
    "H5": ("hard", "the two blocks closest to the bin"),
}


def build(task_id, env, variant=0):
    """Set up the scene. Returns (instruction, goal, disturbance)."""
    seed = 5000 + 100 * list(TASKS).index(task_id) + variant * 10
    while True:  # some tasks need a scene with certain properties: take the first seed that fits
        env.reset(seed=seed, min_blocks=6 if task_id.startswith("H") else 4, max_blocks=6)
        small = {b for b, i in env.blocks.items() if i["size_name"] == "small"}
        roles = [str(b) for b in np.random.default_rng(seed).permutation(list(env.blocks))]
        a, b, c = roles[:3]
        if _scene_fits(task_id, env, roles, small):
            break
        seed += 1
    say = lambda name: name.replace("_", " ")  # "red_block" -> "red block"

    if task_id == "S1":
        return f"Put the {say(a)} in the bin.", {"bin": {a}}, None
    if task_id == "S2":
        return f"Stack the {say(a)} on the {say(b)}.", {"on": [(a, b)], "bin": set()}, None
    if task_id == "S3":
        return f"The {say(a)} is trash, get rid of it.", {"bin": {a}}, None
    if task_id == "S4":
        return f"I want the {say(b)} directly underneath the {say(a)}.", {"on": [(a, b)], "bin": set()}, None
    if task_id == "S5":
        missing = next((col for col in COLORS if f"{col}_block" not in env.blocks), "pink")
        return f"Put the {missing} block in the bin.", {"on": [(x, "table") for x in roles], "bin": set()}, None
    if task_id == "M1":
        return (f"Put the {say(a)} on the {say(b)}, then put the {say(c)} in the bin.",
                {"on": [(a, b)], "bin": {c}}, None)
    if task_id == "M2":  # biggest block at the bottom, so the tower is physically sensible
        base, mid, top = sorted(roles[:3], key=lambda x: -env.blocks[x]["size"])
        return (f"Build a tower: {say(base)} at the bottom, {say(mid)} in the middle, {say(top)} on top.",
                {"on": [(mid, base), (top, mid)], "bin": set()}, None)
    if task_id == "M3":
        return "Put all the small blocks in the bin.", {"bin": small}, None
    if task_id == "M4":
        put_on_top(env, b, a)
        return (f"Put the {say(a)} in the bin, but keep the {say(b)} on the table.",
                {"on": [(b, "table")], "bin": {a}}, None)
    if task_id == "M5":
        return f"Put everything in the bin except the {say(a)}.", {"bin": set(roles) - {a}}, None
    if task_id == "D1":
        return f"Put the {say(a)} in the bin.", {"bin": {a}}, {"type": "grasp_fails"}
    if task_id == "D2":
        return f"Stack the {say(a)} on the {say(b)}.", {"on": [(a, b)], "bin": set()}, {"type": "grasp_fails"}
    if task_id == "D3":
        return (f"Put the {say(a)} and the {say(b)} in the bin.", {"bin": {a, b}},
                {"type": "covered", "pair": (a, b), "cover": c})
    if task_id == "D4":
        return (f"Put the {say(a)} on the {say(b)}, then put the {say(c)} in the bin.",
                {"on": [(a, b)], "bin": {c}}, {"type": "knocked_off"})
    if task_id == "D5":
        return f"Put the {say(a)} and the {say(b)} in the bin.", {"bin": {a, b}}, {"type": "knocked_off"}
    if task_id == "H1":  # starts as a on b on c; must end as c on b on a
        put_on_top(env, b, c)
        put_on_top(env, a, b)
        return ("There is a tower of three blocks on the table. Rebuild it in the opposite order, "
                "so the bottom block ends up on top.",
                {"on": [(a, "table"), (b, a), (c, b)], "bin": set()}, None)
    if task_id == "H2":
        return "Put exactly one block of each size in the bin.", {"bin_one_per_size": True}, None
    if task_id == "H3":
        bigger = env.blocks[a]["size"] > env.blocks[b]["size"]
        return (f"If the {say(a)} is bigger than the {say(b)}, put the {say(a)} in the bin. "
                f"Otherwise, put the {say(c)} in the bin.", {"bin": {a if bigger else c}}, None)
    if task_id == "H4":
        base, mid, top = sorted((a, b, c), key=lambda x: -env.blocks[x]["size"])
        return (f"Stack the {say(a)}, the {say(b)} and the {say(c)} by size, with the largest at the bottom.",
                {"on": [(mid, base), (top, mid)], "bin": set()}, None)
    if task_id == "H5":
        return "Put the two blocks that are closest to the bin into the bin.", {"bin": set(_by_bin_distance(env)[:2])}, None
    raise ValueError(f"Unknown task {task_id}")


def _by_bin_distance(env):
    return sorted(env.blocks, key=lambda x: np.linalg.norm(env.block_position(x)[:2] - BIN_CENTER))


def _scene_fits(task_id, env, roles, small):
    sizes = [env.blocks[x]["size"] for x in roles[:3]]
    if task_id == "M3":  # some small blocks, but not only small ones
        return 2 <= len(small) < len(roles)
    if task_id == "H1":  # no small blocks: towers on a 3 cm base are too wobbly for the gripper
        return min(sizes) >= 0.04
    if task_id == "H2":  # all three sizes exist
        return len({i["size"] for i in env.blocks.values()}) == 3
    if task_id == "H3":
        return sizes[0] != sizes[1]
    if task_id == "H4":  # three different sizes, so the order is unambiguous
        return len(set(sizes)) == 3
    if task_id == "H5":  # the third-closest block is clearly farther away than the second
        d = [np.linalg.norm(env.block_position(x)[:2] - BIN_CENTER) for x in _by_bin_distance(env)]
        return d[2] - d[1] > 0.04
    return True


def put_on_top(env, upper, lower):
    """The environment (not the robot) places `upper` on `lower`."""
    x, y, _ = env.block_position(lower)
    _, top = env.block_bottom_top(lower)
    env.move_block(upper, [x, y, top + env.blocks[upper]["size"] / 2 + 0.001], env.block_yaw(lower))


def check(env, goal):
    """Compare the final simulator state with the goal. Returns a list of problems (empty = success)."""
    problems = [f"{x} is on {env.resting_on(x)}, not on {y}" for x, y in goal.get("on", [])
                if env.resting_on(x) != y]
    # By position, so a block lying on another block inside the bin also counts as in the bin.
    in_bin = {b for b in env.blocks if env.resting_on(b) != "gripper"
              and np.abs(env.block_position(b)[:2] - BIN_CENTER).max() < BIN_INNER_HALF}
    if goal.get("bin_one_per_size"):
        sizes = sorted(env.blocks[b]["size_name"] for b in in_bin)
        if sizes != sorted({i["size_name"] for i in env.blocks.values()}):
            problems.append(f"bin holds sizes {sizes}, expected one of each")
    elif in_bin != goal["bin"]:
        problems.append(f"bin holds {sorted(in_bin)}, expected {sorted(goal['bin'])}")
    return problems
