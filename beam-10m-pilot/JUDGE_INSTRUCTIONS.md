# BEAM-10M judge task — official rubric protocol

For each assigned qid:
1. Read `C:\Users\dbl1000\benchmarks\beam-10m-pilot\questions_key.json` (entry
   <qid>: `rubric` = list of criteria, `ideal` = reference answer) and
   `C:\Users\dbl1000\benchmarks\beam-10m-pilot\questions_blind.json` (the
   question text), and `answers\<qid>.json` (the model answer).
2. Score EACH rubric item independently against the model answer, per BEAM's
   judge rules: judge by meaning; numbers/dates in equivalent forms are
   equal; ignore style/verbosity; positive requirements need the element
   present and accurate; negative constraints need it absent AND the answer
   responsive. Score per item: 1.0 (complete), 0.5 (partial), 0.0 (none/
   non-responsive).
3. llm_judge_score = mean of the item scores.
4. Write `C:\Users\dbl1000\benchmarks\beam-10m-pilot\judged\<qid>.json`:
   {"question_id": "<qid>", "type": "<type>", "item_scores": [..],
    "llm_judge_score": <0..1>, "reason": "<one line>"}

When done reply ONLY: `<mean of your llm_judge_scores to 3 decimals> over <n> questions`.
