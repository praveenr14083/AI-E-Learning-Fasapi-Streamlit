from fastapi import FastAPI
from routes.chat import router
from database.db import Base, engine
from fastapi.middleware.cors import CORSMiddleware

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI()

app.include_router(router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Welcome to the E-Learning Platform API"}
