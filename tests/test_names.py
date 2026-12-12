def test_apostrophe_name_survives_creation_and_lookup(client):
    response = client.post(
        "/groups",
        json={"name": "O'Brien dinner", "participants": ["O'Brien", "Dev"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "O'Brien dinner"
    assert body["participants"] == ["O'Brien", "Dev"]
    assert client.get(f"/groups/{body['id']}").json()["participants"] == ["O'Brien", "Dev"]


def test_apostrophe_payer_appears_in_settlement(client):
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["O'Brien", "Dev"]},
    )
    group_id = created.json()["id"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "O'Brien",
            "amount": "10.00",
            "description": "tea",
            "participants": ["O'Brien", "Dev"],
        },
    )
    assert expense.status_code == 201
    assert expense.json()["payer"] == "O'Brien"
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [{"from": "Dev", "to": "O'Brien", "amount": "5.00"}]


def test_names_are_stored_without_rewriting(client):
    response = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["O'Brien", " Mary "]},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien", " Mary "]
