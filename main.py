import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from database import init_db

import auth, dashboard, qa, brands, merchants, users
import output, alerts, analytics
import fabric_master, trims_master, sample_library
import wip, styles, samples, wash, dispatch, indent, buyer_comments

SECRET_KEY = os.environ.get("SECRET_KEY", "sampleflow-plm-secret-2025-aquarelle")

app = FastAPI(title="SampleFlow Apparel PLM", description="Sample Lifecycle Tracking System")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.on_event("startup")
def startup():
    init_db()
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "seed", os.path.join(os.path.dirname(__file__), "seed_demo_data.py"))
        seed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed)
        seed.reset_and_seed()
        print("==> Seeded successfully")
    except Exception as e:
        print(f"==> Seed error: {e}")

for r in [auth, dashboard, qa, brands, merchants, users,
          output, alerts, analytics,
          fabric_master, trims_master, sample_library,
          wip, styles, samples, wash, dispatch, indent, buyer_comments]:
    app.include_router(r.router)

@app.get("/")
def root():
    return RedirectResponse("/login", 302)

@app.get("/health")
def health():
    return {"status": "ok", "app": "SampleFlow PLM"}
