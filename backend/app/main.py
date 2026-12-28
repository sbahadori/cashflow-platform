
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_tables
from app.api import annual_plan, cashflow, gateways, marketing, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    annual_plan.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    cashflow.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    gateways.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    marketing.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    auth.router,
    prefix=settings.API_PREFIX,
)


@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}

