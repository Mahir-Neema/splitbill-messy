"""Turn net balances into the smallest set of transfers.

Walk the people who owe money in group order and pay the people who are owed
money in group order. Each transfer is the smaller of the two amounts still due.
"""

from app.ledger import net_balances
from app.models import transfer_payload


def _money(paise: int) -> str:
    whole, cents = divmod(paise, 100)
    return f"{whole}.{cents:02d}"


def _owe(balances, order):
    side = [(name, -amount) for name, amount in balances.items() if amount < 0]
    side.sort(key=lambda item: order[item[0]])
    return side


def _due(balances, order):
    side = [(name, amount) for name, amount in balances.items() if amount > 0]
    side.sort(key=lambda item: order[item[0]])
    return side


def _match(debts, credits):
    transfers = []
    debtor = creditor = 0
    while debtor < len(debts) and creditor < len(credits):
        owed_name, owed = debts[debtor]
        due_name, due = credits[creditor]
        paid = min(owed, due)
        transfers.append(transfer_payload(owed_name, due_name, _money(paid)))
        if owed == paid:
            debtor += 1
        else:
            debts[debtor] = (owed_name, owed - paid)
        if due == paid:
            creditor += 1
        else:
            credits[creditor] = (due_name, due - paid)
    return transfers


def settle(expenses, participants):
    """Net the expenses, then match the owing side to the owed side in order."""
    balances = net_balances(expenses)
    order = {name: index for index, name in enumerate(participants)}
    return _match(_owe(balances, order), _due(balances, order))
