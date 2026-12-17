from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from secure import ContentSecurityPolicy, Secure

from .routes import auth

app = FastAPI(title="my api")

origins = ["http://localhost:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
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


@app.get("/health")
def health():
    return {"status": "ok"}
