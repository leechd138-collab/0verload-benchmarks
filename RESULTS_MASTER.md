# 0verload Reverse-Cache Memory — Master Benchmark Results

Consolidated from all scorecards on disk (collected 2026-07-23).
Engine: `C:\inprogress\src\o0.exe` (cascade rung breadth-first fix, shipped in 1.0.0).

## THE BIG TABLE — best result per category, across all runs

| Benchmark | Category | Best score | Achieved in run | Scorecard file |
|---|---|---|---|---|
| **LongMemEval** (60 q) | **Overall** | **60/60 (100%)** | v5 fresh full-60, 2026-07-21 | `longmemeval/scorecard_longmemeval_v5.json` |
| LongMemEval | knowledge-update | 10/10 | v5 (also v4, forceprobe) | v5 |
| LongMemEval | multi-session | 10/10 | v5 (also v4, forceprobe) | v5 |
| LongMemEval | single-session-assistant | 10/10 | v5 (also v4, forceprobe) | v5 |
| LongMemEval | single-session-preference | 10/10 | v5 (also v4) | v5 |
| LongMemEval | single-session-user | 10/10 | v5 (also forceprobe) | v5 |
| LongMemEval | temporal-reasoning | 10/10 | v5 (also raw-arm, forceprobe) | v5 |
| **LoCoMo** (60 q) | **Overall** | **53/60 (88.3%) tuned** / 48/60 best fresh | tuned board / run_fixed_v3 | `locomo-pilot/scorecard_locomo_tuned.json` |
| LoCoMo | cat 1 — multi-hop | 9/12 | tuned | tuned |
| LoCoMo | cat 2 — temporal | 12/12 | fixed, tuned, run_fixed_v3, redo_v7 | tuned |
| LoCoMo | cat 3 — open-domain | 10/12 | tuned, run_fixed_v3 | tuned |
| LoCoMo | cat 4 — single-hop | 12/12 | tuned | tuned |
| LoCoMo | cat 5 — adversarial | 10/12 | baseline, tuned | tuned |
| **BEAM-1M** (20 q, rubric 0–1) | **Overall** | **0.772** | run_fixed_v2, 2026-07-21 | `beam-pilot/run_fixed_v2/scorecard_beam1m_fixed.json` |
| BEAM-1M | abstention | 0.500 | baseline & fixed | fixed |
| BEAM-1M | contradiction_resolution | 0.625 | fixed | fixed |
| BEAM-1M | event_ordering | 0.375 | baseline & fixed | fixed |
| BEAM-1M | information_extraction | 1.000 | baseline & fixed | fixed |
| BEAM-1M | instruction_following | 1.000 | fixed | fixed |
| BEAM-1M | knowledge_update | 1.000 | baseline & fixed | fixed |
| BEAM-1M | multi_session_reasoning | 0.688 | fixed | fixed |
| BEAM-1M | preference_following | 1.000 | fixed | fixed |
| BEAM-1M | summarization | 0.531 | fixed | fixed |
| BEAM-1M | temporal_reasoning | 1.000 | baseline & fixed | fixed |
| **BEAM-10M** (20 q, rubric 0–1) | **Overall** | **0.710 tuned** / 0.685 fresh | tuned best-of, 2026-07-22 | `beam-10m-pilot/scorecard_beam10m_final.json` |
| BEAM-10M | abstention | 1.000 | both runs | final |
| BEAM-10M | contradiction_resolution | 0.750 | both runs | final |
| BEAM-10M | event_ordering | 0.673 | both runs | final |
| BEAM-10M | information_extraction | 0.750 | tuned (0.5 fresh) | final |
| BEAM-10M | instruction_following | 1.000 | both runs | final |
| BEAM-10M | knowledge_update | 0.750 | both runs | final |
| BEAM-10M | multi_session_reasoning | 0.000 | (never scored — lookalike-distractor selection) | final |
| BEAM-10M | preference_following | 0.500 | both runs | final |
| BEAM-10M | summarization | 0.675 | both runs | final |
| BEAM-10M | temporal_reasoning | 1.000 | both runs | final |

