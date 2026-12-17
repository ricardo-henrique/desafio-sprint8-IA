from fastapi import FastAPI

from .routes import auth

app = FastAPI(title="my api")
app.include_router(auth.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
