
from pydantic import BaseModel
from typing import List, Optional

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str

class UploadResponse(BaseModel):
    chunks_processed: int
    message: str
