import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import access
import lsl_api
import lsl_support  # noqa: F401
from poc_heartrate import router as heartrate_router
from stimuli_player_sync import ALLOWED_ORIGINS, router as trigger_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await lsl_api.startup()
    yield
    await lsl_api.shutdown()


app = FastAPI(title="EEG Framework Engine & Hub", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(ALLOWED_ORIGINS),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(trigger_router)
app.include_router(heartrate_router)
app.include_router(lsl_api.router)

if __name__ == "__main__":
    host = os.environ.get("ENGINE_HOST", "0.0.0.0")
    port = int(os.environ.get("ENGINE_PORT", "8001"))
    reload = os.environ.get("ENGINE_RELOAD", "0") == "1"
    print(f"Starting engine hub on {host}:{port} (auto-reload {'on' if reload else 'off'}) ...")
    print(f"Access: {access.describe()}")
    uvicorn.run("main:app", host=host, port=port, reload=reload)
