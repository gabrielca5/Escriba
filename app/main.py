from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Escriba",
    description="Transforma áudio de fala em documento estruturado.",
    version="0.1.0",
)

app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
