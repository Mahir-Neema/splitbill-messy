import os
import runpy
from decimal import Decimal

import pytest
from fastapi import HTTPException
from fastapi.responses import JSONResponse

from app import config, demo
from app.currency_utils import as_money, parse_amount, round_rupees, to_float
from app.exceptions import swallow
from app.ledger import net_balances
from app.models import expense_payload, group_payload, transfer_payload
from app.notifications import format_summary
from app.settlement_engine import settle


def test_parse_amount_accepts_valid_values():
    assert parse_amount("100.00") == Decimal("100.00")
    assert parse_amount(100) == Decimal("100")
    assert parse_amount("₹ 50.00") == Decimal("50.00")
    assert parse_amount("Rs 12.5") == Decimal("12.5")
    assert parse_amount(Decimal("3.25")) == Decimal("3.25")


@pytest.mark.parametrize(
    "bad", ["abc", "", "0", "-1", "10.999", None, True, [], {}, float("nan"), float("inf")]
)
def test_parse_amount_rejects_bad_values(bad):
    with pytest.raises(ValueError):
        parse_amount(bad)


def test_money_helpers_format_two_decimals():
    assert to_float("12.50") == 12.5
    assert round_rupees("10.00") == 10.0
    assert as_money("34") == "34.00"
    assert as_money(7) == "7.00"


def test_payload_builders():
    assert group_payload(1, "Trip", ["A"]) == {"id": 1, "name": "Trip", "participants": ["A"]}
    assert expense_payload(2, "A", "5.00", "cab", ["A"]) == {
        "id": 2,
        "payer": "A",
        "amount": "5.00",
        "description": "cab",
        "participants": ["A"],
    }
    assert transfer_payload("A", "B", "1.00") == {"from": "A", "to": "B", "amount": "1.00"}


def test_ledger_nets_expenses_and_moves_leftover_rupees():
    expenses = [
        {"payer": "Asha", "amount": "100.00", "participants": ["Dev", "Rhea", "Asha"]},
        {"payer": "Asha", "amount": "100.00", "participants": ["Dev", "Rhea", "Asha"]},
    ]
    assert net_balances(expenses) == {"Asha": 13400, "Dev": -6700, "Rhea": -6700}


def test_ledger_accepts_amounts_without_a_decimal_point():
    expenses = [{"payer": "a", "amount": "100", "participants": ["a", "b"]}]
    assert net_balances(expenses) == {"a": 5000, "b": -5000}


def test_settle_handles_empty_input():
    assert settle([], []) == []
    assert settle([], ["a"]) == []


def test_format_summary_with_and_without_transfers(monkeypatch):
    monkeypatch.delenv("CURRENCY", raising=False)
    assert format_summary("Trip", []) == "Trip is settled"
    transfers = [{"from": "Dev", "to": "Asha", "amount": "34.00"}]
    assert format_summary("Trip", transfers) == "Trip | Dev pays Asha Rs 34.00"
    monkeypatch.setenv("CURRENCY", "$")
    assert format_summary("Trip", transfers) == "Trip | Dev pays Asha $ 34.00"


def test_config_reads_the_environment(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    assert config.database_path() == "splitbill.db"
    monkeypatch.setenv("SPLITBILL_DB", "custom.db")
    assert config.database_path() == "custom.db"
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert config.currency_label() == "Rs"
    monkeypatch.setenv("SPLITBILL_CURRENCY", "USD")
    assert config.currency_label() == "USD"


def test_swallow_returns_the_value():
    assert swallow(lambda: "ok")() == "ok"


def test_swallow_lets_http_errors_through():
    def boom():
        raise HTTPException(status_code=400, detail="no")

    with pytest.raises(HTTPException):
        swallow(boom)()


def test_swallow_hides_unexpected_failures():
    def boom():
        raise RuntimeError("kaboom")

    response = swallow(boom)()
    assert isinstance(response, JSONResponse)
    assert response.status_code == 500


def test_demo_prints_the_repaired_example(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "demo.db"))
    demo.main()
    output = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in output
    assert "Rhea pays Asha ₹33.00" in output


def test_demo_runs_as_a_script(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "demo2.db"))
    runpy.run_module("app.demo", run_name="__main__")
    output = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in output
    assert "Rhea pays Asha ₹33.00" in output
