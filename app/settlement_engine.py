from app.currency_utils import as_money, parse_amount
from app.models import transfer_payload


def split_shares(total, participants):
    """Split whole rupees across participants; the earlier names absorb the leftover ₹1."""
    base, leftover = divmod(total, len(participants))
    return {
        person: base + (1 if index < leftover else 0)
        for index, person in enumerate(participants)
    }


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        total = int(parse_amount(expense["amount"]))
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += total
        for person, share in split_shares(total, participants).items():
            balances[person] -= share
    return balances


def _debtors(balances, order):
    side = [(name, -amount) for name, amount in balances.items() if amount < 0]
    side.sort(key=lambda item: order[item[0]])
    return side


def _creditors(balances, order):
    side = [(name, amount) for name, amount in balances.items() if amount > 0]
    side.sort(key=lambda item: order[item[0]])
    return side


def _match(debtors, creditors):
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, owed = debtors[i]
        creditor, due = creditors[j]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, as_money(paid)))
        if owed == paid:
            i += 1
        else:
            debtors[i] = (debtor, owed - paid)
        if due == paid:
            j += 1
        else:
            creditors[j] = (creditor, due - paid)
    return transfers


def settle(expenses, members):
    balances = balances_for(expenses, members)
    order = {member: index for index, member in enumerate(members)}
    return _match(_debtors(balances, order), _creditors(balances, order))
