from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
import sys
import os

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routes.query import router as query_router
from routes.refine import router as refine_router
from routes.compare import router as compare_router
from routes.leads import router as leads_router
from routes.schedule import router as schedule_router

app = FastAPI(title="ETU v1.0 — AI Decision Engine for Shopping")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi import UploadFile, File
import shutil

# Include routers
app.include_router(query_router)
app.include_router(refine_router)
app.include_router(compare_router)
app.include_router(leads_router)
app.include_router(schedule_router)

# File Upload logic
UPLOAD_DIR = "d:/SPD/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "status": "success", "url": f"/uploads/{file.filename}"}

if os.path.exists(UPLOAD_DIR):
    app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Serve static files
app.mount("/static", StaticFiles(directory="server/static"), name="static")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/")
async def root():
    return FileResponse("server/static/index.html", headers={"Cache-Control": "no-store"})


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
