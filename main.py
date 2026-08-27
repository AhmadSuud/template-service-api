from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from config import Config
from routers import templates, dashboard, logs, auth as auth_router, live_view as live_view_router, preferences as preferences_router, delivery as delivery_router, kafka as kafka_router, admin as admin_router, workers as workers_router
from casbin_enforcer import get_enforcer

app = FastAPI(
    title="Notification Management API",
    description="API for Next.js Dashboard to manage Notification Templates and Dashboard Stats",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Sangat aman untuk mode development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Menyambungkan Router dengan prefix /api/v1 (Sesuai dengan file lib/api.js di Next.js)
app.include_router(auth_router.router, prefix="/api/v1", tags=["Auth"])
app.include_router(dashboard.router, prefix="/api/v1", tags=["Dashboard"])
app.include_router(templates.router, prefix="/api/v1", tags=["Templates"])
app.include_router(logs.router, prefix="/api/v1", tags=["Delivery Logs"])
app.include_router(live_view_router.router, prefix="/api/v1", tags=["Live View"])
app.include_router(preferences_router.router, prefix="/api/v1", tags=["Preferences"])
app.include_router(delivery_router.router, prefix="/api/v1", tags=["Delivery"])
app.include_router(kafka_router.router, prefix="/api/v1", tags=["Kafka"])
app.include_router(admin_router.router, prefix="/api/v1", tags=["Admin"])
app.include_router(workers_router.router, prefix="/api/v1", tags=["Workers"])

@app.on_event("startup")
def startup():
    get_enforcer()  # warm up singleton


@app.get("/")
def root():
    return {"message": "Template Service API is running!"}

if __name__ == "__main__":
    uvicorn.run("main:app", host=Config.API_HOST, port=Config.API_PORT, reload=True)