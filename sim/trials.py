"""Measure how reliable pick and place are: N random pick-and-place trials.

Each trial builds a fresh scene from its own seed, picks a random block, and places it
on a random other block or in the bin. Success is judged independently from the
skills' own messages: we re-read the simulator state at the end.

Usage:
    python -m sim.trials --n 20 --seed 0          # headless, fast
    python -m sim.trials --n 5 --gui              # watch it
    python -m sim.trials --n 20 --assisted-grasp  # the optional fallback mode
"""
import argparse

import numpy as np

from sim.config import load_config
from sim.env import TableEnv
from skills.core import Skills


def run_trial(env, seed, min_blocks, max_blocks):
    env.reset(seed=seed, min_blocks=min_blocks, max_blocks=max_blocks)
    skills = Skills(env)
    # A separate RNG (offset seed) chooses the task, so it does not change the scene layout.
    rng = np.random.default_rng(seed + 100_000)
    obj = str(rng.choice(list(env.blocks)))
    targets = [b for b in env.blocks if b != obj] + ["bin"]
    target = str(rng.choice(targets))

    pick = skills.pick(obj)
    place = skills.place(obj, target) if pick.success else None
    ok = env.resting_on(obj) == target  # independent check of the final state
    detail = place.message if place else pick.message
    return obj, target, ok, detail


def main():
    cfg = load_config()["sim"]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=20, help="number of trials")
    parser.add_argument("--seed", type=int, default=cfg["seed"], help="seed of the first trial")
    parser.add_argument("--gui", action="store_true", help="open the PyBullet window")
    parser.add_argument("--assisted-grasp", action="store_true", default=cfg["assisted_grasp"])
    args = parser.parse_args()

    env = TableEnv(gui=args.gui, assisted_grasp=args.assisted_grasp, realtime_gui=cfg["realtime_gui"])
    print(f"Running {args.n} pick-and-place trials (seeds {args.seed}..{args.seed + args.n - 1}), "
          f"assisted_grasp={args.assisted_grasp}")
    successes = 0
    for i in range(args.n):
        seed = args.seed + i
        obj, target, ok, detail = run_trial(env, seed, cfg["min_blocks"], cfg["max_blocks"])
        successes += ok
        print(f"[{'OK  ' if ok else 'FAIL'}] seed={seed:<4} {obj:>13} -> {target:<13} {detail}")
    env.close()
    print(f"\nSuccess rate: {successes}/{args.n} = {successes / args.n:.0%}")


if __name__ == "__main__":
    main()
