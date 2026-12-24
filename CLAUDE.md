# ParkShare+ notes for Claude Code

Flask + MySQL parking marketplace for Chennai, with LLM search. Read README.md first.

- Praveen must be able to explain every change in an interview. Prefer simple code and say why you chose it.
- All filters, from the form or the model, go through `filters.clean()`. Don't bypass it.
- Bookings are only made in `booking.book()`, inside its transaction and row lock.
- `payments.settle()` is the only place an online payment confirms a booking, after the signature check.
- The assistant's tools must never book, pay or cancel. Keep its limits in code, not only in the prompt.
- Database changes go in `database/upgrades.sql` and must only add things.
- `.env` holds secrets. Never commit it or print it.
- Don't put a score in README.md unless `evals/run_eval.py` produced it. Don't edit expected answers just to raise a score.
- Run `pytest` before each commit.

## Next steps
1. When the model's daily limit allows, run `evals/run_eval.py` and `evals/run_assistant_eval.py`, and record the scores in README.md.
2. `evals/holdout.jsonl` has now been seen. Write new unseen queries before the next prompt change.
3. Add Razorpay test keys and try a real test payment.
