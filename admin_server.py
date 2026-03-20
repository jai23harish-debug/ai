import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.responses import FileResponse
import uvicorn
from server.database_manager import db_manager

app = FastAPI(title="ETU Admin")


@app.get("/")
async def root():
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "admin.html")
    return FileResponse(html_path, headers={"Cache-Control": "no-store"})


@app.get("/leads")
async def get_leads():
    return db_manager.get_leads()


@app.get("/meetings")
async def get_meetings():
    return db_manager.get_meetings()


if __name__ == "__main__":
    uvicorn.run("admin_server:app", host="127.0.0.1", port=8001, reload=False)
