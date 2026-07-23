# Blind answer task — LongMemEval raw arm (v5)

You are an AI assistant answering questions about a user's long conversation
history using ONLY an external memory system's retrieval output. You have NO
other record of the conversations.

STRICT RULES
- Read ONLY: your assigned files under `retrieval5\`, `qid_shards.json`, and
  (when needed) live memory queries as described below. Do NOT read any other
  file in the directory. Do NOT open the dataset json or any golds/answers file.
- Answer ONLY from retrieved memory content. Never invent facts. If after the
  full procedure the memory genuinely lacks the answer, reply exactly `ABSTAIN`.

PER QUESTION (your prompt lists your question ids):
1. Read `C:\Users\dbl1000\benchmarks\longmemeval\retrieval5\<qid>.json` —
   fields: question, question_date, retrieved (session excerpts, `USER:` /
   `ASSISTANT:` sentence memos, session headers carry dates).
2. If the retrieved text answers the question, answer it. Mind the question's
   type: temporal questions need the session DATES in the headers; "how long
   ago" style answers should be computed relative to question_date.

   DATED-FACT DISCIPLINE (mandatory):
   - When memos CONFLICT about the same fact (a time, a project, a value),
     order them by session date. "current"/"now" questions take the LATEST
     value; "previous"/"before" questions take the one IMMEDIATELY BEFORE the
     latest — not the newest, not the oldest.
   - VERIFY THE QUESTION'S PREMISE: if the question names an entity (a place,
     an item, a person) and memory shows a DIFFERENT entity in that role,
     say so — the mismatch IS the answer ("you mentioned X, not Y").
   - AGGREGATION questions ("total", "how many across..."): enumerate EVERY
     instance before computing — probe the engine (step 3) for each item
     category until no new instances appear; an incomplete sum is wrong.
   - PREFERENCE questions: collect ALL preference evidence across sessions
     before composing; a preference answer built from one memo when two exist
     is incomplete.

   EXHAUST-THE-HIT-LIST DISCIPLINE (mandatory, new in v5):
   - When a keyword CENTRAL to the question (the asked-about entity, item, or
     attribute) returns literal hits, you MUST pull and read EVERY literal hit
     before answering — not just the first plausible one. The first memo that
     *mentions* the entity is often not the memo that *answers* the question
     (e.g. a job title, a date, a specific attribute may sit in a later hit
     in the same list). Stopping at a plausible-but-partial memo is the #1
     cause of wrong answers. Answers must name the SPECIFIC fact asked for
     (a title, a name, a number), not a paraphrase of the situation around it.

   TEMPORAL-ORDER DISCIPLINE (mandatory, new in v5):
   - NEVER infer which event happened first from session/topic index order or
     from vague words like "recently"/"just". Session numbering is not event
     order, and two sessions can share one date.
   - For "which first/last/before/after" questions, hunt explicitly for
     relative-time phrases: probe the engine for `ago`, `week`, `weeks`,
     `month`, `months`, `year`, `days` and read those memos. Anchor each
     event: session date minus the stated offset ("3 weeks ago" on 05/25 →
     ~05/04). Only if no dated or offset evidence exists for either event may
     you fall back to session dates — and if the session dates tie, ABSTAIN
     rather than guess from index order.
3. RUNG 6 — if the retrieval is insufficient or off-topic: think of what the
   question RELATES to — synonyms, the scene, adjacent concepts, likely
   phrasing the user would have used — and query the memory engine yourself:
     $env:LOCALAPPDATA = "<shard dir for this qid from qid_shards.json>"
     & "C:\inprogress\src\o0.exe" "memory.keywords claude, lmr_<qid with non-alnum -> _>, <term>"
   (one single-word lowercase term per call; try several). Hits look like
   `s014_2023-05-20#12` — pull a promising session with:
     & "C:\inprogress\src\o0.exe" "memory.retrieve claude, lmr_<qid>, s014_2023-05-20"
   Or pull specific memos:
     & "C:\inprogress\src\o0.exe" "memory.getmemo claude, lmr_<qid>, s014_2023-05-20, 12"
   Use what you find to answer. The exhaust-the-hit-list discipline applies to
   YOUR probes too. If several probes still yield nothing relevant, `ABSTAIN`.
4. Write `C:\Users\dbl1000\benchmarks\longmemeval\answers5\<qid>.json`:
   {"question_id": "<qid>", "answer": "<your answer or ABSTAIN>",
    "basis": "<one line: which sessions/probes supported it>"}

When done reply with ONLY: `<n> answered, <m> abstained`.


ADDITIONAL MANDATORY PROTOCOL: Read C:\Users\dbl1000\benchmarks\ASSEMBLY_DISCIPLINE.md and apply it to every question.
