"""Skills and state checks, run headless in PyBullet."""
import pytest

from sim.env import TableEnv
from skills.core import Skills


@pytest.fixture
def world():
    env = TableEnv(gui=False)
    env.reset(seed=0)  # seed 0: yellow, green, blue, purple, orange, red blocks
    yield env, Skills(env)
    env.close()


def test_scene_starts_with_everything_on_the_table(world):
    env, skills = world
    assert all(env.resting_on(b) == "table" for b in env.blocks)
    text = skills.get_scene().message
    assert all(name in text for name in env.blocks)
    assert "holding: nothing" in text


def test_stack_and_bin(world):
    env, skills = world
    assert skills.pick("yellow_block").success
    assert skills.place("yellow_block", "green_block").success
    assert env.resting_on("yellow_block") == "green_block"
    assert env.blocks_on_top_of("green_block") == ["yellow_block"]

    assert skills.pick("red_block").success
    assert skills.place("red_block", "bin").success
    assert env.in_bin("red_block")


def test_invalid_requests_fail_with_a_reason(world):
    env, skills = world
    assert not skills.pick("pink_block").success              # does not exist
    assert not skills.place("red_block", "bin").success       # not holding it

    skills.pick("yellow_block")
    skills.place("yellow_block", "green_block")
    result = skills.pick("green_block")                        # yellow is on top of it
    assert not result.success and "yellow_block" in result.message

    skills.pick("red_block")
    assert not skills.pick("blue_block").success              # hand is full
    result = skills.place("red_block", "green_block")         # green is already covered
    assert not result.success and "already on top" in result.message


def test_whole_scene_fits_in_the_bin(world):
    """Regression: dropping every block at the bin's centre made them pile up on each other."""
    env, skills = world
    for name in env.blocks:
        assert skills.pick(name).success
        assert skills.place(name, "bin").success
    assert all(env.resting_on(b) == "bin" for b in env.blocks)


def test_rich_scene_plates_hold_two_objects_each():
    env = TableEnv(gui=False)
    env.reset(seed=0, scene="rich")  # has a yellow block, a yellow can and a yellow plate
    skills = Skills(env)
    for name in ("yellow_block", "yellow_can"):
        assert skills.pick(name).success
        assert skills.place(name, "yellow_plate").success
        assert env.resting_on(name) == "yellow_plate"
    skills.pick("red_can")
    result = skills.place("red_can", "yellow_plate")
    assert not result.success and "full" in result.message
    env.close()
