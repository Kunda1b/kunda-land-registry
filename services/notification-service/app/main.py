from fastapi import FastAPI

from services.backend.api.v1.routes import router

app = FastAPI(title="Kunda Notification Service", version="1.0.0")
app.include_router(router, prefix="/api/v1/notifications")


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "notification-service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
