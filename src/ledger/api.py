"""The web API: HTTP in, JSON out. It calls storage and reports, nothing else."""

import datetime
from collections.abc import Iterator
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ledger import db, reports, storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Creates the tables when the server starts."""
    db.create_tables()
    yield


app = FastAPI(title="ledger", lifespan=lifespan)

# The origins of the web pages that may call this API from a browser.
CORS_ORIGINS = ["http://localhost:5500", "http://127.0.0.1:5500"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the request ends."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewTransaction(BaseModel):
    """What the client sends to create a transaction."""

    account: str
    date: datetime.date
    description: str
    category: str
    amount: Decimal


class TransactionOut(NewTransaction):
    """What the API returns: the same fields plus the id."""

    id: int


class AccountOut(BaseModel):
    name: str
    balance: Decimal


@app.get("/api/accounts")
def list_accounts(session: SessionDep) -> list[AccountOut]:
    balances = reports.balances(storage.load_transactions(session))
    return [AccountOut(name=name, balance=total) for name, total in balances.items()]


@app.get("/api/transactions")
def list_transactions(
    session: SessionDep, account: str | None = None, category: str | None = None
) -> list[TransactionOut]:
    transactions = storage.load_transactions(session, account, category)
    return [TransactionOut(**vars(t)) for t in transactions]


@app.get("/api/transactions/{transaction_id}")
def read_transaction(transaction_id: int, session: SessionDep) -> TransactionOut:
    transaction = storage.get_transaction(session, transaction_id)
    if transaction is None:
        raise HTTPException(404, f"there is no transaction {transaction_id}")
    return TransactionOut(**vars(transaction))


@app.post("/api/transactions", status_code=201)
def create_transaction(new: NewTransaction, session: SessionDep) -> TransactionOut:
    try:
        transaction = storage.add_transaction(
            session, new.account, new.amount, new.category, new.description, new.date
        )
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    return TransactionOut(**vars(transaction))


@app.delete("/api/transactions/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, session: SessionDep) -> None:
    if not storage.delete_transaction(session, transaction_id):
        raise HTTPException(404, f"there is no transaction {transaction_id}")


@app.get("/api/reports/spending")
def spending_report(session: SessionDep) -> dict[str, Decimal]:
    return reports.spending_by_category(storage.load_transactions(session))


@app.get("/api/reports/months")
def months_report(session: SessionDep) -> dict[str, Decimal]:
    return reports.net_by_month(storage.load_transactions(session))
