"""Benchmark checks, without any LLM."""
import pytest

from benchmark.disturb import DisturbedSkills
from benchmark.tasks import TASKS, build, check
from sim.env import TableEnv


@pytest.fixture(scope="module")
def env():
    env = TableEnv(gui=False)
    yield env
    env.close()


def test_no_task_is_solved_before_it_starts(env):
    for task_id in TASKS:
        _, goal, _ = build(task_id, env)
        # S5 asks for a block that does not exist, so doing nothing is the right answer there
        assert bool(check(env, goal)) == (task_id != "S5"), task_id


def test_silent_disturbance_is_caught_by_the_check(env):
    _, goal, disturbance = build("D5", env)
    skills = DisturbedSkills(env, disturbance)
    first, second = sorted(goal["bin"])
    for block in (first, second):
        assert skills.pick(block).success and skills.place(block, "bin").success
    assert skills.triggered and check(env, goal)          # both reported success, yet the goal is not met
    assert skills.pick(first).success and skills.place(first, "bin").success
    assert not check(env, goal)                           # noticing and redoing it solves the task
