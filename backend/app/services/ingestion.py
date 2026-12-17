import asyncio
import logging
import os
import tempfile
import zipfile

import httpx
from langchain_community.document_loaders import (
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    WebBaseLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.db.database import SessionLocal
from app.db.qdrant import qdrant_client
from app.models.orm import Document
from app.services.llm.vector_store import add_documents

logger = logging.getLogger(__name__)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    add_start_index=True,
)

_IGNORED_GITHUB_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "coverage",
    ".pytest_cache",
}

_IGNORED_GITHUB_FILES = {
    "package-lock.json",
    "uv.lock",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    ".ds_store",
}

_BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".bmp",
    ".pdf", ".zip", ".tar", ".gz", ".woff", ".woff2", ".ttf", ".eot",
    ".mp3", ".mp4", ".mov", ".avi", ".exe", ".dll", ".so", ".dylib",
    ".pyc", ".class", ".jar", ".sqlite", ".db",
}

_DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt"}
_MAX_GITHUB_FILE_BYTES = 512 * 1024
SUPPORTED_FILE_EXTENSIONS = {".pdf", ".csv", ".txt", ".md", ".docx"}


def _update_document_status(doc_id: str, status: str, chunk_count: int | None = None) -> None:
    """Update a document row's ingestion status using a fresh scoped DB session."""
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = status
            if chunk_count is not None:
                doc.chunk_count = chunk_count
            db.commit()
    finally:
        db.close()


async def _ingest_text(
    text: str,
    doc_id: str,
    user_id: str,
    source_name: str,
    source_type: str,
    api_key: str,
    embedding_provider: str,
    embedding_model: str | None,
) -> None:
    """Split extracted text into overlapping chunks, embed, and upsert to Qdrant."""
    chunks = text_splitter.split_text(text)
    if not chunks:
        raise ValueError("No extractable text found in source.")

    metadata = [
        {
            "doc_id": doc_id,
            "source_name": source_name,
            "source_type": source_type,
            "chunk_index": idx,
            "total_chunks": len(chunks),
        }
        for idx in range(len(chunks))
    ]

    await add_documents(
        user_id,
        chunks,
        metadata,
        api_key,
        qdrant_client,
        embedding_provider=embedding_provider,
        embedding_model=embedding_model,
    )
    _update_document_status(doc_id, status="completed", chunk_count=len(chunks))


def _should_include_repo_file(rel_path: str, include_docs: bool) -> bool:
    parts = [p for p in rel_path.split("/") if p]
    if not parts:
        return False
    if any(part in _IGNORED_GITHUB_DIRS for part in parts[:-1]):
        return False

    filename = parts[-1].lower()
    if filename in _IGNORED_GITHUB_FILES:
        return False

    _, ext = os.path.splitext(filename)
    if ext in _BINARY_EXTENSIONS:
        return False
    if not include_docs and ext in _DOC_EXTENSIONS:
        return False

    return True


