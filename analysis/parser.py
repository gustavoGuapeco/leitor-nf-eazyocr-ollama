"""
Parser de texto OCR: normalização e extração de procedimentos com valor.
normalize_text é chamada internamente dentro de parse_procedures.
"""
import re
from typing import Any

# Linhas que contêm qualquer um desses termos (minúsculas) são descartadas
IGNORE_WORDS = [
    "subtotal",
    "total",
    "tributação",
    "tributacao",
    "issqn",
    "valor do serviço",
    "valor do servico",
    "desconto",
    "retido",
    "imposto",
    "contribuição",
    "contribuicao",
    "federal",
    "municipal",
    "nfs",
]

# Valor monetário: R$150,00 | R$ 150,00 | 150,00
MONEY_REGEX = re.compile(r"(?:R\$?\s*)?(\d{1,4}[.,]\d{2})")

# Descrição + valor: aceita "HEMOGRAMA R$ 60,00", "VACINA V10 R$ 100,00", "Consulta clínica 150,00", "X - 1x R$ 470,00"
PROCEDURE_LINE_REGEX = re.compile(
    r"(.+?)\s+(?:-\s*)?(?:\d+x\s*)?(?:R\$?\s*)?(\d+[.,]\d{2})",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    """
    Corrige erros comuns de OCR e normaliza o texto antes do parse.
    - Variações de moeda: RS, R5, R S -> R$
    - Espaços múltiplos e strip
    - Minúsculas para facilitar matching
    - Remove caracteres estranhos de OCR
    """
    if not text or not text.strip():
        return ""
    t = text.strip()
    # Moeda: RS, R5, R S (com ou sem espaço) -> R$
    t = re.sub(r"\bR\s*S\b", "R$", t, flags=re.IGNORECASE)
    t = re.sub(r"\bR\s*5\b", "R$", t, flags=re.IGNORECASE)
    t = re.sub(r"\bR\s*\$\s*", "R$ ", t)
    # Espaços múltiplos -> um
    t = re.sub(r"\s+", " ", t)
    # Minúsculas
    t = t.lower()
    # Caracteres de controle e estranhos (mantém letras, números, pontuação comum)
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", t)
    return t.strip()


def _should_ignore_line(line: str) -> bool:
    """True se a linha contiver algum termo de IGNORE_WORDS."""
    line_lower = line.lower()
    return any(term in line_lower for term in IGNORE_WORDS)


def _parse_money_value(raw: str) -> float:
    """Converte string de valor (ex: '150,00' ou '150.00') para float."""
    raw = raw.strip().replace(".", "").replace(",", ".")
    try:
        return round(float(raw), 2)
    except ValueError:
        return 0.0


def parse_procedures(text: str) -> list[dict[str, Any]]:
    """
    Extrai lista de procedimentos com descrição e valor do texto da nota.
    Chama normalize_text internamente antes da extração.
    Retorna [{"descricao": str, "valor": float}, ...].
    """
    if not text or not text.strip():
        return []
    text = normalize_text(text)
    if not text:
        return []

    results: list[dict[str, Any]] = []
    # Por linhas para aplicar IGNORE_WORDS por linha
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]

    for line in lines:
        if _should_ignore_line(line):
            continue
        match = PROCEDURE_LINE_REGEX.search(line)
        if match:
            descricao = match.group(1).strip()
            # Limpar descrição (trailing hífen, espaços)
            descricao = re.sub(r"\s*-\s*$", "", descricao).strip()
            if not descricao:
                continue
            valor_str = match.group(2)
            valor = _parse_money_value(valor_str)
            results.append({"descricao": descricao, "valor": valor})

    return results
