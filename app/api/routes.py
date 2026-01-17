
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.api.models import QueryRequest, QueryResponse, UploadResponse
from app.services.ingestion import ingestion_service
from app.services.generation import generation_service
import shutil
import os
import tempfile

router = APIRouter()

@router.post("/document/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name
        
        try:
            result = await ingestion_service.process_document(tmp_path, file.filename)
            return UploadResponse(**result)
        finally:
            # Clean up temp file
            os.unlink(tmp_path)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat/query", response_model=QueryResponse)
async def query_chat(request: QueryRequest):
    try:
        answer = await generation_service.generate_response(request.query)
        return QueryResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
