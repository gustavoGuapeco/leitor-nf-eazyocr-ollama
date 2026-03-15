"""
Parser universal V2 para notas fiscais veterinárias.

Melhorias:
- corta cabeçalhos antes da seção de serviços
- evita descrições gigantes vindas do OCR
- suporta vários formatos de procedimentos
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

IGNORE_WORDS = [
    "subtotal",
    "tributação",
    "tributacao",
    "issqn",
    "valor do serviço",
    "valor do servico",
    "valor total",
    "valor liquido",
    "desconto",
    "imposto",
    "federal",
    "municipal",
    "valor do",
    "valor total",
    "valor dos",
    "valor do serviço",
    "valor do servico",
    "valor total",
    "valor liquido",
    "desconto",
    "imposto",
    "federal",
    "municipal",
    "valor do",
    "valor total",
    "valor dos",
    "valor liquido",
    "desconto",
    "imposto",
    "federal",
    "municipal",
]

# captura descrição antes do valor
PROCEDURE_REGEX = re.compile(
    r"(?:\b\d+\s*)?([a-zà-ÿ0-9\s\(\)\-\/]{3,80}?)\s*(?:no valor de\s*)?R\$?\s*(\d+[., ]\d{2})",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:

    if not text:
        return ""

    t = text

    # correções comuns de OCR
    t = re.sub(r"\bRS\b", "R$", t)
    t = re.sub(r"R\s*S", "R$", t)

    t = re.sub(r"\bIx\b", "1x", t)
    t = re.sub(r"\bI(\d{2,3})\b", r"1\1", t)

    t = re.sub(r"\s+", " ", t)

    t = t.lower()

    return t


def _parse_money(value: str) -> float:

    value = value.replace(".", "").replace(",", ".")
    try:
        return round(float(value), 2)
    except:
        return 0.0


def _should_ignore(text: str) -> bool:

    return any(word in text for word in IGNORE_WORDS)


def _cut_header(text: str) -> str:
    """
    Remove cabeçalho da nota antes da lista de serviços.
    """

    patterns = [
        r".*descri[cç][aã]o do servi[cç]o",
        r".*discrimina[cç][aã]o dos servi[cç]os",
        r".*servi[cç]o prestado",
        r".*servi[cç]os prestados",
    ]

    for p in patterns:
        new_text = re.sub(p, "", text)
        if new_text != text:
            return new_text

    return text


def parse_procedures(text: str) -> list[dict[str, Any]]:

    if not text:
        return []

    text = normalize_text(text)
    
    # corrigir valores OCR tipo "60 00" -> "60,00"
    text = re.sub(r"(\d{2})\s+(\d{2})", r"\1,\2", text)

    text = _cut_header(text)

    results: list[dict[str, Any]] = []

    for match in PROCEDURE_REGEX.finditer(text):

        desc = match.group(1).strip()
        value = match.group(2)

        if _should_ignore(desc):
            continue

        # remover prefixos numéricos
        desc = re.sub(r"^\d+\s*", "", desc)

        # remover palavras inúteis
        desc = re.sub(r"\bcada\b", "", desc)

        desc = desc.strip()

        valor = _parse_money(value)

        if valor <= 0:
            continue

        results.append({
            "descricao": desc,
            "valor": valor
        })

    logger.info("Procedures extracted: %s", len(results))

    return results
