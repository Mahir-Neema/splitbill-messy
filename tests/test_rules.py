def test_omitted_participants_split_the_whole_group(client, group):
    group_id = group()["id"]
    client.post(f"/groups/{group_id}/expenses", json={"payer": "Asha", "amount": "100.00"})
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert {item["from"]: item["amount"] for item in transfers} == {"Dev": "34.00", "Rhea": "33.00"}


def test_empty_participants_split_the_whole_group(client, group):
    group_id = group()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "participants": []},
    )
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert {item["from"] for item in transfers} == {"Dev", "Rhea"}


def test_paying_only_for_yourself_creates_no_transfer(client, group):
    group_id = group()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "participants": ["Asha"]},
    )
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == []


def test_group_without_expenses_has_no_transfers(client, group):
    group_id = group()["id"]
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == []


def test_group_can_be_read_back(client, group):
    created = group()
    fetched = client.get(f"/groups/{created['id']}").json()
    assert fetched["name"] == created["name"]
    assert fetched["participants"] == created["participants"]


def test_names_are_stored_exactly_as_typed(client):
    created = client.post(
        "/groups", json={"name": "Trip", "participants": ["O'Brien", " Mary "]}
    )
    assert created.status_code == 201
    assert created.json()["participants"] == ["O'Brien", " Mary "]
    fetched = client.get(f"/groups/{created.json()['id']}").json()
    assert fetched["participants"] == ["O'Brien", " Mary "]


def test_apostrophe_name_survives_an_expense(client):
    created = client.post(
        "/groups", json={"name": "Trip", "participants": ["O'Brien", "Asha"]}
    )
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "O'Brien", "amount": "100.00", "participants": ["O'Brien", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "O'Brien"
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [{"from": "Asha", "to": "O'Brien", "amount": "50.00"}]


def test_summary_reports_the_transfers(client, group):
    group_id = group()["id"]
    client.post(f"/groups/{group_id}/expenses", json={"payer": "Asha", "amount": "100.00"})
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert "Dev pays Asha Rs 34.00" in summary
    assert "Rhea pays Asha Rs 33.00" in summary


def test_summary_of_a_settled_group(client, group):
    group_id = group()["id"]
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary.endswith("is settled")
