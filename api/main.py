from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import meta, tarifa_social, ingestao

app = FastAPI(
    title="Tarifa Social PE — API",
    version="0.1.0",
    description="API analítica para acompanhamento da Tarifa Social de Água em Pernambuco.",
)

if not settings.cors_origins:
    raise RuntimeError(
        "CORS_ORIGINS não configurado. Defina em .env ou no docker-compose.yml."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router, prefix="/api/v1")
app.include_router(tarifa_social.router, prefix="/api/v1")
app.include_router(ingestao.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}