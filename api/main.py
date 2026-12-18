from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from restaurant.auth import (
    init_auth_db,
    authenticate_admin,
    create_access_token,
    decode_access_token
)
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from restaurant.service_requests import (
    init_service_requests_db,
    create_service_request,
    get_pending_requests,
    complete_service_request
)
from retrieval.personalization import (
    get_personalized_recommendations
)
from config.settings import DEMO_PHONE_LOGIN
import logging

from chatbot.pipeline import ask_waiter_with_memory
from restaurant.menu import (
    get_menu_items,
    get_menu_categories,
    get_menu_item_details
)
from typing import Literal
from pydantic import Field

from restaurant.orders import (
    create_order,
    get_visit_orders,
    get_customer_order_history,
    get_all_orders,
    update_order_status
)

from restaurant.visits import (
    get_visit,
    get_all_tables,
    complete_visit
)
from restaurant.orders import init_orders_db
from pydantic import BaseModel

from chatbot.memory import init_db
from restaurant.customer import identify_customer
from restaurant.visits import (
    init_restaurant_db,
    get_table_by_token,
    create_visit
)
from chatbot.pipeline import ask_waiter_with_memory

import logging
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_restaurant_db()
    init_orders_db()
    init_auth_db()
    init_service_requests_db()
    yield

app = FastAPI(
    title="Servio API",
    lifespan=lifespan
)

class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000
    )

    session_id: str | None = None


class VisitRequest(BaseModel):
    phone_number: str
    qr_token: str

class AdminLoginRequest(BaseModel):
    username: str
    password: str

security = HTTPBearer(auto_error=False)

class OrderItemRequest(BaseModel):
    menu_item_id: str

    quantity: int = Field(
        default=1,
        ge=1,
        le=50
    )

    modifiers: dict[str, list[str]] = Field(
        default_factory=dict
    )

    notes: str = Field(
        default="",
        max_length=500
    )


class OrderRequest(BaseModel):
    items: list[OrderItemRequest] = Field(
        min_length=1,
        max_length=50
    )

    source: Literal[
        "manual", "chatbot", "mixed"
    ] = "manual"


class OrderStatusRequest(BaseModel):
    status: Literal[
        "pending",
        "preparing",
        "served",
        "cancelled"
    ]

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        return decode_access_token(credentials.credentials)

    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc)
        )


def require_admin(user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return user


def require_customer(user: dict = Depends(get_current_user)):
    if user["role"] != "customer":
        raise HTTPException(
            status_code=403,
            detail="Customer access required"
        )

    try:
        visit = get_visit(user["visit_id"])

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid visit"
        )

    if str(visit["customer_id"]) != user["sub"]:
        raise HTTPException(
            status_code=403,
            detail="Visit ownership mismatch"
        )

    if visit["status"] != "active":
        raise HTTPException(
            status_code=403,
            detail="Visit has ended"
        )

    return user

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

    if not DEMO_PHONE_LOGIN:
        raise HTTPException(
            status_code=403,
            detail="Demo phone login is disabled"
        )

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

    token = create_access_token(
        user_id=customer_id,
        role="customer",
        visit_id=visit_id
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "customer",
        "visit_id": visit_id,
        "customer_id": customer_id,
        "table_number": table["table_number"],
        "status": "active"
    }

@app.post("/api/admin/login")
def admin_login(request: AdminLoginRequest):

    try:
        admin = authenticate_admin(
            request.username,
            request.password
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc)
        )

    token = create_access_token(
        user_id=admin["admin_id"],
        role="admin"
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "admin",
        "admin": admin
    }

@app.get("/api/admin/me")
def get_admin_info(
    user: dict = Depends(require_admin)
):
    return {
        "admin_id": int(user["sub"]),
        "role": user["role"]
    }


@app.get("/api/customer/me")
def get_customer_info(
    user: dict = Depends(require_customer)
):
    visit = get_visit(user["visit_id"])

    return {
        "customer_id": int(user["sub"]),
        "role": user["role"],
        "visit": visit
    }

@app.get("/api/admin/orders")
def admin_orders(
    user: dict = Depends(require_admin)
):
    return get_all_orders()


