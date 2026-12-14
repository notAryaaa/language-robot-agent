# Language-Driven Robot Agent in Simulation

You type an instruction in English, a language model (LLM) turns it into robot skill calls
(`get_scene`, `pick`, `place`), and a simulated Franka Panda arm carries them out in PyBullet.
A benchmark compares three agents that differ only in the feedback they receive.

## 1. Install

Developed on macOS (Apple Silicon) with Python 3.12. PyBullet comes from conda-forge, because PyPI
has no ready-made package for this platform.

```bash
conda create -n robot-agent -c conda-forge python=3.12 pybullet=3.25 numpy=2.2.6
conda activate robot-agent
pip install -r requirements.txt
cp .env.example .env        # then put a Gemini API key into .env (free: aistudio.google.com/apikey)
python -m pytest -q         # 17 tests, no API key needed
```

If you install into an environment that also contains PyTorch and see `OMP: Error #15`, run
`pip install --force-reinstall --no-deps numpy==2.2.6`.

## 2. Run

Run all commands from this folder.

| Command | What it does | API key |
|---|---|---|
| `python -m sim.view --seed 3` | Show a random scene in the 3D window | no |
| `python -m sim.trials --n 200 --seed 2000` | Measure how reliable pick and place are | no |
| `python -m agent.run "put the red block in the bin"` | Give the robot an instruction | yes |
| `python -m agent.run "..." --headless --seed 3` | Another scene, without the window | yes |
| `python -m benchmark.show D5 checked` | Watch one benchmark task with its injected failure (agents: `open`, `closed`, `checked`) | yes |
| `python -m agent.run "put the yellow can on the blue plate" --scene rich` | Scene with cans and plates (demo only) | yes |

## 3. Reproduce the main results

```bash
python -m analysis.report                  # table, chart and failure list from the stored runs (no API key)
```

The stored runs are in `results/results.jsonl`: every instruction, action, result and token count.
To repeat the experiment itself, move that file away and run:

```bash
python -m benchmark.run --variants 0 1     # 3 agents x 20 tasks x 2 scenes, about 600 API requests
```

Finished runs are saved one by one and skipped after a restart, because the free API tier allows 500
requests per day (December 2026). The scenes are seeded and identical each time, but the language
model is not deterministic, so the numbers can differ slightly.

| Agent | `--modes` | Solved (of 40) | Tokens per task |
|---|---|---|---|
| Open loop: plans once, no feedback | `open` | 22 | 544 |
| Closed loop: sees the result of every action | `closed` | 31 | 5457 |
| Closed loop + final check: must see the scene before finishing | `checked` | 36 | 9119 |

Model: `gemini-3.5-flash-lite`. Pick and place alone: 194/200 (97%) on scenes not used for tuning.

## 4. Code overview

```
sim/        scene.py   seeded random scenes          env.py    PyBullet world and state queries
            robot.py   inverse kinematics, gripper   trials.py reliability test   view.py  viewer
skills/     core.py    get_scene, pick, place: each returns success/failure and a reason
agent/      llm.py     Gemini and Ollama behind one interface
            tools.py   the skills as LLM tools       loop.py   the three agents   run.py   command line
benchmark/  tasks.py   20 tasks and success checks   disturb.py  injected failures   run.py  runner
analysis/   report.py  results table, chart, list of failed runs
tests/      scenes, skills, agent logic (with a scripted fake LLM), benchmark
config.yaml            model, step limit (20), scene settings
```

- A run counts as solved only if the final block positions in the simulator match the goal.
- Blocks are held by simulated friction. `assisted_grasp` in `config.yaml` can glue them to the hand
  instead; it is off and was not used for any result.

## 5. Licences of the material used

| Component | Licence |
|---|---|
| PyBullet / Bullet | zlib |
| Franka Panda model (shipped with PyBullet) | Apache 2.0 |
| Gemini 3.5 Flash Lite | proprietary, used through the API under Google's terms |
| Llama 3.2 (early test only) | Llama 3.2 Community License |

Most of the code was written with an AI assistant (Claude Code).
