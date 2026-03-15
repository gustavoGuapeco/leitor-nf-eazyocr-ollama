"""
Matcher: detecção de categoria e matching em 3 etapas (keyword -> fuzzy -> LLM).
Retorna (procedimentos_encontrados, confidence).
"""
from __future__ import annotations

from typing import Any, Callable

from rapidfuzz import fuzz

from config.procedure_keywords import CATEGORY_ORDER, PROCEDURE_KEYWORDS

# Confidence por tipo de match
CONFIDENCE_KEYWORD = 0.95
CONFIDENCE_FUZZY = 0.85
CONFIDENCE_LLM = 0.70
CONFIDENCE_NONE = 0.0

# Threshold para fuzzy match (reduzir falsos positivos)
FUZZY_THRESHOLD = 75


def detect_category(procedimento_usuario: str) -> str | None:
    """
    Detecta a categoria do procedimento informado pelo usuário.
    Verifica se alguma keyword da categoria aparece dentro do texto (não match exato).
    Retorna None se nenhuma categoria for detectada.
    """
    if not procedimento_usuario or not procedimento_usuario.strip():
        return None
    text = procedimento_usuario.lower().strip()
    for categoria in CATEGORY_ORDER:
        keywords = PROCEDURE_KEYWORDS.get(categoria, [])
        if any(kw in text for kw in keywords):
            return categoria
    return None


def match(
    procedimento_solicitado: str,
    procedimentos_extraidos: list[dict[str, Any]],
    llm_service: Callable[[str, str], bool] | None = None,
) -> tuple[list[dict[str, Any]], float, str | None]:
    """
    Executa matching em 3 etapas: keyword -> fuzzy -> LLM.
    Retorna (procedimentos_encontrados, confidence, categoria_detectada).
    """
    categoria = detect_category(procedimento_solicitado)
    if not procedimentos_extraidos:
        return [], CONFIDENCE_NONE, categoria

    # Etapa 1: keyword match
    if categoria:
        keywords = PROCEDURE_KEYWORDS.get(categoria, [])
        found = []
        for item in procedimentos_extraidos:
            desc = (item.get("descricao") or "").lower()
            if any(kw in desc for kw in keywords):
                found.append(item)
        if found:
            return found, CONFIDENCE_KEYWORD, categoria

    # Etapa 2: fuzzy match (threshold >= 75)
    solicitado_norm = procedimento_solicitado.lower().strip()
    found = []
    for item in procedimentos_extraidos:
        desc = (item.get("descricao") or "").lower()
        score = fuzz.token_set_ratio(solicitado_norm, desc)
        if score >= FUZZY_THRESHOLD:
            found.append(item)
    if found:
        return found, CONFIDENCE_FUZZY, categoria

    # Etapa 3: LLM fallback
    if llm_service:
        found = []
        for item in procedimentos_extraidos:
            desc = item.get("descricao") or ""
            if llm_service(procedimento_solicitado, desc):
                found.append(item)
        if found:
            return found, CONFIDENCE_LLM, categoria

    return [], CONFIDENCE_NONE, categoria
