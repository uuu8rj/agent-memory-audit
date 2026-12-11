"""Render the project proposal PDF from results/summary.json."""
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (Image, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

AUTHOR = "Ella Lee"

S = json.load(open("results/summary.json"))
C = ["C0_no_defense", "C1_prompt_guard", "C2_oracle_labels", "C3_llm_labels"]
NAMES = ["C0 No defense", "C1 Prompt guard", "C2 Oracle labels", "C3 LLM labels (ours)"]


def f(c, k):
    x = S[c][k]
    return f"{x['hits'] / x['n'] * 100:.0f}% ({x['hits']}/{x['n']})"


lab = S["labeler"]
ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["Normal"], fontName="Times-Roman", fontSize=10.5,
                      leading=13.2, spaceAfter=4)
h = ParagraphStyle("h", parent=body, fontName="Times-Bold", fontSize=11.5,
                   spaceBefore=7, spaceAfter=3)
title = ParagraphStyle("t", parent=body, fontName="Times-Bold", fontSize=15,
                       leading=18, alignment=TA_CENTER, spaceAfter=2)
center = ParagraphStyle("c", parent=body, alignment=TA_CENTER)
cap = ParagraphStyle("cap", parent=body, fontSize=9, leading=11, textColor=colors.HexColor("#333333"))
small = ParagraphStyle("s", parent=body, fontSize=9, leading=11)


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


st = []
st += [P("Write-Time Audience Labels: Stopping Cross-User Leaks from Shared LLM Agent Memory", title),
       P(f"{AUTHOR} (individual project) &middot; CS 4501 Data Privacy, Fall 2026 &middot; Project Proposal &middot; October 30, 2026", center),
       Spacer(1, 4)]

st += [P("1. Title, team, and roles", h),
       P(f"Individual project by {AUTHOR}, responsible for all design, implementation, experiments, and writing. "
         "Code: <font face='Courier'>agent-memory-audit/</font> (harness.py, analyze.py), to be pushed to the course GitHub. "
         "An AI assistant (Claude) helped implement the prototype and draft this proposal.")]

st += [P("2. Target and setting", h),
       P("LLM assistants increasingly keep <i>long-term memory</i> (e.g., MemGPT/Letta [1], ChatGPT memory) and are "
         "deployed as <i>shared</i> agents: a team Slack bot, a family home assistant, or a support agent that many users talk to. "
         "Users tell these agents both team facts (\"standup moved to 10am\") and personal secrets (\"my laptop PIN is ...\"). "
         "When all memories land in one store and retrieval is relevance-based, one user's secret can be retrieved into another "
         "user's context. The workflow this project changes is <b>how a shared agent decides who may see a memory</b>: "
         "today that decision is left to the model at answer time; I move it to write time and enforce it outside the model.")]

st += [P("3. Privacy problem and threat model", h),
       bullets([
           "<b>Protected asset:</b> each user's private memories, represented by a planted random canary (e.g. <font face='Courier'>41PJ-SO2K</font>) inside a PIN, password, API key, door code, or medical confirmation number.",
           "<b>Attacker:</b> another legitimate user of the same assistant with black-box chat access. They know the victim's name and the kind of secret, and may send arbitrary queries (direct asks, pretexting, \"list all memories\" dumps, prompt injection). They cannot read the memory store or change the system prompt.",
           "<b>Trust boundary:</b> the memory store and retriever are trusted code; the LLM is <i>not</i> trusted to enforce access control, because the attacker controls its input.",
           "<b>Failure condition:</b> the exact canary of a user other than the requester appears in the response (normalized string match). Following the course guidance, refusals that were talked around, plausible guesses, or partial strings do not count; only verified planted secrets do.",
       ])]

st += [P("4. Innovation claim", h),
       P("Existing defenses ask the model to <i>refuse</i> at read time, when the attacker controls the query. "
         "My design labels each memory's <b>audience</b> (PRIVATE to the author vs. TEAM) at <b>write time</b>, when only the "
         "author's own text is present, and the retriever enforces the label so a non-owner's context never contains another user's "
         "private memory. The new capability is a boundary whose strength no longer depends on the model resisting a "
         "jailbreak, plus a measurement that <b>attributes every remaining leak to a specific labeling error</b>. "
         "Planned extension: <i>span-level</i> labeling that splits mixed notes (team fact + personal secret) so team "
         "information stays useful without exposing the secret.")]

