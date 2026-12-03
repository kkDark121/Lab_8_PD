"""StyleShop educational administrative REST API."""
from contextlib import asynccontextmanager
from pathlib import Path
import hmac
import os
import re
import secrets
import time
from typing import Annotated

from fastapi import FastAPI, Body, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints
from sqlalchemy import MetaData, Table, String, cast, func, or_, select, insert, update, delete
from sqlalchemy.exc import IntegrityError
from .db import make_engine, initialize

ROOT = Path(__file__).resolve().parents[1]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Positive = Annotated[StrictInt, Field(gt=0, le=100000000)]
Stock = Annotated[StrictInt, Field(ge=0, le=100000000)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=150, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
from typing import Literal
class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
class Product(StrictModel):
    name: Name
    size: Literal["XS", "S", "M", "L", "XL", "XXL"]
    price_uah: Positive
    stock: Stock
class Customer(StrictModel):
    full_name: Name
    email: Email
class Order(StrictModel):
    customer_id: Positive
    status: Literal["New", "Confirmed", "Delivered", "Cancelled"]
    address: Address
class OrderItem(StrictModel):
    order_id: Positive
    product_id: Positive
    quantity: Positive
    unit_price_uah: Positive
class Payment(StrictModel):
    order_id: Positive
    amount_uah: Positive
    method: Literal["Card", "Cash"]
    status: Literal["Pending", "Paid", "Failed", "Refunded"]
class Login(StrictModel):
    username: str
    password: str

MODELS = {"products": Product, "customers": Customer, "orders": Order,
          "order_items": OrderItem, "payments": Payment}

def create_app(db_url=None, seed=None):
    url = db_url or os.getenv("DATABASE_URL", "sqlite:///./styleshop.db")
    if seed is None:
        seed = os.getenv("SEED_DEMO", "1") == "1"
    engine = make_engine(url)
    tables = {}
    tokens = {}
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "StyleShopDemo123!")
    bearer = HTTPBearer(auto_error=False)

    @asynccontextmanager
    async def lifespan(app):
        initialize(engine, seed)
        metadata = MetaData()
        for name in MODELS:
            tables[name] = Table(name, metadata, autoload_with=engine)
        yield
        tokens.clear()
        engine.dispose()

    app = FastAPI(title="StyleShop API", version="1.0.0", lifespan=lifespan,
                  description="Навчальна адміністративна система продажів. Платежі є лише обліковими записами.")
    def require_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        token = credentials.credentials if credentials else ""
        if tokens.get(token, 0) <= time.time():
            tokens.pop(token, None)
            raise HTTPException(401, "Потрібна авторизація", headers={"WWW-Authenticate": "Bearer"})
        return token

    @app.exception_handler(IntegrityError)
    async def integrity_error(request, exc):
        return JSONResponse(status_code=409, content={"detail": "Конфлікт даних: дублювання, обмеження або пов’язані записи."})

    @app.post("/api/login", tags=["auth"])
    def login(data: Login):
        if not (hmac.compare_digest(data.username.encode(), username.encode()) and
                hmac.compare_digest(data.password.encode(), password.encode())):
            raise HTTPException(401, "Неправильний логін або пароль")
        token = secrets.token_urlsafe(32)
        tokens[token] = time.time() + 8 * 3600
        return {"access_token": token, "token_type": "bearer", "expires_in": 28800}

    @app.post("/api/logout", tags=["auth"])
    def logout(token: Annotated[str, Depends(require_token)]):
        tokens.pop(token, None)
        return {"ok": True}

    @app.get("/api/health", tags=["system"])
    def health():
        with engine.connect() as conn:
            conn.execute(select(1))
        return {"status": "ok", "database": engine.dialect.name}

    def register_resource(name, model):
        # Explicit resource paths, whitelisted columns and typed bodies for Swagger.
        prefix = "/api/" + name
        auth = [Depends(require_token)]
        def get_list(q: str = "", status: str | None = None,
                     page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100)):
            t = tables[name]
            conditions = []
            if q.strip():
                # autoescape treats literal %/_ as search text, not wildcards.
                conditions.append(or_(*(cast(c, String).icontains(q.strip(), autoescape=True) for c in t.c)))
            if status:
                if "status" not in t.c:
                    raise HTTPException(400, "Для цієї сутності немає статусу")
                conditions.append(t.c.status == status)
            with engine.connect() as conn:
                total = conn.execute(select(func.count()).select_from(t).where(*conditions)).scalar_one()
                rows = conn.execute(select(t).where(*conditions).order_by(t.c.id).offset((page-1)*limit).limit(limit)).mappings().all()
            return {"items": [dict(r) for r in rows], "total": total, "page": page, "limit": limit}
        def get_one(item_id: int):
            t = tables[name]
            with engine.connect() as conn:
                row = conn.execute(select(t).where(t.c.id == item_id)).mappings().first()
            if row is None:
                raise HTTPException(404, "Запис не знайдено")
            return dict(row)
        def validate(data):
            values = data.model_dump()
            if name == "customers":
                values["email"] = values["email"].lower()
            return values
        def create_item(data: model):
            t = tables[name]
            with engine.begin() as conn:
                row = conn.execute(insert(t).values(**validate(data)).returning(*t.c)).mappings().one()
            return dict(row)
        def replace_item(item_id: int, data: model):
            t = tables[name]
            with engine.begin() as conn:
                row = conn.execute(update(t).where(t.c.id == item_id).values(**validate(data)).returning(*t.c)).mappings().first()
                if row is None:
                    raise HTTPException(404, "Запис не знайдено")
            return dict(row)
        def remove_item(item_id: int):
            t = tables[name]
            with engine.begin() as conn:
                row = conn.execute(delete(t).where(t.c.id == item_id).returning(t.c.id)).first()
                if row is None:
                    raise HTTPException(404, "Запис не знайдено")
            return {"deleted": item_id}
        for suffix, handler, method, label, code in [
            ("", get_list, "GET", "Список", 200), ("/{item_id}", get_one, "GET", "Деталі", 200),
            ("", create_item, "POST", "Створити", 201), ("/{item_id}", replace_item, "PUT", "Редагувати", 200),
            ("/{item_id}", remove_item, "DELETE", "Видалити", 200)]:
            app.add_api_route(prefix+suffix, handler, methods=[method], dependencies=auth, tags=[name],
                              summary=label+" — "+name, status_code=code, operation_id=f"{name}_{handler.__name__}")
    for name, model in MODELS.items():
        register_resource(name, model)
    app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")
    @app.get("/", include_in_schema=False)
    def frontend():
        return FileResponse(ROOT / "frontend" / "index.html")
    return app

app = create_app()
