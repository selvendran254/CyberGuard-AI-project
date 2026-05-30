import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.extended_routes import router as ext_router
from app.api.routes import router
from app.config import settings
from app.database import init_db
from app.services.data_seeder import seed_demo_data
from app.services.log_ingestion import log_ingestion_loop
from app.services.monitor_worker import get_live_snapshot, metrics_loop, network_loop, security_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    if settings.auto_seed_on_startup:
        await seed_demo_data(days=30, clear_existing=False)

    tasks = [
        asyncio.create_task(metrics_loop()),
        asyncio.create_task(security_loop()),
        asyncio.create_task(network_loop()),
        asyncio.create_task(log_ingestion_loop(settings.log_ingestion_interval_sec)),
    ]
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(ext_router)


@app.get("/")
async def root():
    return RedirectResponse(url="/docs")


@app.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            snapshot = await get_live_snapshot()
            await ws.send_text(json.dumps(snapshot))
            await asyncio.sleep(settings.metrics_interval_sec)
    except WebSocketDisconnect:
        pass
