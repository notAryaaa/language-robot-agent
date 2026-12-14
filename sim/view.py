"""Open the PyBullet window on a scene and keep it running until you close it.

Usage:  python -m sim.view --seed 3
Mouse: left-drag rotates, scroll zooms, ctrl/cmd + drag pans.
"""
import argparse

import pybullet as p

from sim.config import load_config
from sim.env import TableEnv
from skills.core import Skills


def main():
    cfg = load_config()["sim"]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=cfg["seed"])
    parser.add_argument("--scene", choices=["basic", "rich"], default="basic",
                        help="rich = cubes, cans and coloured plates")
    args = parser.parse_args()

    env = TableEnv(gui=True, realtime_gui=True)
    env.reset(seed=args.seed, min_blocks=cfg["min_blocks"], max_blocks=cfg["max_blocks"],
              scene=args.scene)
    print(Skills(env).get_scene().message)
    print("\nClose the window (or press Ctrl+C here) to quit.")
    try:
        while p.isConnected(env.client):
            env.step(1)
    except (KeyboardInterrupt, p.error):
        pass  # p.error is raised when the window is closed mid-step


if __name__ == "__main__":
    main()
