"""
API de análise de notas fiscais veterinárias.
POST /analisar: multipart (procedimento, arquivo) -> aprovado, confidence, procedimentos_encontrados.
GET /health: status e serviços (ocr, ollama).
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile

from analysis import invoice_analyzer

app = FastAPI(
    title="API Análise NF Veterinária",
    description="Analisa notas fiscais (PDF/imagem) e verifica se um procedimento solicitado consta na nota.",
    version="1.0.0",
)

# Validação de upload
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".webp"}
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


def _check_file(filename: str, content: bytes) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Formato não permitido. Use: {', '.join(ALLOWED_EXTENSIONS)}",
        )
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=422,
            detail=f"Arquivo muito grande. Máximo: {MAX_FILE_SIZE_MB} MB",
        )


@app.post("/analisar")
def analisar(
    procedimento: str = Form(..., description="Procedimento a ser verificado na nota"),
    arquivo: UploadFile = File(..., description="Nota fiscal (PDF ou imagem)"),
    debug: bool = Query(False, description="Incluir informações de debug na resposta"),
):
    """
    Analisa a nota fiscal e verifica se o procedimento informado consta na nota.
    Retorna aprovado, confidence e lista de procedimentos encontrados.
    """
    if not procedimento or not procedimento.strip():
        raise HTTPException(status_code=422, detail="Procedimento é obrigatório")
    if not arquivo.filename:
        raise HTTPException(status_code=422, detail="Arquivo é obrigatório")

    content = arquivo.file.read()
    _check_file(arquivo.filename, content)

    try:
        result = invoice_analyzer.run(
            file_content=content,
            filename=arquivo.filename,
            procedimento_solicitado=procedimento.strip(),
            use_llm_fallback=True,
            include_debug=debug,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao processar nota: {e!s}")


@app.get("/health")
def health():
    """
    Health check: status da API e disponibilidade dos serviços (OCR, Ollama).
    """
    services = {}
    # OCR: verificar se EasyOCR está importável (não carrega modelo no health)
    try:
        import easyocr  # noqa: F401
        services["ocr"] = "ready"
    except Exception:
        services["ocr"] = "unavailable"

    # Ollama: request HTTP
    try:
        base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        import httpx
        with httpx.Client(timeout=5.0) as client:
            r = client.get(f"{base.rstrip('/')}/api/tags")
        if r.status_code == 200:
            services["ollama"] = "reachable"
        else:
            services["ollama"] = "error"
    except Exception:
        services["ollama"] = "unreachable"

    return {"status": "ok", "services": services}