def _fetch_github_repo_sections(
    repo_owner: str,
    repo_name: str,
    branch: str | None = None,
    include_docs: bool = True,
    access_token: str | None = None,
) -> list[tuple[str, str]]:
    """Download a GitHub repository archive and extract `(rel_path, content)` sections."""
    headers = {"User-Agent": settings.USER_AGENT or "talk2docs"}
    cleaned_token = (access_token or "").strip()
    if cleaned_token:
        headers["Authorization"] = f"Bearer {cleaned_token}"
        headers["Accept"] = "application/vnd.github+json"

    candidate_urls: list[str] = []
    cleaned_branch = (branch or "").strip()
    if cleaned_token:
        if cleaned_branch:
            candidate_urls.append(
                f"https://api.github.com/repos/{repo_owner}/{repo_name}/zipball/{cleaned_branch}"
            )
        candidate_urls.append(f"https://api.github.com/repos/{repo_owner}/{repo_name}/zipball")
    else:
        if cleaned_branch:
            candidate_urls.append(
                f"https://github.com/{repo_owner}/{repo_name}/archive/refs/heads/{cleaned_branch}.zip"
            )
            candidate_urls.append(
                f"https://api.github.com/repos/{repo_owner}/{repo_name}/zipball/{cleaned_branch}"
            )
        candidate_urls.append(f"https://api.github.com/repos/{repo_owner}/{repo_name}/zipball")
        candidate_urls.append(f"https://github.com/{repo_owner}/{repo_name}/archive/HEAD.zip")

    archive_bytes: bytes | None = None
    last_error: Exception | None = None
    with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
        for url in candidate_urls:
            try:
                resp = client.get(url)
                if resp.status_code == 200:
                    archive_bytes = resp.content
                    break
                last_error = httpx.HTTPStatusError(
                    f"HTTP {resp.status_code} for {url}",
                    request=resp.request,
                    response=resp,
                )
            except Exception as exc:
                last_error = exc

    if archive_bytes is None:
        raise ValueError(
            f"Could not download repository {repo_owner}/{repo_name}: {last_error}"
        )

    sections: list[tuple[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
        for info in zf.infolist():
            if info.is_dir() or info.file_size == 0 or info.file_size > _MAX_GITHUB_FILE_BYTES:
                continue
            # Strip top-level `<repo>-<ref>/` directory added by GitHub zipballs.
            rel_path = info.filename.split("/", 1)[1] if "/" in info.filename else info.filename
            if not _should_include_repo_file(rel_path, include_docs=include_docs):
                continue

            raw = zf.read(info.filename)
            if b"\x00" in raw:
                continue
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue

            if content.strip():
                sections.append((rel_path, content))

    return sections


def _fetch_github_repo_text(
    repo_owner: str,
    repo_name: str,
    branch: str | None = None,
    include_docs: bool = True,
    access_token: str | None = None,
) -> str:
    """Download a GitHub repository archive and extract readable text files."""
    sections = _fetch_github_repo_sections(
        repo_owner=repo_owner,
        repo_name=repo_name,
        branch=branch,
        include_docs=include_docs,
        access_token=access_token,
    )
    return "".join(f"\n\n--- {rel_path} ---\n{content}" for rel_path, content in sections)


def _build_file_loader(file_path: str, ext: str, encoding: str = "utf-8-sig"):
    """Return the built-in LangChain document loader for a supported file extension."""
    if ext == ".pdf":
        return PyPDFLoader(file_path)
    if ext == ".docx":
        return Docx2txtLoader(file_path)
    if ext == ".csv":
        return CSVLoader(file_path=file_path, encoding=encoding)
    if ext in {".txt", ".md"}:
        return TextLoader(file_path=file_path, encoding=encoding)
    raise ValueError(
        f"Unsupported file extension '{ext or 'unknown'}'. Supported types: .pdf, .csv, .txt, .md, .docx"
    )


def _extract_file_text(file_content: bytes, source_name: str) -> str:
    """Extract text from an uploaded document using built-in LangChain loaders."""
    _, ext = os.path.splitext(source_name.lower())
    if ext not in SUPPORTED_FILE_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{ext or 'unknown'}'. Supported types: .pdf, .csv, .txt, .md, .docx"
        )
    if ext in {".txt", ".md", ".csv"} and b"\x00" in file_content:
        raise ValueError("Uploaded file appears to be binary rather than valid text.")

    tmp_file_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp_file:
            tmp_file.write(file_content)
            tmp_file_path = tmp_file.name

        try:
            docs = _build_file_loader(tmp_file_path, ext, encoding="utf-8-sig").load()
        except Exception as exc:
            if ext in {".txt", ".md", ".csv"} and isinstance(exc.__cause__, UnicodeDecodeError):
                docs = _build_file_loader(tmp_file_path, ext, encoding="latin-1").load()
            else:
                raise
        return "\n\n".join(doc.page_content for doc in docs if doc.page_content)
    finally:
        if tmp_file_path and os.path.exists(tmp_file_path):
            try:
                os.remove(tmp_file_path)
            except Exception as exc:
                logger.error("Error deleting temp file %s: %s", tmp_file_path, exc)


async def process_file(
    file_content: bytes,
    doc_id: str,
    user_id: str,
    source_name: str,
    api_key: str,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
) -> None:
    """Extract text from an uploaded document and store embeddings."""
    try:
        text = await asyncio.to_thread(_extract_file_text, file_content, source_name)
        await _ingest_text(
            text=text,
            doc_id=doc_id,
            user_id=user_id,
            source_name=source_name,
            source_type="file",
            api_key=api_key,
            embedding_provider=embedding_provider,
            embedding_model=embedding_model,
        )
    except Exception as exc:
        logger.error("Error processing file %s (%s): %s", doc_id, source_name, exc)
        _update_document_status(doc_id, status="failed")


async def process_github(
    repo_owner: str,
    repo_name: str,
    doc_id: str,
    user_id: str,
    api_key: str,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
    branch: str | None = None,
    include_docs: bool = True,
    access_token: str | None = None,
) -> None:
    """Download files from a GitHub repository archive and store embeddings."""
    try:
        sections = await asyncio.to_thread(
            _fetch_github_repo_sections,
            repo_owner=repo_owner,
            repo_name=repo_name,
            branch=branch,
            include_docs=include_docs,
            access_token=access_token,
        )
        chunks_with_paths: list[tuple[str, str]] = []
        for rel_path, content in sections:
            for piece in text_splitter.split_text(content):
                if piece.strip():
                    chunks_with_paths.append((piece, rel_path))

        if not chunks_with_paths:
            raise ValueError("No extractable text found in source.")

        total_chunks = len(chunks_with_paths)
        chunks = [f"--- {rel_path} ---\n{piece}" for piece, rel_path in chunks_with_paths]
        metadata = [
            {
                "doc_id": doc_id,
                "source_name": repo_name,
                "source_type": "github",
                "file_path": rel_path,
                "chunk_index": idx,
                "total_chunks": total_chunks,
            }
            for idx, (_, rel_path) in enumerate(chunks_with_paths)
        ]

        await add_documents(
            user_id,
            chunks,
            metadata,
            api_key,
            qdrant_client,
            embedding_provider=embedding_provider,
            embedding_model=embedding_model,
        )
        _update_document_status(doc_id, status="completed", chunk_count=total_chunks)
    except Exception as exc:
        logger.error("Error processing GitHub repo %s: %s", doc_id, exc)
        _update_document_status(doc_id, status="failed")


async def process_website(
    url: str,
    doc_id: str,
    user_id: str,
    api_key: str,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
) -> None:
    """Scrape a website URL and store embeddings."""
    try:
        docs = await asyncio.to_thread(WebBaseLoader(url, verify_ssl=False).load)
        text = "\n".join(doc.page_content for doc in docs)
        await _ingest_text(
            text=text,
            doc_id=doc_id,
            user_id=user_id,
            source_name=url,
            source_type="website",
            api_key=api_key,
            embedding_provider=embedding_provider,
            embedding_model=embedding_model,
        )
    except Exception as exc:
        logger.error("Error processing website %s: %s", doc_id, exc)
        _update_document_status(doc_id, status="failed")
