"""Robot skills: the actions an agent (or a script) can ask the robot to perform.

Every skill returns a SkillResult(success, message). The message is written for an LLM
to read: on failure it says *why*, so a closed-loop agent can react sensibly.
Skills check their own outcome from the simulator state instead of trusting that
the motion "should" have worked.
"""
from dataclasses import dataclass

import numpy as np

from sim.env import BIN_CENTER, TABLE_Z, TableEnv
from sim.robot import down_orientation
from sim.scene import MIN_GAP, WORKSPACE_X, WORKSPACE_Y

SAFE_Z = TABLE_Z + 0.25    # travel height: above any stack and the bin walls
APPROACH_HEIGHT = 0.10     # hover this far above a block before descending
DESCEND_SPEED = 0.10       # m/s; slow near objects so contacts stay gentle


@dataclass
class SkillResult:
    success: bool
    message: str


class Skills:
    def __init__(self, env: TableEnv):
        self.env = env
        self.held = None  # name of the block we believe we are holding

    # ---------- observation ----------
    def get_scene(self):
        """Text description of every object and of the gripper."""
        env = self.env
        lines = ["Objects (x forward, y left, z above the table; metres):"]
        for name, info in env.blocks.items():
            x, y, z = env.block_position(name)
            lines.append(f"- {name}: {info['color']}, {info['size_name']} "
                         f"({info['size'] * 100:.0f} cm {info['shape']}), at ({x:.2f}, {y:.2f}, {z - TABLE_Z:.2f}), "
                         f"resting on: {env.resting_on(name)}")
        in_bin = [b for b in env.blocks if env.resting_on(b) == "bin"]
        lines.append(f"- bin: at ({BIN_CENTER[0]:.2f}, {BIN_CENTER[1]:.2f}), "
                     f"contains: {', '.join(in_bin) if in_bin else 'nothing'}")
        if env.plates:
            lines.append("Plates (flat, can be used as a place target):")
            for name, (x, y) in env.plates.items():
                on_it = [b for b in env.blocks if env.resting_on(b) == name]
                lines.append(f"- {name}: at ({x:.2f}, {y:.2f}), holds: {', '.join(on_it) if on_it else 'nothing'}")
        width = env.robot.finger_width()
        state = "open" if width > 0.07 else "closed"
        lines.append(f"Gripper: {state}, holding: {self.held or 'nothing'}")
        return SkillResult(True, "\n".join(lines))

    # ---------- pick ----------
    def pick(self, obj):
        env, robot = self.env, self.env.robot
        if obj not in env.blocks:
            return SkillResult(False, f"Unknown object '{obj}'. Known blocks: {', '.join(env.blocks)}.")
        if self.held is not None:
            return SkillResult(False, f"Already holding {self.held}; place it before picking another block.")
        covering = env.blocks_on_top_of(obj)
        if covering:
            return SkillResult(False, f"Cannot pick {obj}: {', '.join(covering)} is on top of it.")

        pos = env.block_position(obj)
        size = env.blocks[obj]["size"]
        orn = down_orientation(_grasp_yaw(env.block_yaw(obj)))
        # Fingertip centre at the block's middle, but never so low that fingers scrape the table.
        grasp_z = max(pos[2], TABLE_Z + 0.012)

        robot.open_gripper()
        if not robot.move_to([pos[0], pos[1], SAFE_Z], orn):
            return SkillResult(False, f"Could not reach above {obj} (out of reach?).")
        robot.move_to([pos[0], pos[1], pos[2] + size / 2 + APPROACH_HEIGHT], orn)
        robot.move_to([pos[0], pos[1], grasp_z], orn, speed=DESCEND_SPEED)
        robot.close_gripper()
        if env.assisted_grasp and env.is_held(obj):
            env.attach(obj)
        start_z = env.block_position(obj)[2]
        robot.move_to([pos[0], pos[1], SAFE_Z], orn, speed=DESCEND_SPEED)

        # Verify: the block must have risen with the hand and be between both fingers.
        lifted = env.block_position(obj)[2] - start_z > 0.10
        if lifted and env.is_held(obj):
            self.held = obj
            return SkillResult(True, f"Picked up {obj}.")
        reason = "it slipped out of the gripper while lifting" if not lifted else "the fingers lost contact"
        env.detach()
        robot.open_gripper()
        return SkillResult(False, f"Failed to pick {obj}: {reason}. It is now resting on: {env.resting_on(obj)}.")

    # ---------- place ----------
    def place(self, obj, target):
        env, robot = self.env, self.env.robot
        if self.held != obj:
            return SkillResult(False, f"Not holding {obj} (holding: {self.held or 'nothing'}). Pick it first.")
        if target == obj:
            return SkillResult(False, "Cannot place a block on itself.")
        if target not in ("bin", "table") and target not in env.blocks and target not in env.plates:
            return SkillResult(False, f"Unknown target '{target}'. Use a block name, 'bin' or 'table'.")

        size = env.blocks[obj]["size"]
        if target == "bin":
            dest_xy = self._free_bin_spot()
            release_z = TABLE_Z + 0.03 + size / 2 + 0.03  # drop from a few cm above the bin floor
            yaw = _grasp_yaw(env.block_yaw(obj))           # keep current hand rotation
        elif target in env.plates:
            dest_xy = self._free_plate_spot(target)
            if dest_xy is None:
                return SkillResult(False, f"{target} is full.")
            release_z = TABLE_Z + size / 2 + 0.008
            yaw = 0.0  # square to the plate, so the opening fingers move away from its neighbour
        elif target == "table":
            dest_xy = self.free_table_spot(obj)
            if dest_xy is None:
                return SkillResult(False, "No free spot on the table.")
            release_z = TABLE_Z + size / 2 + 0.008
            yaw = _grasp_yaw(env.block_yaw(obj))
        else:
            if env.blocks_on_top_of(target):
                return SkillResult(False, f"Cannot place on {target}: something is already on top of it.")
            dest_xy = env.block_position(target)[:2]
            _, target_top = env.block_bottom_top(target)
            release_z = target_top + size / 2 + 0.008  # release just above the target's top face
            # Turn the hand to the target's rotation so the stacked faces line up.
            yaw = _grasp_yaw(env.block_yaw(target))
        orn = down_orientation(yaw)

        # The block can slide a centimetre or two inside the grip while the arm travels
        # and rotates. Before each descent we measure where the block really is relative
        # to the hand and shift the hand so the *block* ends up centred over the target.
        # A short pause lets any swinging die out before we measure. The correction is
        # repeated just above the target, where an error matters most.
        robot.move_to([*dest_xy, SAFE_Z], orn)
        for z in (release_z + APPROACH_HEIGHT, release_z + 0.02):
            env.step(60)
            robot.move_to([*self._hand_xy_for(obj, dest_xy), z], orn, speed=DESCEND_SPEED)
        env.step(30)
        robot.move_to([*self._hand_xy_for(obj, dest_xy), release_z], orn, speed=DESCEND_SPEED)
        env.detach()
        robot.open_gripper()
        self.held = None
        robot.move_to([*dest_xy, SAFE_Z], orn, speed=DESCEND_SPEED)
        env.step(120)  # let the block settle before checking

        # Verify against the simulator, not against our intention.
        actual = env.resting_on(obj)
        if actual == target:
            return SkillResult(True, f"Placed {obj} on {target}." if target != "bin" else f"Placed {obj} in the bin.")
        return SkillResult(False, f"Released {obj}, but it ended up resting on: {actual} (wanted: {target}).")

    def free_table_spot(self, obj):
        """The free spot on the table with the most room around it, or None if it is crowded."""
        others = [(self.env.block_position(b)[:2], self.env.blocks[b]["size"])
                  for b in self.env.blocks if b != obj]
        size = self.env.blocks[obj]["size"]

        def room(spot):  # free distance to the nearest block, edge to edge (worst-case rotation)
            return min(np.linalg.norm(spot - xy) - (size + s) / 2 * np.sqrt(2) for xy, s in others)

        spots = [np.array([x, y]) for x in np.linspace(*WORKSPACE_X, 12) for y in np.linspace(*WORKSPACE_Y, 14)]
        best = max(spots, key=room)
        return best if room(best) >= MIN_GAP / 2 else None

    def _free_plate_spot(self, plate):
        """One half of an empty plate, or the other half if one object is there; None if full."""
        center = np.array(self.env.plates[plate])
        taken = [self.env.block_position(b)[:2] for b in self.env.blocks if self.env.resting_on(b) == plate]
        if len(taken) >= 2:
            return None
        spots = [center + [dx, 0] for dx in (-0.035, 0.035)]
        return max(spots, key=lambda s: np.linalg.norm(s - taken[0])) if taken else spots[0]

    def _free_bin_spot(self):
        """Drop point in the bin farthest from blocks already there (the centre if it is empty).

        Always using the centre made the third block land on top of the earlier ones.
        """
        center = np.array(BIN_CENTER)
        taken = [self.env.block_position(b)[:2] for b in self.env.blocks if self.env.in_bin(b)]
        if not taken:
            return center
        spots = [center + [dx, dy] for dx in (-0.07, 0.0, 0.07) for dy in (-0.07, 0.0, 0.07)]
        return max(spots, key=lambda s: min(np.linalg.norm(s - t) for t in taken))

    def _hand_xy_for(self, obj, dest_xy):
        """Hand xy position that puts the held block's centre at dest_xy."""
        offset = self.env.block_position(obj)[:2] - self.env.robot.ee_position()[:2]
        return np.asarray(dest_xy) - offset


def _grasp_yaw(block_yaw):
    """Hand yaw aligned with the cube's faces, chosen in [-45, 45] degrees.

    A cube is symmetric every 90 degrees, so we pick the equivalent angle that
    needs the least wrist rotation.
    """
    return (block_yaw + np.pi / 4) % (np.pi / 2) - np.pi / 4
