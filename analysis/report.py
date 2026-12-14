"""Turn results/results.jsonl into a table, a chart and a list of failed runs.

    python -m analysis.report      # writes results/summary.md, success_rate.png, failures.md
"""
import matplotlib

matplotlib.use("Agg")  # draw to a file, no window
import matplotlib.pyplot as plt

from benchmark.run import RESULTS, load_results

LEVELS = ["simple", "multi-step", "disturbed", "hard"]
MODES = {"open": ("Open loop", "#eb6834"), "closed": ("Closed loop", "#2a78d6"),
         "checked": ("Closed loop + final check", "#1baf7a")}
OUT = RESULTS.parent


def group(results, mode, level=None):
    return [r for r in results if r["mode"] == mode and level in (None, r["level"])]


def comparable(results):
    """Keep only the tasks that every agent has run, so all agents are judged on the same set."""
    done = {m: {(r["task"], r["variant"]) for r in results if r["mode"] == m} for m in MODES}
    shared = set.intersection(*done.values())
    return [r for r in results if (r["task"], r["variant"]) in shared]


def rate(runs):
    return f"{sum(r['success'] for r in runs)}/{len(runs)}"


def write_summary(results):
    lines = ["| Agent | " + " | ".join(LEVELS) + " | all | avg. robot actions | avg. tokens |",
             "|---" * (len(LEVELS) + 4) + "|"]
    for mode, (name, _) in MODES.items():
        runs = group(results, mode)
        actions = sum(s["tool"] in ("pick", "place") for r in runs for s in r["steps"]) / len(runs)
        tokens = sum(r["input_tokens"] + r["output_tokens"] for r in runs) / len(runs)
        cells = [rate(group(results, mode, level)) for level in LEVELS]
        lines.append(f"| {name} | " + " | ".join(cells) + f" | {rate(runs)} | {actions:.1f} | {tokens:.0f} |")
    for mode in ("closed", "checked"):
        failed = [r for r in group(results, mode) if not r["success"]]
        wrong = sum(bool(r["agent_success"]) for r in failed)
        lines.append(f"\n{MODES[mode][0]}: claimed success in {wrong} of its {len(failed)} failed runs.")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def write_chart(results):
    ink, muted = "#191919", "#666666"
    fig, ax = plt.subplots(figsize=(8, 4), dpi=200)
    width = 0.8 / len(MODES)
    for i, (mode, (name, color)) in enumerate(MODES.items()):
        for j, level in enumerate(LEVELS):
            runs = group(results, mode, level)
            value = 100 * sum(r["success"] for r in runs) / len(runs)
            x = j + (i - (len(MODES) - 1) / 2) * (width + 0.02)
            ax.bar(x, value, width, color=color, label=name if j == 0 else None)
            ax.text(x, value + 2, rate(runs), ha="center", color=ink, fontsize=10)
    ax.set_xticks(range(len(LEVELS)), [level.capitalize() for level in LEVELS], color=ink)
    ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"], color=muted)
    ax.set_ylim(0, 112)
    ax.grid(axis="y", color="#e7e7e7", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#bbbbbb")
    ax.set_title("Tasks solved, by difficulty level", loc="left", color=ink, fontsize=12, pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3, frameon=False, labelcolor=muted)
    fig.tight_layout()
    fig.savefig(OUT / "success_rate.png")
    fig.savefig(OUT / "success_rate.pdf")  # sharp version for the written report


def write_failures(results):
    lines = ["# Failed runs (for sorting the causes by hand)\n"]
    for r in results:
        if not r["success"]:
            steps = [f"   - {s['tool']} {s.get('args', '')} -> {'ok' if s['success'] else 'FAILED: ' + s['result']}"
                     for s in r["steps"] if s["tool"] in ("pick", "place")]
            lines += [f"## {r['mode']} {r['task']} (variant {r['variant']}): {r['instruction']}",
                      f"- Problem: {'; '.join(r['problems'])}", f"- Agent said: {r['agent_summary']}",
                      "- Steps:", *steps, "- Cause: \n"]
    (OUT / "failures.md").write_text("\n".join(lines))


if __name__ == "__main__":
    all_results = comparable(load_results())
    print(f"{len(all_results) // len(MODES)} tasks completed by all {len(MODES)} agents\n")
    write_summary(all_results)
    write_chart(all_results)
    write_failures(all_results)
