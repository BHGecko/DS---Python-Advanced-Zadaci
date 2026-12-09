from contextlib import asynccontextmanager
from fastapi import FastAPI
from routers import categories, recipes
from database import create_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Online Recipe Book API", lifespan=lifespan)

app.include_router(categories.router)
app.include_router(recipes.router)


@app.get("/")
def home():
    return {"message": "Online Recipe Book API"}