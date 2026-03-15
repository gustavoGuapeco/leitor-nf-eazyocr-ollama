"""
Serviço de OCR: extração de texto de PDF ou imagem usando EasyOCR.
PDF é convertido em imagens (PyMuPDF) e processado página a página.
"""
from __future__ import annotations

import io
import os
from pathlib import Path

# Extensões permitidas
PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ALLOWED_EXTENSIONS = PDF_EXTENSIONS | IMAGE_EXTENSIONS

# Limite de páginas para PDF (evitar processar PDFs gigantes)
MAX_PDF_PAGES = 20


def _get_extension(filename: str) -> str:
    return Path(filename).suffix.lower() if filename else ""


def _is_pdf(filename: str) -> bool:
    return _get_extension(filename) in PDF_EXTENSIONS


def _is_image(filename: str) -> bool:
    return _get_extension(filename) in IMAGE_EXTENSIONS


def extract_text(file_content: bytes, filename: str) -> str:
    """
    Extrai texto do arquivo (PDF ou imagem) usando EasyOCR.
    - PDF: converte cada página em imagem com PyMuPDF e roda EasyOCR por página.
    - Imagem: roda EasyOCR direto.
    Retorna concatenação do texto de todas as páginas/regiões.
    """
    ext = _get_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Formato não suportado: {filename}. Use PDF ou imagem.")

    if _is_pdf(filename):
        return _extract_from_pdf(file_content)
    return _extract_from_image(file_content)


def _extract_from_pdf(content: bytes) -> str:
    import fitz  # PyMuPDF

    doc = fitz.open(stream=content, filetype="pdf")
    try:
        page_count = min(len(doc), MAX_PDF_PAGES)
        reader = _get_ocr_reader()
        texts = []
        for i in range(page_count):
            page = doc[i]
            pix = page.get_pixmap(dpi=150)
            img_bytes = pix.tobytes("png")
            text = _run_easyocr_on_image_bytes(reader, img_bytes)
            if text:
                texts.append(text)
        return "\n".join(texts) if texts else ""
    finally:
        doc.close()


def _extract_from_image(content: bytes) -> str:
    reader = _get_ocr_reader()
    return _run_easyocr_on_image_bytes(reader, content)


_ocr_reader = None


def _get_ocr_reader():
    """Singleton do EasyOCR para não recarregar modelo a cada request."""
    global _ocr_reader
    if _ocr_reader is None:
        import easyocr
        _ocr_reader = easyocr.Reader(["pt"], gpu=False, verbose=False)
    return _ocr_reader


def _run_easyocr_on_image_bytes(reader, image_bytes: bytes) -> str:
    import numpy as np
    from PIL import Image

    img = Image.open(io.BytesIO(image_bytes))
    img_array = np.array(img)
    if len(img_array.shape) == 2:
        # grayscale -> RGB para EasyOCR
        img_array = np.stack([img_array] * 3, axis=-1)
    result = reader.readtext(img_array)
    return " ".join(item[1] for item in result) if result else ""