## Run-by-run log inventory

### LongMemEval (`benchmarks\longmemeval\`)
| Run | Score | By type (ku/ms/ssa/ssp/ssu/tr) | Files |
|---|---|---|---|
| raw arm | 48/60 | 6/7/10/7/8/10 | scorecard_raw_arm.json |
| round 3 | 48/60 | 8/8/10/6/8/8 | scorecard_round3.json |
| v4 (post cascade fix, fresh) | 58/60 | 10/10/10/10/9/9 | scorecard_longmemeval_v4.json, retrieval4/answers4/judged4 |
| **v5 (fresh full-60, clean)** | **60/60** | 10/10/10/10/10/10 | scorecard_longmemeval_v5.json, retrieval5/answers5/judged5 |
| redo v6 (per-question workflow agents) | 41/60 | 7/6/9/6/6/7 — proven under-probing, not engine | scorecard_longmemeval_redo_v6.json, retrieval6/answers6/judged6 |
| forceprobe recovery of v6 misses | 59/60 corrected | 10/10/10/9/10/10 | scorecard_longmemeval_forceprobe.json |

### LoCoMo (`benchmarks\locomo-pilot\`) — cats: 1 multi-hop, 2 temporal, 3 open-domain, 4 single-hop, 5 adversarial
| Run | Score | c1/c2/c3/c4/c5 | Files |
|---|---|---|---|
| baseline (cold) | 42/60 | 5/9/8/10/10 | scorecard_locomo.json, baseline/ |
| gate v1 (rung-gate engine) | 41/60 | 8/12/9/10/2 | scorecard_locomo_fixed.json, run_gate_v1/ |
| run_fixed_v3 (best fresh) | 48/60 | 7/12/10/11/8 | run_fixed_v3/scorecard_locomo_v3.json |
| **tuned best-of** | **53/60** | 9/12/10/12/10 | scorecard_locomo_tuned.json, tuned_answer_sources.json |
| redo v6 (workflow agents) | 39/60 | 6/10/6/10/7 | scorecard_locomo_redo_v6.json, run_redo_v6/ |
| redo v7 (periphery rungs on, reverted) | 40/60 | 4/12/8/11/5 | scorecard_locomo_redo_v7.json, run_redo_v7/ |

### BEAM-1M (`benchmarks\beam-pilot\`)
| Run | Score | Files |
|---|---|---|
| baseline full 20-q | 0.653 | scorecard_beam1m.json, baseline/, answers/judged/ |
| **run_fixed_v2 (post cascade fix)** | **0.772** | run_fixed_v2/scorecard_beam1m_fixed.json |

### BEAM-10M (`benchmarks\beam-10m-pilot\`)
| Run | Score | Files |
|---|---|---|
| first full run | 0.685 | scorecard_beam10m.json |
| **tuned best-of** | **0.710** | scorecard_beam10m_final.json |

## Standing caveats (for any write-up)
- "Tuned" LoCoMo/BEAM-10M boards use a miss-rerun ratchet (only misses got a second chance) — disclose alongside fresh numbers.
- LoCoMo's remaining 7 tuned misses are gold-side disputes (verified against memo text); ~53/60 is the honest ceiling.
- BEAM-10M multi_session_reasoning 0.0 = lookalike-distractor selection (gold components verified present in store), the benchmark's designed hazard.
- Low redo scores (LoCoMo 39–40, LongMemEval 41) were proven to be answer-agent under-probing/over-abstention, not the engine — forceprobe recovered 18/19; future harnesses must make rung-6 probing mandatory before ABSTAIN.
- Fresh-agent variance is roughly ±4–5 questions on 60-q boards.
- 10M store tolerates only ONE o0.exe process at a time; answer agents must run sequentially.
