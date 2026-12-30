from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers.auth_router import router as auth_router
from api.routers.cars_router import router as cars_router
from api.routers.clients_router import router as clients_router
from api.routers.rentals_router import router as rentals_router
from api.routers.reports_router import router as reports_router
from database import Base, engine
from seed import seed_database


app = FastAPI(
    title="Car Rental Management API",
    description="REST API системи прокату та фінансового обліку автомобілів",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_database()


app.include_router(auth_router)
app.include_router(cars_router)
app.include_router(clients_router)
app.include_router(rentals_router)
app.include_router(reports_router)
