from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import tasks, auth

from pathlib import Path




app = FastAPI()
app.include_router(tasks.router)
app.include_router(auth.router)

public_dir = Path(__file__).resolve().parent.parent / "public"

app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")

