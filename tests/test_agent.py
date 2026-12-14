"""Agent loop logic, tested with a scripted fake LLM (no model, no network)."""
import pytest

from agent.llm import LLMReply, ToolCall, _to_gemini
from agent.loop import MAX_NUDGES, run_agent
from sim.env import TableEnv
from skills.core import Skills


class ScriptedLLM:
    """Returns pre-written replies in order, and records what it was sent."""
    provider, model = "scripted", "test"

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen_messages = []

    def chat(self, messages, tools):
        self.seen_messages.append(list(messages))
        return self.replies.pop(0)

    def cost(self, i, o):
        return 0.0


def call(name, **args):
    return LLMReply(text="", tool_calls=[ToolCall(name, args)])


@pytest.fixture
def skills():
    env = TableEnv(gui=False)
    env.reset(seed=0)
    yield Skills(env)
    env.close()


def test_closed_loop_completes_a_stack(skills):
    llm = ScriptedLLM([call("get_scene"), call("pick", obj="yellow_block"),
                       call("place", obj="yellow_block", target="green_block"),
                       call("done", success=True, summary="stacked")])
    run = run_agent("stack yellow on green", skills, llm, log=lambda *a: None)
    assert run["finished"] == "done" and run["agent_success"] is True
    assert [s["tool"] for s in run["steps"]] == ["get_scene", "pick", "place", "done"]
    assert skills.env.resting_on("yellow_block") == "green_block"   # really happened in the sim


def test_failures_are_fed_back_to_the_model(skills):
    llm = ScriptedLLM([call("pick", obj="red"),  # wrong name
                       call("done", success=False, summary="gave up")])
    run = run_agent("pick red", skills, llm, log=lambda *a: None)
    assert run["steps"][0]["success"] is False
    tool_message = llm.seen_messages[1][-1]
    assert tool_message["role"] == "tool" and tool_message["content"].startswith("FAILED: Unknown object")


def test_text_replies_are_nudged_then_stopped(skills):
    text = LLMReply(text="pick yellow_block")
    llm = ScriptedLLM([text] * (MAX_NUDGES + 1))
    run = run_agent("anything", skills, llm, log=lambda *a: None)
    assert run["finished"] == "no_tool_call"
    assert len(run["steps"]) == MAX_NUDGES + 1


def test_final_check_shows_the_scene_before_accepting_done(skills):
    """The block is moved silently after the place; only the final check can reveal it."""
    class MovingLLM(ScriptedLLM):
        def chat(self, messages, tools):
            if len(self.seen_messages) == 2:  # right after the place, before the first `done`
                skills.env.move_block("red_block", [0.5, -0.1, 0.66])
            return super().chat(messages, tools)

    llm = MovingLLM([call("pick", obj="red_block"), call("place", obj="red_block", target="bin"),
                     call("done", success=True, summary=""),       # refused: scene not seen since the place
                     call("done", success=True, summary="ok")])    # accepted
    run = run_agent("bin red", skills, llm, log=lambda *a: None, final_check=True)
    assert [s["tool"] for s in run["steps"]] == ["pick", "place", "final_check", "done"]
    assert "red_block: red, medium (4 cm cube)" in llm.seen_messages[-1][-1]["content"]
    assert "contains: nothing" in llm.seen_messages[-1][-1]["content"]


def test_step_limit(skills):
    llm = ScriptedLLM([call("get_scene")] * 3)
    run = run_agent("anything", skills, llm, max_steps=3, log=lambda *a: None)
    assert run["finished"] == "step_limit" and len(run["steps"]) == 3


def test_only_first_of_several_tool_calls_runs(skills):
    two = LLMReply(text="", tool_calls=[ToolCall("pick", {"obj": "yellow_block"}),
                                        ToolCall("pick", {"obj": "red_block"})])
    llm = ScriptedLLM([two, call("done", success=True, summary="")])
    run = run_agent("x", skills, llm, log=lambda *a: None)
    assert run["steps"][0]["ignored_extra_calls"] == 1
    assert skills.held == "yellow_block"


def test_gemini_messages_keep_the_call_signature_and_id():
    """Gemini rejects follow-up turns if the original call part is not sent back unchanged."""
    part = {"functionCall": {"name": "pick", "args": {"obj": "red_block"}, "id": "c1"}, "thoughtSignature": "sig"}
    contents = _to_gemini([
        {"role": "user", "content": "pick red"},
        {"role": "assistant", "content": "", "tool_calls": [ToolCall("pick", {"obj": "red_block"}, raw=part)]},
        {"role": "tool", "tool_name": "pick", "content": "SUCCESS"}])
    assert [c["role"] for c in contents] == ["user", "model", "user"]
    assert contents[1]["parts"] == [part]
    assert contents[2]["parts"][0]["functionResponse"]["id"] == "c1"
