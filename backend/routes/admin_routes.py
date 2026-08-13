from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import List
from models import PdfCountResponse, UploadResponse
from auth import require_admin
import os
import time
from vector_store import process_and_store_pdf, delete_pdf_vectors

router = APIRouter()

# Use relative path based on project structure, not hardcoded absolute path
KNOWLEDGE_BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'knowledge_base')

@router.get("/admin/pdf-count", response_model=PdfCountResponse)
async def get_pdf_count(current_user: dict = Depends(require_admin)):
    try:
        if not os.path.exists(KNOWLEDGE_BASE_DIR):
            os.makedirs(KNOWLEDGE_BASE_DIR, exist_ok=True)
            
        files = os.listdir(KNOWLEDGE_BASE_DIR)
        pdf_count = sum(1 for f in files if f.lower().endswith('.pdf'))
        return PdfCountResponse(success=True, count=pdf_count)
    except Exception as e:
        return PdfCountResponse(success=False, count=0, message=str(e))

@router.get("/admin/pdfs")
async def list_pdfs(current_user: dict = Depends(require_admin)):
    try:
        if not os.path.exists(KNOWLEDGE_BASE_DIR):
            os.makedirs(KNOWLEDGE_BASE_DIR, exist_ok=True)
        files = [f for f in os.listdir(KNOWLEDGE_BASE_DIR) if f.lower().endswith('.pdf')]
        return {"success": True, "files": files}
    except Exception as e:
        return {"success": False, "message": str(e)}

@router.delete("/admin/pdf/{filename}")
async def delete_pdf(filename: str, current_user: dict = Depends(require_admin)):
    # Prevent path traversal: validate that resolved path stays inside KNOWLEDGE_BASE_DIR
    file_path = os.path.realpath(os.path.join(KNOWLEDGE_BASE_DIR, filename))
    if not file_path.startswith(os.path.realpath(KNOWLEDGE_BASE_DIR)):
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    try:
        # Delete from disk
        os.remove(file_path)
        # Delete from Qdrant
        delete_pdf_vectors(filename)
        return {"success": True, "message": f"Deleted {filename}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/admin/upload-pdf", response_model=UploadResponse)
async def upload_pdf(pdfs: List[UploadFile] = File(...), current_user: dict = Depends(require_admin)):
    if not pdfs or len(pdfs) == 0:
        return UploadResponse(success=False, message="No files uploaded")
        
    if not os.path.exists(KNOWLEDGE_BASE_DIR):
        os.makedirs(KNOWLEDGE_BASE_DIR, exist_ok=True)
        
    valid_files = []
    invalid_files = []
    
    for file in pdfs:
        if file.filename and file.filename.lower().endswith('.pdf'):
            # Save file
            filename = f"{int(time.time() * 1000)}-{file.filename}"
            file_path = os.path.join(KNOWLEDGE_BASE_DIR, filename)
            
            content = await file.read()
            with open(file_path, 'wb') as f:
                f.write(content)
                
            # Process and store in Qdrant
            # Pass the admin username as owner (or tag it as 'system' / 'public' if desired, but we will tag with admin's name)
            success = process_and_store_pdf(file_path, filename, owner=current_user.get("username", "admin"))
            if success:
                valid_files.append(filename)
            else:
                invalid_files.append(file.filename)
        else:
            if file.filename:
                invalid_files.append(file.filename)
            
    if invalid_files:
        return UploadResponse(
            success=False,
            message=f"Some files failed processing: {', '.join(invalid_files)}",
            files=valid_files
        )
        
    return UploadResponse(success=True, message="Files uploaded and processed successfully", files=valid_files)

from database import get_db
from sqlalchemy.orm import Session
from db_models import ChatLog
from models import TelemetryResponse
from typing import Optional

@router.get("/admin/telemetry", response_model=TelemetryResponse)
async def get_telemetry(
    skip: int = 0, 
    limit: int = 100, 
    username: Optional[str] = None, 
    route_type: Optional[str] = None, 
    db: Session = Depends(get_db), 
    current_user: dict = Depends(require_admin)
):
    query = db.query(ChatLog)
    
    if username:
        query = query.filter(ChatLog.username == username)
    if route_type:
        query = query.filter(ChatLog.routed_to == route_type)
        
    total_count = query.count()
    logs = query.order_by(ChatLog.timestamp.desc()).offset(skip).limit(limit).all()
    
    return TelemetryResponse(
        total_count=total_count,
        skip=skip,
        limit=limit,
        logs=logs
    )

