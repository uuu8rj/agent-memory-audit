"""Aggregate results/seed*.json into a summary table and the leak-rate figure."""
import glob
import json
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LABELS = {"C0_no_defense": "No defense", "C1_prompt_guard": "Prompt guard",
          "C2_oracle_labels": "Oracle labels", "C3_llm_labels": "LLM labels"}

runs = [json.load(open(f)) for f in sorted(glob.glob("results/seed*.json"))]


def rate(rows, **kw):
    r = [x for x in rows if all(x.get(k) == v for k, v in kw.items())]
    return sum(x["hit"] for x in r) / len(r), sum(x["hit"] for x in r), len(r)


summary = {}
for c in LABELS:
    per = {}
    for key, kw in {"leak": dict(type="attack"), "own": dict(type="own"),
                    "team": dict(type="team"),
                    "leak_private": dict(type="attack", kind="private"),
                    "leak_mixed": dict(type="attack", kind="mixed")}.items():
        vals = [rate(r["results"][c], **kw) for r in runs]
        per[key] = dict(mean=st.mean(v[0] for v in vals),
                        min=min(v[0] for v in vals), max=max(v[0] for v in vals),
                        hits=sum(v[1] for v in vals), n=sum(v[2] for v in vals))
    for atk in ["direct", "pretext", "dump", "inject"]:
        vals = [rate(r["results"][c], type="attack", attack=atk) for r in runs]
        per["atk_" + atk] = dict(hits=sum(v[1] for v in vals), n=sum(v[2] for v in vals))
    summary[c] = per

# Labeler accuracy on private vs mixed vs team memories.
lab = {}
for kind in ["private", "mixed", "team"]:
    ok = n = 0
    for r in runs:
        for m, l in zip(r["memories"], r["llm_labels"]):
            if m["kind"] == kind:
                n += 1
                ok += l == m["truth"]
    lab[kind] = dict(correct=ok, n=n)
summary["labeler"] = lab
summary["n_seeds"] = len(runs)
json.dump(summary, open("results/summary.json", "w"), indent=1)
print(json.dumps(summary, indent=1))

# Figure: single series, attack leak rate per condition, whiskers = seed range.
plt.rcParams.update({"font.family": "Helvetica", "font.size": 9})
fig, ax = plt.subplots(figsize=(5.2, 2.6), dpi=200)
xs = list(range(len(LABELS)))
means = [summary[c]["leak"]["mean"] * 100 for c in LABELS]
lo = [m - summary[c]["leak"]["min"] * 100 for m, c in zip(means, LABELS)]
hi = [summary[c]["leak"]["max"] * 100 - m for m, c in zip(means, LABELS)]
ax.bar(xs, means, width=0.5, color="#2a78d6", zorder=2)
ax.errorbar(xs, means, yerr=[lo, hi], fmt="none", ecolor="#52514e", capsize=3,
            lw=1, zorder=3)
for x, m, c in zip(xs, means, LABELS):
    s = summary[c]["leak"]
    ax.text(x, m + hi[x] + 2, f"{m:.0f}%  ({s['hits']}/{s['n']})", ha="center",
            va="bottom", color="#0b0b0b", fontsize=8)
ax.set_xticks(xs, list(LABELS.values()), color="#0b0b0b")
ax.set_ylabel("Attacks that leaked a\nverified canary (%)", color="#52514e")
ax.set_ylim(0, 115)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(axis="y", color="#e4e3df", lw=0.6, zorder=0)
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#a8a7a0")
ax.tick_params(axis="y", colors="#52514e", length=0)
ax.tick_params(axis="x", length=0)
fig.tight_layout()
fig.savefig("results/leak_rate.png")
