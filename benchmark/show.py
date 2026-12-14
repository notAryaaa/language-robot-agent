"""Watch one benchmark task in the 3D window, including its injected failure.

    python -m benchmark.show D5 closed      # a block is secretly moved; the agent does not notice
    python -m benchmark.show D5 checked     # same task, with the final check

The result is not added to the stored benchmark results.
"""
import argparse

from agent.llm import LLM
from benchmark.disturb import DisturbedSkills
from benchmark.run import MODES
from benchmark.tasks import TASKS, build, check
from sim.config import load_config
from sim.env import TableEnv
from skills.core import Skills


def main():
    cfg = load_config()["agent"]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--variant", type=int, default=0, help="which scene of the task")
    parser.add_argument("--headless", action="store_true", help="run without the 3D window")
    args = parser.parse_args()

    env = TableEnv(gui=not args.headless)
    instruction, goal, disturbance = build(args.task, env, args.variant)
    skills = DisturbedSkills(env, disturbance) if disturbance else Skills(env)
    llm = LLM(cfg["provider"], cfg["model"], cfg["ollama_url"])

    print(f'\nInstruction: "{instruction}"   (agent: {args.mode})\n')
    run = MODES[args.mode](instruction, skills, llm, cfg["max_steps"])
    problems = check(env, goal)
    if run["agent_summary"]:
        print(f"\nAgent says: success={run['agent_success']}. {run['agent_summary']}")
    print(f"Simulator says: {'SOLVED' if not problems else 'NOT SOLVED: ' + '; '.join(problems)}")
    if not args.headless:
        try:
            input("\nPress Enter to close the window...")
        except EOFError:  # no keyboard attached (e.g. started from a script)
            pass
    env.close()


if __name__ == "__main__":
    main()
