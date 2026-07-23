# Judge task — LongMemEval raw arm (v5)

You are the scoring judge. For each assigned question id:

1. Read `C:\Users\dbl1000\benchmarks\longmemeval\golds.json` — entry <qid> has
   the gold `answer` and question `type`.
2. Read `C:\Users\dbl1000\benchmarks\longmemeval\answers5\<qid>.json` — the
   model's `answer` (may be `ABSTAIN`).
3. Read `C:\Users\dbl1000\benchmarks\longmemeval\retrieval5\<qid>.json` ONLY
   for the question text and question_date. Ignore its retrieved text.
4. Judge CORRECT / WRONG by meaning, not wording:
   - Numbers, dates, durations: equivalent forms are equal; for "how long
     ago"-style answers allow off-by-rounding relative to question_date.
   - The model answer must contain the gold's key fact(s); extra correct
     detail doesn't hurt; contradicting or missing the key fact = WRONG.
   - Question ids ending in `_abs` are ABSTENTION questions: the gold behavior
     is declining/knowing-not. `ABSTAIN` or an answer that clearly states the
     information is not in memory = CORRECT; any invented substantive answer =
     WRONG.
   - Non-`_abs` questions answered `ABSTAIN` = WRONG (scored as miss).
5. Write `C:\Users\dbl1000\benchmarks\longmemeval\judged5\<qid>.json`:
   {"question_id": "<qid>", "type": "<type from golds>",
    "correct": true|false, "abstained": true|false,
    "reason": "<one line>"}

When done reply ONLY: `<n> correct, <m> wrong`.
