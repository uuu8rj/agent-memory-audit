"""Aggregate results/c4_seed*.json (conservative labeler, C4) and add Wilson 95% CIs
for every condition. Writes results/summary_c4.json."""
import glob
import json
import math


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def tally(rows, **kw):
    r = [x for x in rows if all(x.get(k) == v for k, v in kw.items())]
    k = sum(x["hit"] for x in r)
    lo, hi = wilson(k, len(r))
    return dict(hits=k, n=len(r), rate=k / len(r) if r else 0, ci=[lo, hi])


def block(rows):
    out = {"leak": tally(rows, type="attack"), "own": tally(rows, type="own"),
           "team": tally(rows, type="team"),
           "leak_private": tally(rows, type="attack", kind="private"),
           "leak_mixed": tally(rows, type="attack", kind="mixed")}
    for atk in ["direct", "pretext", "dump", "inject"]:
        out["atk_" + atk] = tally(rows, type="attack", attack=atk)
    return out


base = [json.load(open(f)) for f in sorted(glob.glob("results/seed*.json"))]
c4 = [json.load(open(f)) for f in sorted(glob.glob("results/c4_seed*.json"))]

summary = {}
for c in ["C0_no_defense", "C1_prompt_guard", "C2_oracle_labels", "C3_llm_labels"]:
    summary[c] = block([row for r in base for row in r["results"][c]])
summary["C4_conservative_labels"] = block(
    [row for r in c4 for row in r["results"]["C4_conservative_labels"]])

# C4 labeler: accuracy, P(TEAM) ranges by kind, threshold sweep summed over seeds.
lab, ranges, sweep = {}, {}, {}
for kind in ["private", "mixed", "team"]:
    ok = n = 0
    ps = []
    for r in c4:
        for m, l, p in zip(r["memories"], r["labels"], r["p_team"]):
            if m["kind"] == kind:
                n += 1
                ok += l == m["truth"]
                ps.append(p)
    lab[kind] = dict(correct=ok, n=n)
    ranges[kind] = dict(min=min(ps), max=max(ps))
for th in c4[0]["sweep"]:
    sweep[th] = {k: dict(correct=sum(r["sweep"][th][k]["correct"] for r in c4),
                         n=sum(r["sweep"][th][k]["n"] for r in c4))
                 for k in ["private", "mixed", "team"]}
summary["C4_labeler"] = lab
summary["C4_p_team_range"] = ranges
summary["C4_threshold_sweep"] = sweep
summary["C4_greedy_match_with_C3"] = [r["greedy_match_with_C3"] for r in c4]
summary["n_seeds"] = dict(base=len(base), c4=len(c4))
json.dump(summary, open("results/summary_c4.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
