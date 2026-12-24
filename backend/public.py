"""Serve the public web app without registering local history routes."""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .analysis import ROOT
from .main import analysis_routes, size_limit

app = FastAPI(title="PrivacyGuard", docs_url=None, redoc_url=None, openapi_url=None)
app.state.local_history = False
app.middleware("http")(size_limit)
app.include_router(analysis_routes, prefix="/api")
app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True), name="frontend")
