"""The simulated world: table, Panda arm, coloured blocks and a bin.

Coordinates are in the robot base frame (metres): x points forward from the robot,
y to its left, z up. The table top is at z = TABLE_Z.
"""
import time

import numpy as np
import pybullet as p
import pybullet_data

from sim.robot import FINGER_JOINTS, EE_LINK, Panda
from sim.scene import COLORS, PLATE_HALF, sample_blocks, sample_rich_scene

TABLE_Z = 0.626               # height of the table surface (measured from table.urdf)
BIN_CENTER = (0.50, 0.33)     # fixed bin position, to the robot's left
BIN_SCALE = 0.5               # traybox.urdf is 60 cm wide; scaled to 30 cm
BIN_INNER_HALF = 0.13         # half-width of the bin floor inside the walls
BIN_WALL_HEIGHT = 0.065
BLOCK_DENSITY = 600.0         # kg/m^3, roughly wood


class TableEnv:
    def __init__(self, gui=False, assisted_grasp=False, realtime_gui=True):
        self.gui = gui
        self.assisted_grasp = assisted_grasp
        self.realtime = gui and realtime_gui
        self.dt = 1.0 / 240.0
        self.client = p.connect(p.GUI if gui else p.DIRECT)
        if gui:
            p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)  # hide the debug side panels
            p.resetDebugVisualizerCamera(cameraDistance=1.1, cameraYaw=60, cameraPitch=-35,
                                         cameraTargetPosition=[0.5, 0.05, TABLE_Z])
        self.blocks = {}      # name -> {"id", "color", "size_name", "size"}
        self._grasp_constraint = None

    # ---------- setup ----------
    def reset(self, seed, min_blocks=3, max_blocks=6, scene="basic"):
        """Build a fresh scene. The same seed always produces the same scene.

        scene="basic": 3-6 cubes and the bin. scene="rich": 7 cubes and cans, the bin and 3 plates.
        """
        p.resetSimulation()
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0, 0, -9.81)
        p.setTimeStep(self.dt)
        # More solver iterations make contacts stiffer: needed for stable grasps and stacks.
        p.setPhysicsEngineParameter(numSolverIterations=150)
        if self.gui:
            p.configureDebugVisualizer(p.COV_ENABLE_RENDERING, 0)  # faster loading

        p.loadURDF("plane.urdf")
        # table.urdf is centred under its top; shift it forward so the robot sits at its edge.
        self.table_id = p.loadURDF("table/table.urdf", [0.5, 0, 0])
        self.robot = Panda(self, base_position=[0, 0, TABLE_Z])
        self.bin_id = p.loadURDF("tray/traybox.urdf", [*BIN_CENTER, TABLE_Z],
                                 globalScaling=BIN_SCALE)

        rng = np.random.default_rng(seed)
        self.blocks = {}
        self._grasp_constraint = None
        self.plates = {}  # name -> (x, y); only in the rich scene
        if scene == "rich":
            specs, self.plates = sample_rich_scene(rng)
        else:
            specs = sample_blocks(rng, min_blocks, max_blocks)
        for name, (x, y) in self.plates.items():
            # A thin coloured square without collision: it marks a place, it is not an obstacle.
            shape = p.createVisualShape(p.GEOM_BOX, halfExtents=[PLATE_HALF, PLATE_HALF, 0.001],
                                        rgbaColor=COLORS[name.split("_")[0]])
            p.createMultiBody(baseVisualShapeIndex=shape, basePosition=[x, y, TABLE_Z + 0.001])
        for spec in specs:
            self.blocks[spec.name] = {"id": self._make_block(spec), "color": spec.color,
                                      "size_name": spec.size_name, "size": spec.size, "shape": spec.shape}

        if self.gui:
            p.configureDebugVisualizer(p.COV_ENABLE_RENDERING, 1)
        self.step(120)  # let everything settle before the first action

    def _make_block(self, spec):
        half = spec.size / 2
        if spec.shape == "can":
            col = p.createCollisionShape(p.GEOM_CYLINDER, radius=half, height=spec.size)
            vis = p.createVisualShape(p.GEOM_CYLINDER, radius=half, length=spec.size, rgbaColor=COLORS[spec.color])
        else:
            col = p.createCollisionShape(p.GEOM_BOX, halfExtents=[half] * 3)
            vis = p.createVisualShape(p.GEOM_BOX, halfExtents=[half] * 3, rgbaColor=COLORS[spec.color])
        body = p.createMultiBody(baseMass=BLOCK_DENSITY * spec.size ** 3,
                                 baseCollisionShapeIndex=col, baseVisualShapeIndex=vis,
                                 basePosition=[spec.x, spec.y, TABLE_Z + half + 0.001],
                                 baseOrientation=p.getQuaternionFromEuler([0, 0, spec.yaw]))
        p.changeDynamics(body, -1, lateralFriction=1.0, spinningFriction=0.003)
        return body

    def move_block(self, name, position, yaw=0.0):
        """The environment itself moves a block (used by the benchmark, never by the robot)."""
        body = self.blocks[name]["id"]
        p.resetBasePositionAndOrientation(body, position, p.getQuaternionFromEuler([0, 0, yaw]))
        p.resetBaseVelocity(body, [0, 0, 0], [0, 0, 0])
        self.step(120)  # let it settle

    def step(self, n=1):
        for _ in range(n):
            p.stepSimulation()
            if self.realtime:
                time.sleep(self.dt)

    def close(self):
        p.disconnect(self.client)

    # ---------- state queries (used by skills and by benchmark success checks) ----------
    def block_position(self, name):
        return np.array(p.getBasePositionAndOrientation(self.blocks[name]["id"])[0])

    def block_yaw(self, name):
        orn = p.getBasePositionAndOrientation(self.blocks[name]["id"])[1]
        return p.getEulerFromQuaternion(orn)[2]

    def block_bottom_top(self, name):
        """Lowest and highest z of the block (from its bounding box, so tilts are handled)."""
        lo, hi = p.getAABB(self.blocks[name]["id"])
        return lo[2], hi[2]

    def is_held(self, name):
        """True if both fingers are touching the block."""
        body = self.blocks[name]["id"]
        return all(p.getContactPoints(self.robot.id, body, linkIndexA=j) for j in FINGER_JOINTS)

    def in_bin(self, name):
        x, y, _ = self.block_position(name)
        bottom, _ = self.block_bottom_top(name)
        return (abs(x - BIN_CENTER[0]) < BIN_INNER_HALF and abs(y - BIN_CENTER[1]) < BIN_INNER_HALF
                and bottom < TABLE_Z + BIN_WALL_HEIGHT)

    def resting_on(self, name):
        """What the block is sitting on: another block's name, "table", "bin", "gripper" or "unknown"."""
        if self.is_held(name):
            return "gripper"
        if self.in_bin(name):
            return "bin"
        bottom, _ = self.block_bottom_top(name)
        pos = self.block_position(name)
        for other in self.blocks:
            if other == name:
                continue
            _, other_top = self.block_bottom_top(other)
            xy_dist = np.linalg.norm(pos[:2] - self.block_position(other)[:2])
            if abs(bottom - other_top) < 0.01 and xy_dist < self.blocks[other]["size"] / 2:
                return other
        if abs(bottom - TABLE_Z) < 0.01:
            for plate, center in self.plates.items():
                if np.abs(pos[:2] - center).max() < PLATE_HALF:
                    return plate
            return "table"
        return "unknown"

    def blocks_on_top_of(self, name):
        return [b for b in self.blocks if b != name and self.resting_on(b) == name]

    # ---------- assisted grasp (optional fallback, see config.yaml) ----------
    def attach(self, name):
        """Rigidly attach a block to the hand. Only used when assisted_grasp is on."""
        body = self.blocks[name]["id"]
        hand_pos, hand_orn = p.getLinkState(self.robot.id, EE_LINK)[4:6]
        obj_pos, obj_orn = p.getBasePositionAndOrientation(body)
        # Express the block's current pose relative to the hand, so attaching causes no jump.
        inv_pos, inv_orn = p.invertTransform(hand_pos, hand_orn)
        rel_pos, rel_orn = p.multiplyTransforms(inv_pos, inv_orn, obj_pos, obj_orn)
        self._grasp_constraint = p.createConstraint(
            self.robot.id, EE_LINK, body, -1, p.JOINT_FIXED, [0, 0, 0],
            parentFramePosition=rel_pos, childFramePosition=[0, 0, 0],
            parentFrameOrientation=rel_orn)

    def detach(self):
        if self._grasp_constraint is not None:
            p.removeConstraint(self._grasp_constraint)
            self._grasp_constraint = None
