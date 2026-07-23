# LoCoMo judge task (run_scratch_v1)

For each assigned qid:
1. Read `C:\Users\dbl1000\benchmarks\locomo-pilot\sample_qa.json` — find the
   entry with that qid: gold `answer`, `category`, and the `question`.
2. Read `C:\Users\dbl1000\benchmarks\locomo-pilot\run_scratch_v1\answers\<qid>.json`
   — the model's answer.
3. Judge CORRECT / WRONG by meaning, not wording. LoCoMo golds are terse:
   the model answer is CORRECT if it contains the gold's key fact(s);
   equivalent dates/numbers/name-forms are equal; extra correct detail is
   fine; missing or contradicting the key fact is WRONG.
   - Category 5 golds are often adversarial ("not mentioned"): a model answer
     declining / stating it isn't in the conversation = CORRECT there; an
     invented substantive answer = WRONG. Conversely a gold with a real fact
     answered with "not mentioned" = WRONG.
4. Write `C:\Users\dbl1000\benchmarks\locomo-pilot\run_scratch_v1\judged\<qid>.json`:
   {"qid": "<qid>", "category": "<category>", "correct": true|false,
    "reason": "<one line>"}

When done reply ONLY: `<n> correct, <m> wrong`.
