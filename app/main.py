
from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings

app = FastAPI(title="RAG Chat Agent", version="1.0.0")

app.include_router(router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Welcome to the RAG Chat Agent API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
