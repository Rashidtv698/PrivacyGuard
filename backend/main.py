from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Query, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import history
from .analysis import PRIMARY, analyze
from .comparison import compare_clauses
from .extract import PDF_LIMIT, pdf_text, url_text
from .website import infer_website_name

app = FastAPI(title="PrivacyGuard", version="0.4")


@app.middleware("http")
async def size_limit(request: Request, call_next):
    if request.method == "POST":
        limit = PDF_LIMIT + 65536 if request.url.path.rstrip("/") == "/analyze/pdf" else 1000000
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or "transfer-encoding" in request.headers:
            return JSONResponse({"detail": "Send a fixed-length request."}, status_code=411)
        if int(length) > limit:
            return JSONResponse({"detail": "Request too large."}, status_code=413)
    return await call_next(request)


class TextInput(BaseModel):
    text: str


class WebInput(BaseModel):
    url: str = Field(max_length=4096)


class Versions(BaseModel):
    before: str
    after: str


def process(source, text, save, academic, website_name=None):
    result = analyze(text, academic)
    result.update(source=source, created=datetime.now(timezone.utc).isoformat(),
                  id=str(uuid4()) if save else None)
    name = (website_name or "").strip() or infer_website_name(text)
    if name:
        result["website_name"] = name
    if save:
        history.store(result)
    return result


@app.post("/analyze/text")
def text(payload: TextInput, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    return process("text", payload.text, save, academic, website_name)


@app.post("/analyze/pdf")
def pdf(file: UploadFile, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    return process("pdf", pdf_text(file.file.read(PDF_LIMIT + 1)), save, academic, website_name)


@app.post("/analyze/url")
def web(payload: WebInput, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    text, site_name = url_text(payload.url)
    return process("url", text, save, academic, (website_name or "").strip() or site_name)


@app.get("/analyses")
def analyses():
    return history.history()


@app.get("/analyses/{key}")
def detail(key: str):
    return history.get(key)


@app.delete("/analyses/{key}", status_code=204)
def remove(key: str):
    history.delete(key)
    return Response(status_code=204)


@app.get("/analyses/{key}/report")
def report(key: str):
    item = history.get(key)
    return JSONResponse(item, headers={"Content-Disposition": f'attachment; filename="{item["id"]}.json"'})


@app.post("/compare")
def compare(pair: Versions):
    before, after = history.get(pair.before), history.get(pair.after)
    if before["model"] != after["model"]:
        raise HTTPException(409, "Versions require the same classifier.")
    old, new = ({r["id"] for r in item["findings"]} for item in (before, after))
    return {"model": before["model"], "added_rules": sorted(new-old),
            "removed_rules": sorted(old-new),
            "clause_changes": compare_clauses(before["clauses"], after["clauses"]),
            "category_count_change": {k: v-before["category_counts"][k]
                                      for k, v in after["category_counts"].items()}}
