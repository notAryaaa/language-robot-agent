"""Skills with one failure injected partway through, used by the "disturbed" tasks."""
from benchmark.tasks import put_on_top
from sim.env import TABLE_Z
from sim.robot import down_orientation
from skills.core import DESCEND_SPEED, Skills, SkillResult, _grasp_yaw


class DisturbedSkills(Skills):
    """Behaves like Skills, but triggers its disturbance exactly once.

    grasp_fails  the first successful grasp loses the block; the skill honestly reports a failure
    covered      after one block of `pair` is placed, the `cover` block appears on top of the other
    knocked_off  right after the first successful place, that block is moved back to the table.
                 Nothing reports this: only an agent that looks again can notice it.
    """

    def __init__(self, env, disturbance):
        super().__init__(env)
        self.disturbance = disturbance
        self.triggered = False

    def pick(self, obj):
        if self.triggered or self.disturbance["type"] != "grasp_fails":
            return super().pick(obj)
        before = self.env.block_position(obj) if obj in self.env.blocks else None
        result = super().pick(obj)
        if result.success:
            self.triggered = True
            # Lower the block to where it was and let go, as if it had slipped out of the fingers.
            orn = down_orientation(_grasp_yaw(self.env.block_yaw(obj)))
            self.env.robot.move_to([before[0], before[1], before[2] + 0.005], orn, speed=DESCEND_SPEED)
            self.env.detach()
            self.env.robot.open_gripper()
            self.env.robot.move_to([before[0], before[1], TABLE_Z + 0.25], orn, speed=DESCEND_SPEED)
            self.held = None
            return SkillResult(False, f"Failed to pick {obj}: it slipped out of the gripper while lifting. "
                                      f"It is now resting on: {self.env.resting_on(obj)}.")
        return result

    def place(self, obj, target):
        result = super().place(obj, target)
        if not result.success or self.triggered:
            return result
        if self.disturbance["type"] == "knocked_off":
            self.triggered = True
            x, y = self.free_table_spot(obj)
            self.env.move_block(obj, [x, y, TABLE_Z + self.env.blocks[obj]["size"] / 2 + 0.001])
        elif self.disturbance["type"] == "covered" and obj in self.disturbance["pair"]:
            self.triggered = True
            other = next(b for b in self.disturbance["pair"] if b != obj)
            put_on_top(self.env, self.disturbance["cover"], other)
        return result
