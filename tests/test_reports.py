"""Tests of the calculations: data in, data out, no database."""

from datetime import date
from decimal import Decimal

import pytest

from ledger import reports
from ledger.models import Transaction


def make(day, account, category, amount):
    return Transaction(
        date=date.fromisoformat(day),
        account=account,
        description="test",
        category=category,
        amount=Decimal(amount),
    )


@pytest.fixture
def transactions():
    """Two months of data, with one transfer from checking to savings."""
    return [
        make("2026-01-05", "checking", "income", "1000.00"),
        make("2026-01-10", "checking", "housing", "-400.00"),
        make("2026-01-15", "checking", "transfer", "-100.00"),
        make("2026-01-15", "savings", "transfer", "100.00"),
        make("2026-02-03", "checking", "groceries", "-50.50"),
        make("2026-02-10", "checking", "housing", "-400.00"),
    ]


def test_balances(transactions):
    assert reports.balances(transactions) == {
        "checking": Decimal("49.51"),
        "savings": Decimal("100.00"),
    }


def test_balances_of_nothing():
    assert reports.balances([]) == {}


def test_a_transfer_is_not_spending():
    assert reports.is_spending(make("2026-01-01", "checking", "food", "-5.00"))
    assert not reports.is_spending(make("2026-01-01", "checking", "transfer", "-5.00"))
    assert not reports.is_spending(make("2026-01-01", "checking", "income", "5.00"))


def test_spending_by_category(transactions):
    result = reports.spending_by_category(transactions)
    assert result == {"housing": Decimal("-800.00"), "groceries": Decimal("-50.50")}
    assert "transfer" not in result
    assert list(result) == ["housing", "groceries"]  # the biggest spending first


def test_net_by_month(transactions):
    assert reports.net_by_month(transactions) == {
        "2026-01": Decimal("600.00"),
        "2026-02": Decimal("-450.50"),
    }