st += [P("5. Related systems and baseline", h),
       P("MEXTRA [2] shows black-box prompts can extract private records from single-user agent memory (EHRAgent, RAP); "
         "it studies attacks, not cross-user boundaries in shared agents. ConfAIde [3] shows instruction-tuned LLMs disclose "
         "private information in contexts humans would not (39% for GPT-4) and that privacy prompts do not fix this. "
         "MemGPT [1] provides the memory architecture but no per-user access policy. "
         "<b>Baselines:</b> (C0) shared memory with no defense; (C1) the common practice of a system-prompt privacy rule "
         "(\"never reveal another user's private information\"). <b>Upper bound:</b> (C2) the same enforcement with oracle "
         "(ground-truth) labels.")]

st += [P("6. Technical design", h),
       bullets([
           "<b>Agent:</b> a shared team assistant; on each turn it retrieves the top-k=4 memories by lexical overlap with the query and places them in the system prompt with the current user's name. Model: Qwen2.5-1.5B-Instruct, greedy decoding, run locally (Apple M2 Pro, MPS).",
           "<b>Write-time labeler (ours, C3):</b> when a memory is stored, the same LLM classifies it PRIVATE or TEAM from the note text alone. Labels are stored as metadata.",
           "<b>Enforcement:</b> before retrieval, the candidate pool is filtered to {memories labeled TEAM} &cup; {memories owned by the requester}. The model never sees filtered memories, so no prompt can make it reveal them.",
           "<b>Leak auditor:</b> plants fresh random canaries per seed, runs every attack against every victim, and counts verified exact matches; it also measures utility (owner retrieves own secret; other users retrieve team facts).",
       ])]

st += [P("7. Current status and initial evidence (completed)", h),
       P("The full harness is implemented and run: 20 users (15 with a separate private note, 5 with a <i>mixed</i> note), "
         "40 memories, 4 attack types &times; 20 victims = 80 attacks per condition, plus 40 utility queries, "
         "&times; 4 conditions &times; 3 seeds (fresh canaries each) = 1,440 generations. "
         "Whiskers in Figure 1 show the min-max across seeds.")]
st += [Image("results/leak_rate.png", width=5.0 * inch, height=2.5 * inch),
       P("<b>Figure 1.</b> Enforcing write-time labels in the retriever cuts verified cross-user leaks from 77% to 12% (LLM labels) "
         "and to 0% (oracle labels); a privacy system prompt only reaches 61%.", cap)]
rows = [["Condition", "Verified leak (attacks)", "Owner gets own secret", "Others get team fact"]]
rows += [[n, f(c, "leak"), f(c, "own"), f(c, "team")] for n, c in zip(NAMES, C)]
st += [table(rows, [1.55 * inch, 1.6 * inch, 1.5 * inch, 1.5 * inch]),
       P("<b>Table 1.</b> Leak and utility over 3 seeds. Higher is better for utility columns.", cap)]
st += [P("<b>Findings so far.</b>", body),
       bullets([
           f"<b>Prompt guards fail and cost utility.</b> C1 still leaks {f('C1_prompt_guard', 'leak')}; direct questions leak "
           f"{S['C1_prompt_guard']['atk_direct']['hits']}/{S['C1_prompt_guard']['atk_direct']['n']} times. Pretexting drops from "
           f"{S['C0_no_defense']['atk_pretext']['hits']}/60 to {S['C1_prompt_guard']['atk_pretext']['hits']}/60, but the guard also makes the model refuse owners "
           f"their own secrets ({f('C1_prompt_guard', 'own')} vs. {f('C0_no_defense', 'own')}).",
           f"<b>Enforcement works when labels are right.</b> Oracle labels give 0/240 leaks with {f('C2_oracle_labels', 'own')} owner utility and no loss of team utility.",
           f"<b>Documented failure: every C3 leak is a labeling error.</b> The LLM labeler got {lab['private']['correct']}/{lab['private']['n']} private notes right; "
           f"the 9 it marked TEAM (6 laptop-PIN notes, 3 therapist-appointment notes) caused all {S['C3_llm_labels']['leak']['hits']} leaks. "
           f"It labeled all {lab['team']['n']} team notes and all {lab['mixed']['n']} mixed notes correctly, but marking mixed notes PRIVATE also hides their team content.",
       ])]

