from fastapi import FastAPI
from services.backend.api.v1.properties.routes import router as properties_router
from services.backend.api.v1.titles.routes import router as titles_router
from services.backend.api.v1.ownership.routes import router as ownership_router
from services.backend.api.v1.disputes.routes import router as disputes_router
from services.backend.api.v1.transfers.routes import router as transfers_router

app = FastAPI(title="Kunda Registry Service", version="1.0.0")
app.include_router(properties_router, prefix="/api/v1/registry/properties")
app.include_router(titles_router, prefix="/api/v1/registry/titles")
app.include_router(ownership_router, prefix="/api/v1/registry/ownership")
app.include_router(disputes_router, prefix="/api/v1/registry/disputes")
app.include_router(transfers_router, prefix="/api/v1/registry/transfers")


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "registry-service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
