"""Tests of storage on an in-memory database."""

from datetime import date
from decimal import Decimal

import pytest

from ledger import storage
from ledger.db import Account


@pytest.fixture
def db(session):
    session.add(Account(name="checking"))
    session.commit()
    return session


def test_add_and_load_a_transaction(db):
    added = storage.add_transaction(
        db, "checking", Decimal("-12.50"), "food", "Lunch", date(2026, 3, 1)
    )
    assert added.id is not None
    assert storage.load_transactions(db) == [added]


def test_import_csv(session, tmp_path):
    path = tmp_path / "transactions.csv"
    path.write_text(
        "date,account,description,category,amount\n"
        "2026-01-01,checking,Rent,housing,-950.00\n"
        "2026-01-02,savings,Interest,income,1.25\n"
    )
    assert storage.import_csv(session, path) == 2
    loaded = storage.load_transactions(session)
    assert [t.account for t in loaded] == ["checking", "savings"]
    assert loaded[0].amount == Decimal("-950.00")


def test_an_unknown_account_is_refused(db):
    with pytest.raises(ValueError):
        storage.add_transaction(
            db, "nowhere", Decimal("-5.00"), "food", "Lunch", date(2026, 3, 1)
        )
    assert storage.load_transactions(db) == []


def test_a_fraction_of_a_cent_is_refused(db):
    with pytest.raises(ValueError):
        storage.add_transaction(
            db, "checking", Decimal("-1.005"), "food", "Lunch", date(2026, 3, 1)
        )
    assert storage.load_transactions(db) == []
