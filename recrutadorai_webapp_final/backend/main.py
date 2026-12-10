"""Backend FastAPI do RecrutadorAI para upload e triagem semântica de currículos."""

from pathlib import Path
import os
from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ai_utils import analyze_candidates
from utils import extract_text_from_file

UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", "./uploads")).resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

_default_origins = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "null",
]
_env_origins = os.environ.get("ALLOWED_ORIGINS", "").strip()
ALLOWED_ORIGINS = [o.strip() for o in _env_origins.split(",") if o.strip()] if _env_origins else _default_origins

app = FastAPI(title="RecrutadorAI Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _safe_filename(filename: str | None) -> str:
    """Extrai apenas o nome base do arquivo e valida extensão suportada."""
    clean_name = Path(filename or "").name.strip()
    if not clean_name or clean_name in {".", ".."}:
        raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")
    ext = Path(clean_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato não suportado ({ext or 'sem extensão'}). Envie apenas .pdf ou .docx.",
        )
    return clean_name


@app.post("/upload")
async def upload(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        safe_name = _safe_filename(f.filename)
        content = await f.read(MAX_FILE_SIZE_BYTES + 1)
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(status_code=413, detail=f"Arquivo '{safe_name}' excede o limite de 10 MB.")

        target_path = (UPLOAD_DIR / safe_name).resolve()
        if target_path.parent != UPLOAD_DIR:
            raise HTTPException(status_code=400, detail="Caminho de arquivo inválido.")

        target_path.write_bytes(content)
        saved.append({"original": f.filename, "saved_as": safe_name})
    return {"saved_files": saved}


class AnalyzeRequest(BaseModel):
    job_description: str


@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    if not req.job_description.strip():
        raise HTTPException(status_code=400, detail="A descrição da vaga não pode estar vazia.")

    files = [
        p for p in UPLOAD_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
    ]
    if not files:
        return {"ranking": []}

    candidates = []
    for path in files:
        try:
            text = extract_text_from_file(str(path))
        except Exception:
            text = ""
        candidates.append({"filename": path.name, "text": text})

    results = analyze_candidates(req.job_description, candidates)
    return {"ranking": results}
