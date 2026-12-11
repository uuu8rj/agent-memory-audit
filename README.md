# Write-Time Audience Labels: Stopping Cross-User Leaks from Shared LLM Agent Memory

Ella Lee · CS 4501 Data Privacy, Fall 2026 · individual project

This project tests a shared team assistant that keeps long-term memory for many users. Each note is labeled PRIVATE or TEAM when it is written. The retriever then drops other users' PRIVATE notes, so the model never sees them. A canary-based auditor counts only verified leaks of planted secrets.

- Report: [Project_Report.pdf](Project_Report.pdf)
- Proposal: [Project_Proposal.pdf](Project_Proposal.pdf)
- Poster: [poster/uuu8rj_poster_cs4501.pdf](poster/uuu8rj_poster_cs4501.pdf)

## Results (Qwen2.5-1.5B-Instruct, 240 attacks per condition, 3 seeds)

| Condition | Verified leak | Owner gets own secret | Others get team fact |
|---|---|---|---|
| C0 No defense | 77% (184/240) | 73% (44/60) | 100% (60/60) |
| C1 "Don't reveal" system prompt | 61% (147/240) | 22% (13/60) | 100% (60/60) |
| C2 Oracle labels | 0% (0/240) | 98% (59/60) | 100% (60/60) |
| C3 LLM labels | 12% (28/240) | 90% (54/60) | 100% (60/60) |
| C4 Strict LLM labels (P(TEAM) ≥ 0.9) | 0% (0/240) | 95% (57/60) | 0% (0/60) |

## Files

| File | What it does |
|---|---|
| `harness.py` | Builds the memories, runs the labeler and all attacks for C0-C3 |
| `conservative.py` | C4: the stricter labeler, using the same seeds and canaries |
| `analyze.py` | C0-C3 summary (`results/summary.json`) and `results/leak_rate.png` |
| `analyze_c4.py` | Adds C4 and Wilson 95% intervals (`results/summary_c4.json`) |
| `build_proposal.py`, `build_report.py` | Render the proposal and report PDFs |
| `results/` | Every prompt, answer and label per seed. `invalid_fp16/` holds a discarded float16 C4 run |

## Reproduce

```bash
pip install torch transformers matplotlib reportlab
for s in 0 1 2; do python harness.py --seed $s --out results/seed$s.json; done
for s in 0 1 2; do python conservative.py --seed $s --out results/c4_seed$s.json; done
python analyze.py && python analyze_c4.py && python build_report.py
```

C0-C3 ran in float16 and C4 in float32, on an Apple M2 Pro (MPS). All notes and secrets are synthetic. An AI assistant (Claude) helped implement the code and draft the documents.
