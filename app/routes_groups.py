from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.exceptions import swallow
from app.models import group_payload

router = APIRouter()


def _validate_name(payload):
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise HTTPException(status_code=400, detail="name is required")
    return name


def _validate_people(raw):
    if not isinstance(raw, list) or not raw:
        raise HTTPException(status_code=400, detail="participants are required")
    for person in raw:
        if not isinstance(person, str) or not person.strip():
            raise HTTPException(status_code=400, detail="blank participant")
    if len(set(raw)) != len(raw):
        raise HTTPException(status_code=400, detail="duplicate participant")
    return list(raw)


@router.post("/groups")
@swallow
def post_group(payload: dict):
    name = _validate_name(payload)
    participants = _validate_people(payload.get("participants"))
    group_id = insert_group(name, participants)
    return JSONResponse(status_code=201, content=group_payload(group_id, name, participants))


@router.get("/groups/{group_id}")
@swallow
def read_group(group_id: int):
    group = get_group(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="group not found")
    return JSONResponse(content=group)
