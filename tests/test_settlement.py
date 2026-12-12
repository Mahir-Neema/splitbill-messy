def _add_expense(client, group_id, payload):
    response = client.post(f"/groups/{group_id}/expenses", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _transfers(client, group_id):
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200, response.text
    return response.json()["transfers"]


def test_example_split(client, group):
    group_id = group()["id"]
    _add_expense(
        client,
        group_id,
        {
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    assert _transfers(client, group_id) == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_omitted_participants_split_the_whole_group(client, group):
    group_id = group()["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    assert _transfers(client, group_id) == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_empty_participants_split_the_whole_group(client, group):
    group_id = group()["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "90.00", "description": "dinner", "participants": []},
    )
    assert _transfers(client, group_id) == [
        {"from": "Dev", "to": "Asha", "amount": "30.00"},
        {"from": "Rhea", "to": "Asha", "amount": "30.00"},
    ]


def test_paying_only_for_yourself_creates_no_transfer(client, group):
    group_id = group()["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "50.00", "description": "snack", "participants": ["Asha"]},
    )
    assert _transfers(client, group_id) == []


def test_group_of_one_is_settled(client, group):
    group_id = group(participants=("Asha",))["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "50.00", "description": "solo"},
    )
    assert _transfers(client, group_id) == []


def test_group_without_expenses_has_no_transfers(client, group):
    group_id = group()["id"]
    assert _transfers(client, group_id) == []


def test_leftover_rupees_follow_group_order(client, group):
    group_id = group(participants=("Rhea", "Dev", "Asha"))["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    assert _transfers(client, group_id) == [
        {"from": "Rhea", "to": "Asha", "amount": "34.00"},
        {"from": "Dev", "to": "Asha", "amount": "33.00"},
    ]


def test_two_expenses_net_into_one_payment_each(client, group):
    group_id = group(participants=("A", "B", "C"))["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "A", "amount": "8.00", "description": "one", "participants": ["A", "B"]},
    )
    _add_expense(
        client,
        group_id,
        {"payer": "C", "amount": "12.00", "description": "two", "participants": ["C", "B"]},
    )
    assert _transfers(client, group_id) == [
        {"from": "B", "to": "A", "amount": "4.00"},
        {"from": "B", "to": "C", "amount": "6.00"},
    ]


def test_summary_reports_each_transfer(client, group):
    group_id = group()["id"]
    _add_expense(
        client,
        group_id,
        {"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    response = client.get(f"/groups/{group_id}/summary")
    assert response.status_code == 200
    assert response.json()["summary"] == (
        "Friday dinner | Dev pays Asha Rs 34.00 | Rhea pays Asha Rs 33.00"
    )


def test_summary_of_a_settled_group(client, group):
    group_id = group()["id"]
    response = client.get(f"/groups/{group_id}/summary")
    assert response.status_code == 200
    assert response.json()["summary"] == "Friday dinner is settled"


def test_settlement_of_a_missing_group_is_404(client):
    assert client.get("/groups/999/settlement").status_code == 404
