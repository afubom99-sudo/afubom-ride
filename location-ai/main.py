from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from api.routes import router

app=FastAPI(title="Afubom Location AI",version="1.0")
app.include_router(router)
STATIC=Path(__file__).resolve().parent/"static"
app.mount("/static",StaticFiles(directory=STATIC),name="static")

@app.get("/")
def demo():
    return FileResponse(STATIC/"index.html")
