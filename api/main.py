from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.fill import router as fill_router
from api.routes.scripts import router as scripts_router
from api.routes.profiles import router as profiles_router

app = FastAPI(
    title="ChillReach Form Filler API",
    description=(
        "Automated job application form filler. "
        "Phase 1: generate Playwright scripts per ATS platform via browser-use. "
        "Phase 2: fill forms in <10s using Claude orchestrator + stored scripts."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(fill_router, tags=["Fill"])
app.include_router(scripts_router, tags=["Scripts"])
app.include_router(profiles_router, tags=["Profiles"])


@app.get("/health")
async def health():
    return {"status": "ok"}
