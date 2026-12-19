from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.database import Base, engine
from app.routers.auth import router as auth_router
from app.routers.conversations import router as conversations_router
from app.routers.customers import router as customers_router
from app.routers.health import router as health_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create missing tables when the API starts."""
    del _app
    Base.metadata.create_all(bind=engine)
    if "account_id" not in {column["name"] for column in inspect(engine).get_columns("customers")}:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE customers ADD COLUMN account_id INTEGER REFERENCES accounts(id) ON DELETE CASCADE")
            )
            connection.execute(
                text("CREATE INDEX IF NOT EXISTS ix_customers_account_id ON customers (account_id)")
            )
    yield


app = FastAPI(
    title="Memora API",
    description="Backend foundation for the Memora customer support assistant.",
    version="0.1.0",
    lifespan=lifespan,
)

# During local development, Vite serves the frontend on port 5173.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(customers_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")
