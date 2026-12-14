"""Give the robot an instruction in English.

    python -m agent.run "stack the red block on the blue block"
    python -m agent.run "put all small blocks in the bin" --seed 3
    python -m agent.run "..." --headless            # no window (faster)

Every run is saved as JSON in runs/ (instruction, each tool call and result, tokens, cost).
"""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from agent.llm import LLM
from agent.loop import run_agent
from sim.config import PROJECT_ROOT, load_config
from sim.env import TableEnv
from skills.core import Skills

RUNS_DIR = PROJECT_ROOT / "runs"


def main():
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("instruction")
    parser.add_argument("--seed", type=int, default=cfg["sim"]["seed"], help="which random scene to use")
    parser.add_argument("--headless", action="store_true", help="run without the 3D window")
    parser.add_argument("--provider", default=cfg["agent"]["provider"])
    parser.add_argument("--model", default=cfg["agent"]["model"])
    parser.add_argument("--scene", choices=["basic", "rich"], default="basic",
                        help="rich = cubes, cans and coloured plates")
    args = parser.parse_args()

    env = TableEnv(gui=not args.headless, assisted_grasp=cfg["sim"]["assisted_grasp"],
                   realtime_gui=cfg["sim"]["realtime_gui"])
    env.reset(seed=args.seed, min_blocks=cfg["sim"]["min_blocks"], max_blocks=cfg["sim"]["max_blocks"],
              scene=args.scene)
    skills = Skills(env)
    llm = LLM(args.provider, args.model, cfg["agent"]["ollama_url"])

    print(f'Instruction: "{args.instruction}"   (scene seed {args.seed}, model {args.provider}/{args.model})\n')
    run = run_agent(args.instruction, skills, llm, cfg["agent"]["max_steps"])
    run.update({"seed": args.seed, "assisted_grasp": env.assisted_grasp,
                "final_scene": skills.get_scene().message})

    print(f"\nFinished: {run['finished']}. Agent says success={run['agent_success']}: {run['agent_summary']}")
    print(f"\nFinal scene (from the simulator):\n{run['final_scene']}")
    print(f"\n{len(run['steps'])} steps, {run['seconds']} s, tokens in/out {run['input_tokens']}/{run['output_tokens']}, "
          f"estimated cost ${run['cost_usd']:.4f}")
    print(f"Log saved to {save_log(run).relative_to(PROJECT_ROOT)}")

    if not args.headless:
        try:
            input("\nPress Enter to close the window...")
        except EOFError:  # no keyboard attached (e.g. started from a script)
            pass
    env.close()


def save_log(run):
    RUNS_DIR.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", run["instruction"].lower())[:40].strip("_")
    path = RUNS_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{slug}.json"
    path.write_text(json.dumps(run, indent=2))
    return path


if __name__ == "__main__":
    main()
