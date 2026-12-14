"""Franka Panda arm: Cartesian motion via inverse kinematics, plus gripper control."""
import numpy as np
import pybullet as p

ARM_JOINTS = list(range(7))
FINGER_JOINTS = [9, 10]
EE_LINK = 11  # "panda_grasptarget": the point midway between the two fingertips

# Comfortable "elbow up" pose. Also used as the IK rest pose so solutions stay near it.
HOME_JOINTS = [0.0, -0.3, 0.0, -2.2, 0.0, 1.9, 0.785]

FINGER_OPEN = 0.04  # metres per finger (the URDF limit)
GRIP_FORCE = 40.0   # newtons per finger


def down_orientation(yaw):
    """Quaternion for the gripper pointing straight down, rotated by `yaw` about vertical."""
    return p.getQuaternionFromEuler([np.pi, 0.0, yaw])


class Panda:
    def __init__(self, env, base_position):
        self.env = env  # used for env.step(), which handles real-time pacing in the GUI
        self.id = p.loadURDF("franka_panda/panda.urdf", base_position, useFixedBase=True)

        infos = [p.getJointInfo(self.id, j) for j in ARM_JOINTS]
        self.lower = [i[8] for i in infos]
        self.upper = [i[9] for i in infos]
        self.max_force = [i[10] for i in infos]

        # Grippy rubber-like fingertips; friction is what holds a block in a real grasp.
        for j in FINGER_JOINTS:
            p.changeDynamics(self.id, j, lateralFriction=1.5, spinningFriction=0.05,
                             frictionAnchor=True)

        for j, q in zip(ARM_JOINTS, HOME_JOINTS):
            p.resetJointState(self.id, j, q)
        for j in FINGER_JOINTS:
            p.resetJointState(self.id, j, FINGER_OPEN)
        self._command_arm(HOME_JOINTS)
        self.open_gripper(wait=False)

    # ---------- state ----------
    def ee_position(self):
        return np.array(p.getLinkState(self.id, EE_LINK, computeForwardKinematics=True)[4])

    def finger_width(self):
        return sum(p.getJointState(self.id, j)[0] for j in FINGER_JOINTS)

    # ---------- arm motion ----------
    def _command_arm(self, joint_targets):
        p.setJointMotorControlArray(self.id, ARM_JOINTS, p.POSITION_CONTROL,
                                    targetPositions=joint_targets, forces=self.max_force)

    def _ik(self, position, orientation):
        ranges = [u - l for l, u in zip(self.lower, self.upper)]
        q = p.calculateInverseKinematics(
            self.id, EE_LINK, position, orientation,
            lowerLimits=self.lower, upperLimits=self.upper, jointRanges=ranges,
            restPoses=HOME_JOINTS, maxNumIterations=200, residualThreshold=1e-5)
        return list(q[:7])  # IK returns all movable joints; the first 7 are the arm

    def move_to(self, position, orientation, speed=0.3, tolerance=0.01):
        """Move the gripper in a straight line to `position` at `speed` m/s.

        Following a straight line (many small IK targets) instead of jumping to the
        final joint angles keeps the hand from swinging through neighbouring blocks.
        Returns True if the gripper ends within `tolerance` metres of the target.
        """
        start = self.ee_position()
        target = np.array(position)
        dist = np.linalg.norm(target - start)
        sim_steps_per_waypoint = 4
        step_len = speed * sim_steps_per_waypoint * self.env.dt
        n_waypoints = max(1, int(np.ceil(dist / step_len)))
        for i in range(1, n_waypoints + 1):
            waypoint = start + (target - start) * i / n_waypoints
            self._command_arm(self._ik(waypoint, orientation))
            self.env.step(sim_steps_per_waypoint)
        # Let the joints settle on the final target.
        for _ in range(60):
            self._command_arm(self._ik(target, orientation))
            self.env.step(4)
            if np.linalg.norm(self.ee_position() - target) < tolerance / 4:
                break
        return bool(np.linalg.norm(self.ee_position() - target) < tolerance)

    # ---------- gripper ----------
    def open_gripper(self, wait=True):
        for j in FINGER_JOINTS:
            p.setJointMotorControl2(self.id, j, p.POSITION_CONTROL,
                                    targetPosition=FINGER_OPEN, force=GRIP_FORCE)
        if wait:
            self.env.step(120)

    def close_gripper(self):
        # Target fully closed; the block stops the fingers and the force keeps squeezing.
        for j in FINGER_JOINTS:
            p.setJointMotorControl2(self.id, j, p.POSITION_CONTROL,
                                    targetPosition=0.0, force=GRIP_FORCE, maxVelocity=0.1)
        self.env.step(180)
