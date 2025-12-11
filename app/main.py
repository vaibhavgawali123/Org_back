from fastapi import FastAPI
from app.routers import auth, org

app = FastAPI(title="Organization Management Service", version="1.0.0")

app.include_router(auth.router)
app.include_router(org.router)

@app.get("/")
def root():
    return {"status": "ok"}
