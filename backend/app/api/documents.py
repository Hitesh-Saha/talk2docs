import os
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.qdrant import qdrant_client
from app.models.orm import Document, Profile
from app.schemas.document import GitHubIngest, WebsiteIngest
from app.services.ingestion import (
    SUPPORTED_FILE_EXTENSIONS,
    process_file,
    process_github,
    process_website,
)
from app.services.llm.catalog import resolve_embedding_config
from app.services.llm.vector_store import delete_vectors

document_router = APIRouter()


def _resolve_user_embedding(db: Session, user_id: str) -> tuple[str, str, str]:
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    try:
        embedding_provider, embedding_model, api_key, _ = resolve_embedding_config(profile)
        return embedding_provider, embedding_model, api_key
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


def _create_document_record(
    db: Session,
    user_id: str,
    source_type: str,
    source_name: str,
) -> Document:
    doc = Document(
        id=str(uuid.uuid4()),
        user_id=user_id,
        source_type=source_type,
        source_name=source_name,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@document_router.post("/documents/ingest-file")
async def ingest_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or ""
    _, ext = os.path.splitext(filename.lower())
    if ext not in SUPPORTED_FILE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Supported formats: .pdf, .csv, .txt, .md, .docx",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    embedding_provider, embedding_model, api_key = _resolve_user_embedding(db, user_id)
    doc = _create_document_record(db, user_id, "file", filename)

    background_tasks.add_task(
        process_file,
        content,
        doc.id,
        user_id,
        doc.source_name,
        api_key,
        embedding_provider,
        embedding_model,
    )
    return {"id": doc.id, "message": "File ingestion started", "status": "processing"}


@document_router.post("/documents/ingest-github")
async def ingest_github(
    background_tasks: BackgroundTasks,
    data: GitHubIngest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned_token = (data.access_token or "").strip() or None
    if data.visibility == "private" and not cleaned_token:
        raise HTTPException(
            status_code=400,
            detail="Personal access token is required for private repositories",
        )

    embedding_provider, embedding_model, api_key = _resolve_user_embedding(db, user_id)
    repo_parts = [part for part in data.repo_url.rstrip("/").split("/") if part]
    if len(repo_parts) < 2:
        raise HTTPException(status_code=400, detail="Invalid GitHub repository URL")

    repo_owner = repo_parts[-2]
    repo_name = repo_parts[-1].removesuffix(".git")
    doc = _create_document_record(db, user_id, "github", repo_name)

    background_tasks.add_task(
        process_github,
        repo_owner,
        repo_name,
        doc.id,
        user_id,
        api_key,
        embedding_provider,
        embedding_model,
        data.branch,
        data.include_docs,
        cleaned_token if data.visibility == "private" else None,
    )
    return {"id": doc.id, "message": "GitHub ingestion started", "status": "processing"}


@document_router.post("/documents/ingest-website")
async def ingest_website(
    background_tasks: BackgroundTasks,
    data: WebsiteIngest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    embedding_provider, embedding_model, api_key = _resolve_user_embedding(db, user_id)
    doc = _create_document_record(db, user_id, "website", data.website_url)

    background_tasks.add_task(
        process_website,
        data.website_url,
        doc.id,
        user_id,
        api_key,
        embedding_provider,
        embedding_model,
    )
    return {"id": doc.id, "message": "Website ingestion started", "status": "processing"}


@document_router.get("/documents")
async def get_documents(
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.query(Document).filter(Document.user_id == user_id).all()
    return [
        {
            "id": doc.id,
            "user_id": doc.user_id,
            "source_type": doc.source_type,
            "source_name": doc.source_name,
            "status": doc.status,
            "chunk_count": doc.chunk_count,
            "created_at": doc.created_at,
        }
        for doc in docs
    ]


@document_router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        await delete_vectors(user_id, doc_id, qdrant_client)
    except Exception:
        pass

    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully"}
