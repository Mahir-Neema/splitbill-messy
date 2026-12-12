import pytest


@pytest.mark.parametrize(
    "payload",
    [
        {"participants": ["Asha"]},
        {"name": "", "participants": ["Asha"]},
        {"name": "   ", "participants": ["Asha"]},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": "Asha"},
        {"name": "Trip", "participants": ["Asha", "  "]},
        {"name": "Trip", "participants": ["Asha", 7]},
        {"name": "Trip", "participants": ["Asha", "Asha"]},
        {"name": 5, "participants": ["Asha"]},
    ],
)
def test_bad_group_body_is_refused(client, payload):
    response = client.post("/groups", json=payload)
    assert response.status_code in (400, 422), response.text


@pytest.mark.parametrize(
    "amount",
    ["abc", "", "0.00", "0", "-5.00", "-0.01", "$5", "10.999", None, [], {}, True],
)
def test_bad_amount_is_refused(client, group, amount):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": amount, "description": "dinner"},
    )
    assert response.status_code in (400, 422), response.text


@pytest.mark.parametrize("payer", ["", "   ", "Zed", 7, None])
def test_unknown_or_blank_payer_is_refused(client, group, payer):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": payer, "amount": "10.00", "description": "dinner"},
    )
    assert response.status_code in (400, 422), response.text


@pytest.mark.parametrize(
    "participants",
    [["Zed"], ["Asha", "  "], ["Asha", 7], ["Asha", "Asha"], "Asha", 3],
)
def test_bad_expense_participants_are_refused(client, group, participants):
    group_id = group()["id"]
    body = {
        "payer": "Asha",
        "amount": "10.00",
        "description": "dinner",
        "participants": participants,
    }
    response = client.post(f"/groups/{group_id}/expenses", json=body)
    assert response.status_code in (400, 422), response.text


@pytest.mark.parametrize("description", [123, 4.5, [], {}])
def test_bad_description_is_refused(client, group, description):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": description},
    )
    assert response.status_code in (400, 422), response.text


def test_missing_group_is_404(client):
    assert client.get("/groups/42").status_code == 404
    assert client.get("/groups/42/settlement").status_code == 404
    assert client.get("/groups/42/summary").status_code == 404
    response = client.post(
        "/groups/42/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "dinner"},
    )
    assert response.status_code == 404


def test_valid_expense_is_stored_and_returned(client, group):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "dinner"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["payer"] == "Asha"
    assert body["amount"] == "10.00"
    assert body["participants"] == ["Dev", "Rhea", "Asha"]


def test_blank_description_is_allowed(client, group):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00"},
    )
    assert response.status_code == 201
    assert response.json()["description"] == ""


def test_malformed_json_body_is_refused(client, group):
    group_id = group()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        content="not json",
        headers={"content-type": "application/json"},
    )
    assert response.status_code in (400, 422), response.text
