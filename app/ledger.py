"""Turn every expense into shares and net the balances.

A bill is split into whole rupees. Each leftover rupee goes to the participant
with the fewest leftover rupees so far; ties go to the earlier name on the bill.
Anything under a rupee stays with the earliest name and never counts.
"""


def _paise(amount) -> int:
    text = str(amount).strip()
    if "." not in text:
        text = text + ".00"
    whole, frac = text.split(".", 1)
    return int(whole) * 100 + int(frac[:2])


def _leftover_order(counts, participants):
    """Rank who takes the next leftover rupee: fewest so far, then earliest."""
    return sorted(range(len(participants)), key=lambda index: (counts[participants[index]], index))


def _split(counts, total, participants):
    """Split one bill into per-person paise and move the leftover rupees."""
    rupees, dust = divmod(total, 100)
    base, extra = divmod(rupees, len(participants))
    shares = [base * 100] * len(participants)
    for index in _leftover_order(counts, participants)[:extra]:
        shares[index] += 100
        counts[participants[index]] += 1
    if dust:
        shares[0] += dust
    return shares


def net_balances(expenses) -> dict:
    """Net every expense; the smallest leftover counts pick up the extra rupees."""
    counts = {}
    balances = {}
    for expense in expenses:
        total = _paise(expense["amount"])
        participants = [str(person) for person in expense["participants"]]
        for name in participants:
            counts.setdefault(name, 0)
        payer = str(expense["payer"])
        balances[payer] = balances.get(payer, 0) + total
        for name, share in zip(participants, _split(counts, total, participants), strict=True):
            balances[name] = balances.get(name, 0) - share
    return {name: paise for name, paise in balances.items() if paise}
