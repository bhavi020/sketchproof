from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
import re
from threading import BoundedSemaphore
from typing import Annotated, Literal
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import Error as BrowserError
from pydantic import ValidationError

from .renderer import CSS, document, react_source
from .repair import run_repair
from .samples import INFO, SAMPLES, initial_draft
from .schema import RepairRequest, VerifyRequest
from .verify import verify
from .vision import cloud_enabled, interpret, local_regions, normalize_image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).with_name("assets")
WEB = ROOT / "web" / "dist"
IMAGE_LIMIT = 8*1024*1024
browser_slots = BoundedSemaphore(2)
vision_slots = BoundedSemaphore(2)

app = FastAPI(title="SketchProof", version="1.0.0")
app.mount("/api/sketches", StaticFiles(directory=ASSETS), name="sketches")
if (WEB / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="web-assets")


def preview(blueprint, draft, report):
    return dict(draft=draft, report=report, html=document(blueprint,draft),
                code=react_source(blueprint,draft))


def check(blueprint, draft):
    if not browser_slots.acquire(blocking=False):
        raise HTTPException(429,"The browser is busy. Retry in a moment.",headers={"Retry-After":"2"})
    try:
        return verify(blueprint,draft)
    except BrowserError as error:
        raise HTTPException(503,"The browser verifier is unavailable. Install Chromium or choose an installed Chrome channel.") from error
    finally:
        browser_slots.release()


@app.get("/")
def home():
    if not (WEB / "index.html").is_file():
        raise HTTPException(503,"Build the React workspace first. See the setup guide.")
    return FileResponse(WEB / "index.html")


@app.get("/api/health")
def health():
    return {"status":"ok","vision":cloud_enabled()}


@app.get("/api/samples")
def samples():
    return [{"id":key,"title":SAMPLES[key].title,"category":entry[0],"count":entry[1],
             "description":entry[2],"image":f"/api/sketches/{key}.png"}
            for key,entry in INFO.items()]


@app.get("/api/samples/{sample_id}")
def load_sample(sample_id: str):
    blueprint = SAMPLES.get(sample_id)
    if not blueprint:
        raise HTTPException(404,"Sample not found.")
    draft = initial_draft(blueprint,sample=True)
    return dict(blueprint=blueprint,image=f"/api/sketches/{sample_id}.png",source="Demo fixture",
                **preview(blueprint,draft,check(blueprint,draft)))


@app.post("/api/analyze")
def analyze(file: Annotated[UploadFile, File()],
            mode: Annotated[Literal["local","vision"], Form()] = "local",
            instruction: Annotated[str, Form(max_length=500)] = ""):
    try:
        source = file.file.read(IMAGE_LIMIT+1)
    finally:
        file.file.close()
    if len(source)>IMAGE_LIMIT:
        raise HTTPException(413,"Choose an image smaller than 8 MiB.")
    if not source:
        raise HTTPException(422,"Choose an image to analyze.")
    try:
        data,image = normalize_image(source)
        if mode=="vision":
            if not vision_slots.acquire(blocking=False):
                raise HTTPException(429,"The vision service is busy. Retry in a moment.",headers={"Retry-After":"2"})
            try:
                blueprint,model = interpret(data,instruction)
            finally:
                vision_slots.release()
        else:
            blueprint,model = local_regions(image),"Local edge detection · labels need review"
    except (ValueError, ValidationError) as error:
        raise HTTPException(422,str(error)) from error
    return dict(blueprint=blueprint,source=model,image="data:image/png;base64,"+b64encode(data).decode())


@app.post("/api/verify")
def verify_draft(payload: VerifyRequest):
    return preview(payload.blueprint,payload.draft,check(payload.blueprint,payload.draft))


@app.post("/api/repair")
def repair(payload: RepairRequest):
    if not browser_slots.acquire(blocking=False):
        raise HTTPException(429,"The browser is busy. Retry in a moment.",headers={"Retry-After":"2"})
    try:
        result = run_repair(payload.blueprint,payload.draft,payload.engine)
        result["html"] = document(payload.blueprint,result["draft"])
        result["code"] = react_source(payload.blueprint,result["draft"])
        return result
    except BrowserError as error:
        raise HTTPException(503,"The browser verifier is unavailable.") from error
    except (ValueError, ValidationError) as error:
        raise HTTPException(422,str(error)) from error
    finally:
        browser_slots.release()


@app.post("/api/export")
def export(payload: VerifyRequest):
    report = check(payload.blueprint,payload.draft)
    out = BytesIO()
    safe = re.sub(r"[^a-z0-9]+","-",payload.blueprint.title.lower()).strip("-") or "sketchproof-export"
    package = {"name":safe,"private":True,"version":"1.0.0","type":"module",
               "scripts":{"dev":"vite","build":"vite build","preview":"vite preview"},
               "dependencies":{"react":"^19.2.0","react-dom":"^19.2.0"},
               "devDependencies":{"vite":"^7.2.0"}}
    with ZipFile(out,"w",compression=ZIP_DEFLATED) as archive:
        archive.writestr("package.json",json.dumps(package,indent=2)+"\n")
        archive.writestr("index.html", '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>React preview</title><div id="root"></div><script type="module" src="/src/main.jsx"></script></html>')
        archive.writestr("src/main.jsx","import React from 'react';\nimport {createRoot} from 'react-dom/client';\nimport App from './App.jsx';\ncreateRoot(document.getElementById('root')).render(<App />);\n")
        archive.writestr("src/App.jsx",react_source(payload.blueprint,payload.draft))
        archive.writestr("src/styles.css",CSS)
        archive.writestr("reference.json",payload.blueprint.model_dump_json(indent=2))
        archive.writestr("verification.json",json.dumps(report,indent=2))
        archive.writestr("README.md","# SketchProof export\n\nRun `npm install` and `npm run dev`. Use `npm run build` to compile the React site. The included report measures the exported layout at 1080px and 390px.\n")
    return Response(out.getvalue(),media_type="application/zip",
                    headers={"Content-Disposition":f'attachment; filename="{safe}.zip"',"Cache-Control":"no-store"})

