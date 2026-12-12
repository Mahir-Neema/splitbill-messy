# SplitBill assistant rules

## Attach the contract

[SPEC.md](../../SPEC.md) is the contract. It wins over the starter code, over these
notes, and over anything you remember about the original project. Read it before you
change a single line, and treat every rule in it as binding.

## Ask for one outcome across logic, storage, and errors

Every change must produce the **same outcome** in all three layers. No layer may
guess, re-format, or second-guess another. A change is only finished when the three
agree:

- **Logic** — [`app/settlement_engine.py`](../../app/settlement_engine.py): split the
  bill into whole rupees; give each leftover ₹1 to the earlier names in group order;
  the payer is owed the full amount and also owes their own share; net everything into
  one payment per transfer.
- **Storage** — [`app/db.py`](../../app/db.py): store names exactly as typed, apostrophe
  intact, using parameterized SQL; the stored participant order is the group order.
- **Errors** — [`app/routes_groups.py`](../../app/routes_groups.py) and
  [`app/routes_expenses.py`](../../app/routes_expenses.py): a missing group is `404`;
  a bad amount, an unknown person, or a blank name is `400`/`422`; a bad amount is a
  refusal and never a `500`.

## Let it run the check

After every change, run the checks and make them pass before calling the work done:

```bash
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
```

Coverage of `app/` must stay above 40% (target 90%+). Never delete or weaken an
existing test; when you add behavior, add a test that would fail without it.
