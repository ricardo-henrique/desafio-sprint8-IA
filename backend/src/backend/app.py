from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from secure import ContentSecurityPolicy, Secure
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .core.config import get_settings
from .db.session import engine
from .routes import analyses, auth, contracts, documents, knowledge, organizations

settings = get_settings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_credentials_configured()
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    yield
    await engine.dispose()


docs_enabled = settings.app_env != "production"
app = FastAPI(
    title="Analisador de Contratos",
    lifespan=lifespan,
    docs_url="/docs" if docs_enabled else None,
    redoc_url="/redoc" if docs_enabled else None,
    openapi_url="/openapi.json" if docs_enabled else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

default_policy = Secure.with_default_headers()

csp_docs = (
    ContentSecurityPolicy()
    .default_src("'self'")
    .connect_src("'self'", "https://cdn.jsdelivr.net")
    .script_src("'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net")
    .style_src(
        "'self'",
        "'unsafe-inline'",
        "https://cdn.jsdelivr.net",
        "https://fonts.googleapis.com",
    )
    .font_src("'self'", "https://fonts.gstatic.com")
    .img_src("'self'", "data:", "https://fastapi.tiangolo.com", "https://cdn.redoc.ly")
    .worker_src("'self'", "blob:")
)

secure_docs = Secure(csp=csp_docs)


@app.middleware("http")
async def apply_headers(request: Request, call_next):
    response = await call_next(request)
    default_policy.set_headers(response)
    if request.url.path in ("/docs", "/redoc", "/openapi.json"):
        secure_docs.set_headers(response)
    return response


app.include_router(auth.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")
app.include_router(contracts.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(analyses.router, prefix="/api/v1")


@app.get("/health/live")
def health_live():
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc
    return {"status": "ready"}
