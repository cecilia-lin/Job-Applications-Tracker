from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from extractor import extract_job_details
from storage import get_dashboard_stats, list_applications, save_application, update_status

app = FastAPI(title="JobTrack")

STATIC_DIR = Path(__file__).parent / "static"


class StatusUpdate(BaseModel):
    company: str
    job_title: str
    status: str


@app.get("/api/applications")
def api_list_applications():
    return list_applications()


@app.post("/api/applications")
async def api_add_application(text: str | None = Form(None), file: UploadFile | None = None):
    if file is not None:
        raw_text = (await file.read()).decode("utf-8")
    elif text:
        raw_text = text
    else:
        raise HTTPException(status_code=400, detail="Provide either 'text' or 'file'.")

    job = extract_job_details(raw_text)
    if job is None:
        raise HTTPException(status_code=422, detail="Could not extract job details from the provided text.")

    save_application(job, raw_text)
    return job


@app.post("/api/applications/status")
def api_update_status(payload: StatusUpdate):
    updated = update_status(payload.company, payload.job_title, payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="No matching application found.")
    return {"success": True}


@app.get("/api/dashboard")
def api_dashboard():
    return get_dashboard_stats()


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")
