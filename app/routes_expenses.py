from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.currency_utils import parse_amount
from app.db import get_group, insert_expense, list_expenses
from app.exceptions import swallow
from app.models import expense_payload
from app.notifications import format_summary
from app.settlement_engine import settle

router = APIRouter()


def _load_group(group_id):
    group = get_group(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="group not found")
    return group


def _validate_payer(payload, members):
    payer = payload.get("payer")
    if not isinstance(payer, str) or not payer.strip():
        raise HTTPException(status_code=400, detail="payer is required")
    if payer not in members:
        raise HTTPException(status_code=400, detail="payer is not in the group")
    return payer


def _validate_people(payload, members):
    chosen = payload.get("participants")
    if chosen is None or chosen == []:
        return list(members)
    if not isinstance(chosen, list):
        raise HTTPException(status_code=400, detail="participants must be a list")
    for person in chosen:
        if not isinstance(person, str) or not person.strip():
            raise HTTPException(status_code=400, detail="blank participant")
        if person not in members:
            raise HTTPException(status_code=400, detail="participant is not in the group")
    if len(set(chosen)) != len(chosen):
        raise HTTPException(status_code=400, detail="duplicate participant")
    return list(chosen)


def _validate_amount(payload):
    try:
        return parse_amount(payload.get("amount"))
    except ValueError:
        raise HTTPException(status_code=400, detail="bad amount") from None


def _validate_description(payload):
    description = payload.get("description")
    if description is None:
        return ""
    if not isinstance(description, str):
        raise HTTPException(status_code=400, detail="bad description")
    return description.strip()


@router.post("/groups/{group_id}/expenses")
@swallow
def post_expense(group_id: int, payload: dict):
    group = _load_group(group_id)
    members = group["participants"]
    payer = _validate_payer(payload, members)
    participants = _validate_people(payload, members)
    amount = f"{_validate_amount(payload):.2f}"
    description = _validate_description(payload)
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    body = expense_payload(expense_id, payer, amount, description, participants)
    return JSONResponse(status_code=201, content=body)


@router.get("/groups/{group_id}/settlement")
@swallow
def read_settlement(group_id: int):
    group = _load_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"transfers": transfers})


@router.get("/groups/{group_id}/summary")
@swallow
def read_summary(group_id: int):
    group = _load_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
