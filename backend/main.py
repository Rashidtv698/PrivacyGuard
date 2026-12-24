from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Query, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from . import history
from .analysis import MAX_TEXT, PRIMARY, analyze
from .comparison import compare_clauses
from .extract import PDF_LIMIT, pdf_text, url_text
from .website import infer_website_name

app = FastAPI(title="PrivacyGuard", version="0.4")
app.state.local_history = True
analysis_routes = APIRouter()


@app.middleware("http")
async def size_limit(request: Request, call_next):
    if request.method == "POST":
        path = request.url.path.rstrip("/")
        if path.endswith("/analyze/pdf"):
            limit = PDF_LIMIT + 65536
        elif path.endswith("/compare/versions"):
            limit = 2000000
        else:
            limit = 1000000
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


class ComparedClause(BaseModel):
    id: int
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT)]


class ComparedFinding(BaseModel):
    id: str


class ComparedAnalysis(BaseModel):
    model: str
    clauses: list[ComparedClause] = Field(max_length=1500)
    findings: list[ComparedFinding] = Field(max_length=100)
    category_counts: dict[str, int]


class BrowserVersions(BaseModel):
    before: ComparedAnalysis
    after: ComparedAnalysis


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


def academic_enabled(request, academic):
    if academic and not request.app.state.local_history:
        raise HTTPException(400, "Academic model comparison requires the local API.")
    return academic


@analysis_routes.post("/analyze/text")
def text(payload: TextInput, request: Request, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    return process("text", payload.text, save and request.app.state.local_history,
                   academic_enabled(request, academic), website_name)


@analysis_routes.post("/analyze/pdf")
def pdf(file: UploadFile, request: Request, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    return process("pdf", pdf_text(file.file.read(PDF_LIMIT + 1)),
                   save and request.app.state.local_history, academic_enabled(request, academic), website_name)


@analysis_routes.post("/analyze/url")
def web(payload: WebInput, request: Request, save: bool = False, academic: bool = False,
         website_name: str | None = Query(default=None, max_length=120)):
    text, site_name = url_text(payload.url)
    return process("url", text, save and request.app.state.local_history, academic_enabled(request, academic),
                   (website_name or "").strip() or site_name)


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
    return compare_results(history.get(pair.before), history.get(pair.after))


@analysis_routes.post("/compare/versions")
def compare_browser_versions(pair: BrowserVersions):
    for item in (pair.before, pair.after):
        if sum(len(clause.text) for clause in item.clauses) > MAX_TEXT:
            raise HTTPException(413, "Policy exceeds 150,000 characters.")
    return compare_results(pair.before.model_dump(), pair.after.model_dump())


def compare_results(before, after):
    if before["model"] != after["model"]:
        raise HTTPException(409, "Versions require the same classifier.")
    old, new = ({r["id"] for r in item["findings"]} for item in (before, after))
    return {"model": before["model"], "added_rules": sorted(new-old),
            "removed_rules": sorted(old-new),
            "clause_changes": compare_clauses(before["clauses"], after["clauses"]),
            "category_count_change": {k: v-before["category_counts"].get(k, 0)
                                      for k, v in after["category_counts"].items()}}


app.include_router(analysis_routes)
