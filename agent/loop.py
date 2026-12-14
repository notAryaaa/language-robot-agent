"""Two agent designs that share the same tools, rules and log format.

run_agent      closed loop (ReAct-style): the LLM picks one tool, we run it, the result goes back,
               and this repeats until the model calls `done` or the step limit is reached.
run_open_loop  the LLM sees the scene once and writes the whole plan; we run it without feedback.
"""
import time

from agent.tools import PLAN_TOOL, TOOLS, execute

SYSTEM_PROMPT = """You control a Franka Panda robot arm in a simulation, using tools.
Rules:
- Call exactly ONE tool per turn, then wait for its result.
- Start with get_scene to see the table.
- Use the exact block names from get_scene (for example 'red_block', not 'red').
- You can hold one block at a time. A block with something on top of it cannot be picked.
- After every action, read the result. If it FAILED, think about why and try something else.
- When the instruction is complete, or impossible, call done."""

NUDGE = "Do not write the action as text. Respond with an actual tool call (get_scene, pick, place or done)."
MAX_NUDGES = 2


FINAL_CHECK = ("Not finished yet: first compare the current scene with the instruction.\n{scene}\n\n"
               'The instruction was: "{instruction}". If anything is not as asked, fix it now. '
               "If everything is correct, call done again.")


def run_agent(instruction, skills, llm, max_steps=20, log=print, final_check=False):
    """Run one instruction. Returns a log dict (also used for the JSON run file).

    final_check: the model may only finish after seeing the scene as it is after its last action.
    Without it, the model never notices changes that no tool result reported.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": instruction}]
    run = {"instruction": instruction, "provider": llm.provider, "model": llm.model,
           "steps": [], "finished": "step_limit", "agent_success": None, "agent_summary": None,
           "input_tokens": 0, "output_tokens": 0}
    start = time.time()
    nudges_in_a_row = 0
    scene_is_current = False  # has the model seen the scene since its last pick or place?

    for step in range(1, max_steps + 1):
        reply = llm.chat(messages, TOOLS)
        run["input_tokens"] += reply.input_tokens
        run["output_tokens"] += reply.output_tokens

        if not reply.tool_calls:
            # Small models sometimes write the call as text instead of a real tool call.
            # Remind them (counts as a step); give up after MAX_NUDGES reminders in a row.
            run["steps"].append({"step": step, "tool": None, "text": reply.text, "llm_seconds": reply.seconds})
            if nudges_in_a_row >= MAX_NUDGES:
                log(f"[step {step}] model replied without a tool call again; stopping.")
                run["finished"] = "no_tool_call"
                break
            nudges_in_a_row += 1
            log(f"[step {step}] model replied with text instead of a tool call -> reminding it")
            messages.append({"role": "assistant", "content": reply.text})
            messages.append({"role": "user", "content": NUDGE})
            continue
        nudges_in_a_row = 0

        # Keep only the first call: one action per turn, and the history matches what ran.
        call = reply.tool_calls[0]
        messages.append({"role": "assistant", "content": reply.text, "tool_calls": [call]})
        args_text = ", ".join(f"{k}={v!r}" for k, v in call.args.items())

        if call.name == "done" and final_check and not scene_is_current:
            scene_is_current = True
            messages.append({"role": "tool", "tool_name": "done", "content": FINAL_CHECK.format(
                scene=skills.get_scene().message, instruction=instruction)})
            log(f"[step {step}] done(...) -> final check: the model is shown the current scene first")
            run["steps"].append({"step": step, "tool": "final_check", "args": call.args, "success": True,
                                 "llm_seconds": round(reply.seconds, 2)})
            continue

        if call.name == "done":
            run["finished"] = "done"
            run["agent_success"] = bool(call.args.get("success"))
            run["agent_summary"] = str(call.args.get("summary", ""))
            log(f"[step {step}] done({args_text})")
            run["steps"].append({"step": step, "tool": "done", "args": call.args, "llm_seconds": reply.seconds})
            break

        result = execute(skills, call.name, call.args)
        scene_is_current = call.name == "get_scene"
        status = "SUCCESS" if result.success else "FAILED"
        # Restating the goal after every step keeps (especially small) models on track and
        # reminds them to stop. The same text is used for every model, so comparisons stay fair.
        reminder = f'\n\nYour instruction was: "{instruction}". If it is now complete, call done.'
        messages.append({"role": "tool", "tool_name": call.name, "content": f"{status}: {result.message}{reminder}"})
        first_line = result.message.splitlines()[0] if result.message else ""
        extra = "" if call.name != "get_scene" else " (scene description sent to the model)"
        log(f"[step {step}] {call.name}({args_text}) -> {status}: {first_line}{extra}")
        run["steps"].append({"step": step, "tool": call.name, "args": call.args, "success": result.success,
                             "result": result.message, "llm_seconds": round(reply.seconds, 2),
                             "ignored_extra_calls": len(reply.tool_calls) - 1})
    else:
        log(f"Stopped: reached the limit of {max_steps} steps.")

    run["seconds"] = round(time.time() - start, 1)
    run["cost_usd"] = llm.cost(run["input_tokens"], run["output_tokens"])
    return run


OPEN_LOOP_PROMPT = """You control a Franka Panda robot arm in a simulation.
Write the complete plan for the instruction by calling submit_plan once.
Rules:
- You get the scene once and no feedback while the plan runs.
- Use the exact block names from the scene (for example 'red_block', not 'red').
- You can hold one block at a time. A block with something on top of it cannot be picked.
- Each step moves one block: it is picked up and then placed on the target.
- If the instruction is impossible, submit an empty plan."""


def run_open_loop(instruction, skills, llm, max_steps=20, log=print):
    """Plan once, then execute blindly. Failed steps are logged, but the model never sees them."""
    messages = [{"role": "system", "content": OPEN_LOOP_PROMPT},
                {"role": "user", "content": f"{skills.get_scene().message}\n\nInstruction: {instruction}"}]
    start = time.time()
    reply = llm.chat(messages, [PLAN_TOOL])
    plan = reply.tool_calls[0].args.get("steps") or [] if reply.tool_calls else []
    run = {"instruction": instruction, "provider": llm.provider, "model": llm.model, "steps": [],
           "finished": "plan_executed" if reply.tool_calls else "no_tool_call",
           "agent_success": None, "agent_summary": None, "plan": plan,
           "input_tokens": reply.input_tokens, "output_tokens": reply.output_tokens}
    # One move = one pick + one place. (Separate pick/place steps made the model drop arguments.)
    actions = []
    for move in plan:
        actions.append(("pick", {"obj": move.get("obj")}))
        actions.append(("place", {"obj": move.get("obj"), "target": move.get("target")}))
    for step, (name, args) in enumerate(actions[:max_steps], 1):
        result = execute(skills, name, args)
        log(f"[step {step}] {name}({args}) -> {'SUCCESS' if result.success else 'FAILED'}: {result.message}")
        run["steps"].append({"step": step, "tool": name, "args": args, "success": result.success,
                             "result": result.message})
    run["seconds"] = round(time.time() - start, 1)
    run["cost_usd"] = llm.cost(run["input_tokens"], run["output_tokens"])
    return run