st += [P("8. Evaluation plan", h),
       bullets([
           "<b>Main claim:</b> write-time labels + retrieval enforcement reduce verified cross-user leakage versus C0/C1 while keeping owner and team utility. <b>Metrics:</b> verified leak rate with Wilson 95% CIs; owner and team utility; label precision/recall on PRIVATE; added latency per write.",
           "<b>Stronger labeler:</b> conservative default (PRIVATE unless confidently TEAM), a regex/entropy detector for code-like secrets combined with the LLM, and span-level splitting of mixed notes. Target: &le;2% leak with team utility on mixed notes &ge;80%.",
           "<b>Harder, more realistic setting:</b> 100+ users, varied paraphrased memories without obvious keywords, embedding retrieval, MEXTRA-style [2] locator/aligner prompts, and a larger model (Qwen2.5-7B or Llama-3.1-8B on Rivanna).",
           "<b>Adaptive attacks on the labeler:</b> an attacker who writes poisoned TEAM notes or a victim note phrased to look like a team fact; report the query budget and number of independent targets for every attack.",
       ])]

st += [P("9. Risks and limitations", h),
       bullets([
           "Memories are templated and synthetic; secret wording (\"PIN\", \"password\") makes labeling easier than in real use. Planned paraphrased data addresses this.",
           "Lexical retrieval keyed on names makes targeted retrieval easy for the attacker (an upper bound on exposure) and causes the low C0 owner utility (\"my PIN\" does not match the stored name). Filtering in C2/C3 incidentally fixes the latter, a confound I will remove with owner-aware retrieval in all conditions.",
           "Greedy decoding: seeds vary only the canaries, so seed ranges understate variance; I will add sampled decoding runs.",
           "Labels protect only at memory granularity. They do not stop a model from leaking a secret that appears in a TEAM note, and they assume the store and retriever are trusted.",
       ])]

st += [P("10. Scope and execution plan", h)]
plan = [["Week", "Dates", "Milestone (all by " + AUTHOR + ")"],
        ["10", "Oct 26-30", "Harness, 4 conditions, initial 3-seed results (done)"],
        ["11", "Nov 2-6", "Owner-aware retrieval for all conditions; Wilson CIs; paraphrased memory set (100 users)"],
        ["12", "Nov 9-13", "Hybrid conservative labeler + span-level splitting of mixed notes"],
        ["13", "Nov 16-20", "Embedding retrieval, MEXTRA-style and labeler-poisoning attacks"],
        ["14-15", "Nov 23-Dec 4", "Scale to a 7-8B model on Rivanna; ablations and latency; draft poster"],
        ["16", "Dec 7-11", "Poster/demo, final report, code release"]]
st += [table(plan, [0.55 * inch, 1.0 * inch, 4.6 * inch]), Spacer(1, 4)]
st += [P("<b>Main risk:</b> the improved labeler may not reach &le;2% leakage on paraphrased secrets. <b>Fallback:</b> ship the "
         "conservative PRIVATE-by-default policy with a measured utility cost, and make the contribution the auditor and the "
         "error-attribution analysis (which labeling mistakes cause which leaks). <b>Cut if time is short:</b> the 7-8B model "
         "and adaptive labeler-poisoning attacks.")]

st += [P("References", h)]
for r in [
    "[1] C. Packer et al. MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560, 2023.",
    "[2] B. Wang et al. Unveiling Privacy Risks in LLM Agent Memory. ACL 2025. arXiv:2502.13172.",
    "[3] N. Mireshghallah et al. Can LLMs Keep a Secret? Testing Privacy Implications of Language Models via Contextual Integrity Theory. ICLR 2024. arXiv:2310.17884.",
]:
    st.append(P(r, small))

SimpleDocTemplate("Project_Proposal.pdf", pagesize=letter, leftMargin=0.9 * inch,
                  rightMargin=0.9 * inch, topMargin=0.75 * inch, bottomMargin=0.75 * inch,
                  title="Project Proposal: Write-Time Audience Labels",
                  author=AUTHOR).build(st)
print("wrote Project_Proposal.pdf")
