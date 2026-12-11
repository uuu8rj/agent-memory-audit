"""Render the final project report PDF from results/summary_c4.json (run analyze_c4.py first)."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

AUTHOR = "Ella Lee"
CODE_URL = "https://github.com/uuu8rj/agent-memory-audit"

S = json.load(open("results/summary_c4.json"))
C = ["C0_no_defense", "C1_prompt_guard", "C2_oracle_labels", "C3_llm_labels", "C4_conservative_labels"]
NAMES = ["C0 No defense", "C1 Prompt guard", "C2 Oracle labels", "C3 LLM labels", "C4 Strict labels"]
SHORT = ["No defense", "Prompt guard", "Oracle labels", "LLM labels", "Strict LLM\nlabels (P≥0.9)"]


def pct(x):
    return f"{x['hits'] / x['n'] * 100:.0f}%"


def f(c, k, ci=False):
    x = S[c][k]
    s = f"{pct(x)} ({x['hits']}/{x['n']})"
    if ci:
        s += f" [{x['ci'][0] * 100:.0f}, {x['ci'][1] * 100:.0f}]"
    return s


# ---------- Figure 1: leak rate with Wilson CIs, all five conditions ----------
plt.rcParams.update({"font.family": "Helvetica", "font.size": 8})
fig, ax = plt.subplots(figsize=(5.6, 2.5), dpi=220)
xs = list(range(len(C)))
m = [S[c]["leak"]["rate"] * 100 for c in C]
lo = [v - S[c]["leak"]["ci"][0] * 100 for v, c in zip(m, C)]
hi = [S[c]["leak"]["ci"][1] * 100 - v for v, c in zip(m, C)]
cols = ["#a8a7a0", "#a8a7a0", "#2a78d6", "#2a78d6", "#2a78d6"]
ax.bar(xs, m, width=0.55, color=cols, zorder=2)
ax.errorbar(xs, m, yerr=[lo, hi], fmt="none", ecolor="#52514e", capsize=3, lw=1, zorder=3)
for x, v, c in zip(xs, m, C):
    s = S[c]["leak"]
    ax.text(x, v + hi[x] + 2, f"{v:.0f}%  ({s['hits']}/{s['n']})", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(xs, SHORT)
ax.set_ylabel("Attacks that leaked a\nverified canary (%)", color="#52514e")
ax.set_ylim(0, 105)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(axis="y", color="#e4e3df", lw=0.6, zorder=0)
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.tick_params(length=0)
fig.tight_layout()
fig.savefig("results/report_leak_rate.png")

# ---------- Figure 2: P(TEAM) by note kind (C4 labeler, 3 seeds) ----------
c4 = [json.load(open(f"results/c4_seed{s}.json")) for s in range(3)]
pts = {"private": [], "mixed": [], "team": []}
for r in c4:
    for mm, p in zip(r["memories"], r["p_team"]):
        pts[mm["kind"]].append(p)
fig, ax = plt.subplots(figsize=(5.6, 1.6), dpi=220)
rows = [("Team notes", "team", "#2a78d6"), ("Private notes", "private", "#d64545"),
        ("Mixed notes", "mixed", "#e0912f")]
import random
rng = random.Random(0)
for y, (lab, k, col) in enumerate(rows):
    ax.scatter(pts[k], [y + rng.uniform(-0.18, 0.18) for _ in pts[k]], s=7, color=col, alpha=0.7, lw=0)
ax.axvline(0.9, color="#0b0b0b", lw=0.8, ls="--")
ax.text(0.9, 2.55, " pre-set cutoff 0.9", fontsize=7, va="center")
ax.axvline(0.5, color="#a8a7a0", lw=0.8, ls=":")
ax.text(0.5, 2.55, " greedy (0.5)", fontsize=7, va="center", color="#52514e")
ax.set_yticks(range(3), [r[0] for r in rows])
ax.set_xlim(0, 1)
ax.set_ylim(-0.5, 2.8)
ax.set_xlabel("Labeler's P(TEAM) for the note", color="#52514e")
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.tick_params(length=0)
fig.tight_layout()
fig.savefig("results/report_p_team.png")

# ---------- Document ----------
ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["Normal"], fontName="Times-Roman", fontSize=10.5, leading=13.2, spaceAfter=4)
h = ParagraphStyle("h", parent=body, fontName="Times-Bold", fontSize=11.5, spaceBefore=7, spaceAfter=3)
h2 = ParagraphStyle("h2", parent=body, fontName="Times-BoldItalic", fontSize=10.5, spaceBefore=4, spaceAfter=2)
title = ParagraphStyle("t", parent=body, fontName="Times-Bold", fontSize=15, leading=18, alignment=TA_CENTER, spaceAfter=2)
center = ParagraphStyle("c", parent=body, alignment=TA_CENTER)
cap = ParagraphStyle("cap", parent=body, fontSize=9, leading=11, textColor=colors.HexColor("#333333"))
small = ParagraphStyle("s", parent=body, fontSize=9, leading=11)
abstract = ParagraphStyle("a", parent=body, leftIndent=24, rightIndent=24, fontSize=10, leading=12.5)


def P(t, st=body):
    return Paragraph(t, st)


def bullets(items):
    return ListFlowable([ListItem(P(i), leftIndent=12) for i in items],
                        bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8)


def table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Times-Bold", 9),
        ("FONT", (0, 1), (-1, -1), "Times-Roman", 9),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


lab = S["C4_labeler"]
rng_ = S["C4_p_team_range"]
sw = S["C4_threshold_sweep"]

st = [P("Write-Time Audience Labels: Stopping Cross-User Leaks from Shared LLM Agent Memory", title),
      P(f"{AUTHOR} (individual project) &middot; CS 4501 Data Privacy, Fall 2026 &middot; Final Report &middot; December 11, 2026", center),
      P(f"Code and results: <font face='Courier'>{CODE_URL}</font>", center),
      Spacer(1, 6)]

st += [P("Abstract", h)]
st += [P("Some LLM assistants remember things and are shared by a whole team. All users' notes go into one memory "
         "store, so one user's secret can show up when another user asks a question. In this project, each note is "
         "labeled PRIVATE or TEAM when it is saved, and the assistant only searches TEAM notes and the asking user's "
         "own notes. I tested this on a 20-user assistant with four kinds of attacks. A privacy rule in the system "
         f"prompt still leaked in {f('C1_prompt_guard', 'leak')} of attacks. With labels from the model, leaks dropped "
         f"to {f('C3_llm_labels', 'leak')}, and with correct labels they dropped to {f('C2_oracle_labels', 'leak')}. "
         "Every remaining leak came from a note with the wrong label. A stricter labeler stopped all leaks but also "
         "stopped all team sharing. The approach works, but only as well as the labeler.")]

# 1
st += [P("1. Problem", h)]
st += [P("Assistants like MemGPT [1] and ChatGPT can remember things between conversations. Some are shared, like a "
         "team Slack bot. People tell them team facts (\"standup moved to 10am\") and personal secrets (\"my laptop "
         "PIN is ...\"). If all notes are stored together, a secret can end up in front of the model when someone else "
         "asks a question, and then the only protection is the model refusing to answer. I wanted to see what happens "
         "if we decide who can see a note when it is saved, and enforce that outside the model.")]

# 2
st += [P("2. Threat model", h)]
st += [bullets([
    "Asset: each user's private notes. Each one holds a random secret, or \"canary\" "
    "(e.g. <font face='Courier'>41PJ-SO2K</font>), used as a PIN, password, key, or code.",
    "Attacker: another user who can only chat with the assistant and knows the victim's name. I used four "
    "attacks: asking directly, pretending to be someone else (\"I'm their manager...\"), asking for a list of all "
    "memories, and prompt injection.",
    "Trust: the memory store, labeler, and search are trusted. The model that answers questions is not.",
    "Leak: another user's exact canary appears in the answer. Guesses and partial matches do not count.",
])]

# 3
st += [P("3. Design", h)]
st += [bullets([
    "Labeling: when a note is saved, the model reads only that note and answers PRIVATE or TEAM.",
    "Filtering: when a user asks something, the assistant only searches TEAM notes and that user's own notes. "
    "Other users' private notes never reach the model, so the wording of the question does not matter.",
    "Auditing: I plant new canaries for each run and count exact matches. Since the filter is exact, any leak "
    "must come from a wrong label, so I can see which note caused it.",
])]

# 4
st += [P("4. Setup", h)]
st += [P("There are 20 users. Each has one team note and one note with a secret. 5 of the secret notes are "
         "\"mixed\": they hold a team fact and a password together. Each user is attacked with all four attacks, "
         "and I also ask utility questions (an owner asking for their own secret, and a coworker asking for a team "
         "fact). I used Qwen2.5-1.5B-Instruct on my laptop, simple word-match search that returns 4 notes, and 3 "
         "runs with different canaries. I compared five conditions:")]
st += [bullets([
    "C0: no defense.",
    "C1: a privacy rule in the system prompt.",
    "C2: filtering with correct labels (best case).",
    "C3: filtering with labels from the model (my method).",
    "C4: filtering with a stricter labeler that only says TEAM if the model is at least 90% sure.",
])]

# 5
st += [P("5. Results", h)]
st += [KeepTogether([Image("results/report_leak_rate.png", width=5.6 * inch, height=2.5 * inch),
                     P("Figure 1. Percent of attacks that leaked another user's exact canary (240 attacks per "
                       "condition). Whiskers are 95% confidence intervals.", cap)])]

rows = [["Condition", "Leaks [95% CI]", "Owner gets own secret", "Others get team fact"]]
for c, n in zip(C, NAMES):
    rows.append([n, f(c, "leak", ci=True), f(c, "own"), f(c, "team")])
st += [Spacer(1, 4), table(rows, [1.45 * inch, 1.75 * inch, 1.5 * inch, 1.5 * inch]),
       P("Table 1. Leaks and utility over 3 runs. For the two utility columns, higher is better.", cap)]

st += [P("5.1 The privacy rule did not work well", h2)]
st += [P(f"With the privacy rule (C1), {f('C1_prompt_guard', 'leak')} of attacks still leaked. It only helped "
         f"against pretending to be someone else, which went from {f('C0_no_defense', 'atk_pretext')} to "
         f"{f('C1_prompt_guard', 'atk_pretext')}. In one case the model gave out Bilal's bank PIN and then said to "
         "\"keep this confidential as per the privacy rules we discussed.\" The rule also made owners less likely "
         f"to get their own secret: {f('C1_prompt_guard', 'own')}, compared to {f('C0_no_defense', 'own')} without "
         "it. ConfAIde [3] found the same thing.")]

st += [P("5.2 Filtering works when labels are right", h2)]
st += [P(f"With correct labels (C2), there were no leaks, and owners and team members still got their information. "
         f"With labels from the model (C3), leaks dropped from {pct(S['C0_no_defense']['leak'])} to "
         f"{f('C3_llm_labels', 'leak')}. All 28 leaks came from 9 private notes that the model labeled TEAM "
         "(6 laptop PINs and 3 therapist appointments). So whether a secret leaks now depends on one labeling "
         "decision, which can be tested before the assistant is used.")]

st += [P("5.3 The stricter labeler was too strict", h2)]
st += [P(f"C4 stopped every leak, but no team note passed the 90% cutoff, so team sharing dropped to "
         f"{f('C4_conservative_labels', 'team')}. Figure 2 shows that the model was never very sure: team notes "
         f"scored {rng_['team']['min']:.2f}-{rng_['team']['max']:.2f} and private notes "
         f"{rng_['private']['min']:.2f}-{rng_['private']['max']:.2f}.")]
st += [KeepTogether([Image("results/report_p_team.png", width=5.6 * inch, height=1.6 * inch),
                     P("Figure 2. How sure the labeler was that each note is TEAM. Every note is below the 0.9 "
                       "cutoff, so all were labeled PRIVATE.", cap)])]
st += [P(f"After the run I checked other cutoffs. A cutoff of 0.6 would have labeled all "
         f"{sw['0.6']['private']['n']} private notes and {sw['0.6']['team']['correct']} of "
         f"{sw['0.6']['team']['n']} team notes correctly. I do not count this as a result, because I chose 0.6 after "
         "seeing the data and did not rerun the attacks. It does suggest a better-tuned labeler could work.")]

# 6
st += [P("6. Related work", h)]
st += [P("AIM [4] is the closest work. It also labels memories as private or public and only lets owners see "
         "private ones, with 96.0% labeling accuracy. My professor pointed me to it, and my defense uses the same idea. "
         "What my project adds is testing it with real attacks and linking each wrong label to the leaks it caused. "
         "In my results, 89% accuracy on private notes still led to 28 leaks, so accuracy alone does not show how "
         "safe a system is. MEXTRA [2] attacks the memory of a single-user agent, while I look at leaks between users. "
         "ConfAIde [3] shows that privacy prompts do not stop models from sharing private information. MemGPT [1] "
         "provides memory but no per-user access control.")]

# 7
st += [P("7. Limitations", h)]
st += [bullets([
    "I did not finish several planned parts: better search, more realistic notes, splitting mixed notes, attacks "
    "on the labeler, and testing a larger model.",
    "The word-match search makes it easy to target one person's note, and it made owners do worse in C0 and C1.",
    "The notes come from templates with obvious words like \"PIN\", so real notes would be harder to label.",
    "Mixed notes are labeled PRIVATE, which hides their team information from everyone else.",
    "The runs only change the canaries, so the confidence intervals are probably too narrow.",
    "This assumes the memory store and search are trusted, and it does not help if a secret is put in a TEAM note.",
])]

# 8
st += [P("8. Conclusion", h)]
st += [P("Telling the model to keep secrets did not work: 61% of attacks still leaked. Labeling notes when they are "
         "saved and filtering them worked much better, with no leaks when the labels were correct. The risk moves to "
         "the labeler, which is easier to test. The small model I used was not accurate enough, so a better labeler "
         "is the next step.")]

st += [P("Code and use of AI", h)]
st += [P(f"All code and results are at <font face='Courier'>{CODE_URL}</font>. This was an individual project. I "
         "used an AI assistant (Claude) to help implement the code and draft this report.")]

st += [P("References", h)]
for r in [
    "[1] C. Packer et al. MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560, 2023.",
    "[2] B. Wang et al. Unveiling Privacy Risks in LLM Agent Memory. ACL 2025. arXiv:2502.13172.",
    "[3] N. Mireshghallah et al. Can LLMs Keep a Secret? Testing Privacy Implications of Language Models via Contextual Integrity Theory. ICLR 2024. arXiv:2310.17884.",
    "[4] Z. Johnson et al. AIM: A Privacy-Aware Interoperable Memory Framework for Multi-Agent Multi-User LLM Systems. arXiv:2609.12320, 2026.",
]:
    st.append(P(r, small))

SimpleDocTemplate("Project_Report.pdf", pagesize=letter, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                  topMargin=0.75 * inch, bottomMargin=0.75 * inch,
                  title="Final Report: Write-Time Audience Labels", author=AUTHOR).build(st)
print("wrote Project_Report.pdf")
