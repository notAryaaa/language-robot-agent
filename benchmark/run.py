"""Run the benchmark: every task, headless, for one or more agent modes.

    python -m benchmark.run                          # all three agents, variant 0 (20 tasks each)
    python -m benchmark.run --variants 0 1 2         # three different tables per task
    python -m benchmark.run --modes closed --tasks D4 D5

Each episode is appended to results/results.jsonl as soon as it finishes. Episodes already in the
file are skipped, so an interrupted run (for example by the API's daily limit) can simply be restarted.
"""
import argparse
import json
from functools import partial

from agent.llm import LLM
from agent.loop import run_agent, run_open_loop
from benchmark.disturb import DisturbedSkills
from benchmark.tasks import TASKS, build, check
from sim.config import PROJECT_ROOT, load_config
from sim.env import TableEnv
from skills.core import Skills

RESULTS = PROJECT_ROOT / "results" / "results.jsonl"
MODES = {"closed": run_agent, "checked": partial(run_agent, final_check=True), "open": run_open_loop}


def run_episode(env, llm, mode, task_id, variant, max_steps):
    instruction, goal, disturbance = build(task_id, env, variant)
    skills = DisturbedSkills(env, disturbance) if disturbance else Skills(env)
    run = MODES[mode](instruction, skills, llm, max_steps, log=lambda *a: None)
    problems = check(env, goal)  # judged from the simulator, never from what the model claims
    return {"mode": mode, "task": task_id, "level": TASKS[task_id][0], "variant": variant,
            "success": not problems, "problems": problems,
            "disturbance_happened": skills.triggered if disturbance else None, **run}


def load_results():
    return [json.loads(line) for line in RESULTS.read_text().splitlines()] if RESULTS.exists() else []


def main():
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument("--variants", nargs="+", type=int, default=[0])
    parser.add_argument("--tasks", nargs="+", choices=TASKS, default=list(TASKS))
    args = parser.parse_args()

    RESULTS.parent.mkdir(exist_ok=True)
    llm = LLM(cfg["agent"]["provider"], cfg["agent"]["model"], cfg["agent"]["ollama_url"])
    finished = {(r["model"], r["mode"], r["task"], r["variant"]) for r in load_results()}
    env = TableEnv(assisted_grasp=cfg["sim"]["assisted_grasp"])
    for variant in args.variants:
        for task_id in args.tasks:
            for mode in args.modes:
                if (llm.model, mode, task_id, variant) in finished:
                    continue
                try:
                    r = run_episode(env, llm, mode, task_id, variant, cfg["agent"]["max_steps"])
                except RuntimeError as error:  # e.g. the daily limit: this episode is not counted
                    print(f"Stopped at {mode} {task_id} v{variant}. Run the same command again later.\n{error}")
                    return
                with open(RESULTS, "a") as f:
                    f.write(json.dumps(r) + "\n")
                print(f"[{'OK  ' if r['success'] else 'FAIL'}] {mode:<6} {task_id} v{variant} "
                      f"{len(r['steps']):>2} steps  {r['instruction']}  {'; '.join(r['problems'])}", flush=True)
    env.close()


if __name__ == "__main__":
    main()
