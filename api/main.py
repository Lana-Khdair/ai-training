from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from chatbot.memory import init_db
from restaurant.customer import identify_customer
from restaurant.visits import (
    init_restaurant_db,
    get_table_by_token,
    create_visit
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_restaurant_db()
    yield


app = FastAPI(
    title="AI Waiter API",
    lifespan=lifespan
)


class VisitRequest(BaseModel):
    phone_number: str
    qr_token: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/tables/{qr_token}")
def identify_table(qr_token: str):
    try:
        table = get_table_by_token(qr_token)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

    return {
        "table_id": table["table_id"],
        "table_number": table["table_number"]
    }


@app.post("/api/visits", status_code=201)
def start_visit(request: VisitRequest):
    try:
        table = get_table_by_token(request.qr_token)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

    try:
        customer_id = identify_customer(
            request.phone_number
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    visit_id = create_visit(
        customer_id=customer_id,
        table_id=table["table_id"]
    )

    return {
        "visit_id": visit_id,
        "customer_id": customer_id,
        "table_number": table["table_number"],
        "status": "active"
    }