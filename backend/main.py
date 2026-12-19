"""ReVive AI Phase-2 R1/R2 local prototype. R3-R5 remain separate milestones."""
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.db import initialize
from backend.routes import ai,recommendations,organizations,auth,decisions,pickups,marketplace,items,media

@asynccontextmanager
async def lifespan(app:FastAPI):
    initialize()
    yield
app=FastAPI(title='ReVive AI – Phase 2 R1/R2',version='0.2.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['GET','POST','PATCH','DELETE'],allow_headers=['*'])
app.include_router(auth.router)
app.include_router(ai.router)
app.include_router(recommendations.router)
app.include_router(decisions.router)
app.include_router(organizations.router,prefix='/api',tags=['R2 Organizations'])
app.include_router(items.router)
app.include_router(pickups.router)
app.include_router(marketplace.router)
app.include_router(media.router)
# Old unauthenticated Round-1 tracking endpoints are intentionally not exposed.
UPLOADS=Path(__file__).resolve().parent/'data'/'uploads';UPLOADS.mkdir(parents=True,exist_ok=True)
app.mount('/uploads',StaticFiles(directory=str(UPLOADS)),name='uploads')
@app.get('/api/health')
def health():return {'status':'ok','application':'ReVive AI','phase':'R1/R2','ai_requires_key':True,'live_osm_requires_internet':True}