@app.patch("/api/admin/orders/{order_id}/status")
def admin_update_order(
    order_id: int,
    request: OrderStatusRequest,
    user: dict = Depends(require_admin)
):
    try:
        return update_order_status(
            order_id,
            request.status
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

@app.get("/api/menu")
def list_menu(
    category: str | None = None,
    search: str | None = None,
    popular_only: bool = False,
    user: dict = Depends(require_customer)
):
    return get_menu_items(
        category=category,
        search=search,
        popular_only=popular_only
    )


@app.get("/api/menu/categories")
def list_categories(
    user: dict = Depends(require_customer)
):
    return get_menu_categories()

@app.get("/api/menu/recommendations")
def menu_recommendations(
    user: dict = Depends(require_customer)
):
    return get_personalized_recommendations(
        customer_id=int(user["sub"]),
        limit=4
    )

@app.get("/api/menu/{item_id}")
def menu_item_details(
    item_id: str,
    user: dict = Depends(require_customer)
):
    try:
        return get_menu_item_details(item_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)

       )

@app.post("/api/orders", status_code=201)
def place_order(
    request: OrderRequest,
    user: dict = Depends(require_customer)
):
    try:
        return create_order(
            visit_id=user["visit_id"],
            items=[
                item.model_dump()
                for item in request.items
            ],
            source=request.source
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.get("/api/orders/current")
def current_orders(
    user: dict = Depends(require_customer)
):
    return get_visit_orders(
        user["visit_id"]
    )


@app.get("/api/orders/history")
def past_orders(
    user: dict = Depends(require_customer)
):
    return get_customer_order_history(
        int(user["sub"])
    )

@app.post("/api/chat")
def chat(
    request: ChatRequest,
    user: dict = Depends(require_customer)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:
        result = ask_waiter_with_memory(
            user_query=message,
            session_id=request.session_id,
            customer_id=int(user["sub"]),
            debug=False
        )

    except ValueError as exc:
        if str(exc) == "Session does not belong to this customer":
            raise HTTPException(
                status_code=403,
                detail="Invalid conversation session"
            )

        logger.exception("Chatbot processing failed")

        raise HTTPException(
            status_code=502,
            detail="Servio could not process your message"
        )

    except Exception:
        logger.exception("Chatbot request failed")

        raise HTTPException(
            status_code=503,
            detail="Servio is temporarily unavailable"
        )
    recommended_items = []

    for item_id in result.get("recommended_item_ids", []):
        try:
            menu_item = get_menu_item_details(item_id)
            recommended_items.append(menu_item)

        except ValueError:
            continue
    return {
        "session_id": result["session_id"],
        "answer": result["answer"],
        "recommended_items": recommended_items,
        "retrieved_items": result["retrieved_items"],
        "fallback": result["fallback"],
        "mode": result["mode"]
    }

@app.post("/api/service-requests")
def call_waiter(
    user: dict = Depends(require_customer)
):
    try:
        return create_service_request(user["visit_id"])

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.get("/api/admin/service-requests")
def admin_service_requests(
    user: dict = Depends(require_admin)
):
    return get_pending_requests()


@app.patch("/api/admin/service-requests/{request_id}/complete")
def admin_complete_request(
    request_id: int,
    user: dict = Depends(require_admin)
):
    try:
        complete_service_request(request_id)

        return {"message": "Request completed"}

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

@app.get("/api/admin/tables")
def admin_tables(
    user: dict = Depends(require_admin)
):
    return get_all_tables()

@app.get("/api/admin/visits/{visit_id}")
def admin_visit_details(
    visit_id: str,
    user: dict = Depends(require_admin)
):
    try:
        visit = get_visit(visit_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

    orders = get_visit_orders(visit_id)

    pending_requests = [
        request
        for request in get_pending_requests()
        if request["visit_id"] == visit_id
    ]

    return {
        **visit,
        "orders": orders,
        "pending_requests": pending_requests,
        "total_amount": round(sum(
            order["total_amount"]
            for order in orders
            if order["status"] != "cancelled"
        ), 2)
    }

@app.patch("/api/admin/visits/{visit_id}/complete")
def admin_complete_visit(
    visit_id: str,
    user: dict = Depends(require_admin)
):
    try:
        complete_visit(visit_id)

        return {
            "message": "Visit completed"
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

# Serve the production React frontend
FRONTEND_DIR = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "dist"
)

if (FRONTEND_DIR / "index.html").is_file():

    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIR / "assets"),
        name="frontend-assets"
    )

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str):

        # Preserve API errors
        if path == "api" or path.startswith("api/"):
            raise HTTPException(
                status_code=404,
                detail="Endpoint not found"
            )

        file_path = (FRONTEND_DIR / path).resolve()

        # Prevent access outside the frontend directory
        if not file_path.is_relative_to(FRONTEND_DIR.resolve()):
            raise HTTPException(status_code=404)

        # Serve existing static files
        if file_path.is_file():
            return FileResponse(file_path)

        # Support React Router navigation
        return FileResponse(FRONTEND_DIR / "index.html")