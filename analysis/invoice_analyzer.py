"""
Orquestrador do pipeline: OCR -> Parser -> Matcher.
Monta resposta com aprovado, confidence, procedimentos_encontrados e debug opcional.
"""
from __future__ import annotations

from typing import Any

from analysis import llm_service as llm_module
from analysis import matcher, ocr_service, parser


def run(
    file_content: bytes,
    filename: str,
    procedimento_solicitado: str,
    use_llm_fallback: bool = True,
    include_debug: bool = False,
) -> dict[str, Any]:
    """
    Executa o pipeline completo e retorna o resultado no formato da API.
    """
    # 1. OCR
    ocr_text = ocr_service.extract_text(file_content, filename)
    ocr_text_length = len(ocr_text)

    # 2. Parser (internamente normaliza e extrai)
    procedimentos_extraidos = parser.parse_procedures(ocr_text)

    # 3. Matcher (3 etapas; opcionalmente LLM)
    llm_callback = llm_module.are_same_category if use_llm_fallback else None
    procedimentos_encontrados, confidence, categoria_detectada = matcher.match(
        procedimento_solicitado, procedimentos_extraidos, llm_service=llm_callback
    )

    # 4. Montar resposta
    aprovado = len(procedimentos_encontrados) > 0
    result: dict[str, Any] = {
        "aprovado": aprovado,
        "confidence": confidence,
        "procedimentos_encontrados": [
            {"descricao": p["descricao"], "valor": p["valor"]}
            for p in procedimentos_encontrados
        ],
    }
    if include_debug:
        result["debug"] = {
            "categoria_detectada": categoria_detectada,
            "procedimentos_extraidos": [
                {"descricao": p["descricao"], "valor": p["valor"]}
                for p in procedimentos_extraidos
            ],
            "ocr_text_length": ocr_text_length,
            "ocr_text": ocr_text,
        }
    return result
