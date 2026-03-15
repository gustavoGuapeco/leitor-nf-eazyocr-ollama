"""
Parser de texto OCR: normalização e extração de procedimentos com valor.
`normalize_text` é chamada internamente dentro de `parse_procedures`.
"""
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Linhas que contêm qualquer um desses termos (minúsculas) são descartadas
# Obs.: não incluímos "total" aqui para permitir linhas que tenham
# descrição + valor + "Total: R$...". Linhas cujo "procedimento" seja
# apenas "total" são filtradas depois.
IGNORE_WORDS = [
    "subtotal",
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

# Regexs recomendados no plano:
# Formato mais comum (com "- 1x R$"); hífens opcionais para tolerar OCR
PATTERN_PRIMARY = re.compile(
    r"-?\s*(.+?)\s*-?\s*\d+x\s*R\$?\s*(\d+[.,]\d{2})",
    re.IGNORECASE,
)
# Fallback genérico "Descrição R$ 150,00"
PATTERN_FALLBACK = re.compile(
    r"(.+?)\s*R\$?\s*(\d+[.,]\d{2})",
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

    # ---- Correções específicas de OCR (antes de lowercase) ----
    # Moeda: RS, R S, R$S, RSI50 (OCR junta R$+I50) -> R$
    t = re.sub(r"\bRS\b", "R$", t)                # RS -> R$
    t = re.sub(r"R\s*S", "R$", t)                 # R S -> R$
    t = re.sub(r"R\$\s*S", "R$", t)               # R$S -> R$
    t = re.sub(r"R\$[iI](\d{2,3})\b", r"R$1\1", t) # R$I50 / R$i50 -> R$150 (antes de lower)

    # Quantidade: Ix -> 1x (I maiúsculo seguido de x)
    t = re.sub(r"\bIx\b", "1x", t)

    # Números onde I foi lido no lugar de 1 (ex.: I50 -> 150, I00 -> 100)
    t = re.sub(r"\bI(\d{2,3})\b", r"1\1", t)

    # Também tratar variações minúsculas por segurança
    t = re.sub(r"\bix\b", "1x", t)
    t = re.sub(r"\bi(\d{2,3})\b", r"1\1", t)

    # ---- Normalização geral ----
    # Espaços múltiplos -> um
    t = re.sub(r"\s+", " ", t)
    # Minúsculas
    t = t.lower()
    # Caracteres de controle e estranhos (mantém letras, números, pontuação comum)
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", t)
    t = t.strip()

    # Log de debug com um trecho do OCR normalizado
    logger.debug("Normalized OCR snippet: %s", t[:200])
    return t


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
        logger.info("Procedures extracted: 0 (empty text)")
        return []

    # Normalização completa antes de trabalhar linha a linha
    text = normalize_text(text)
    if not text:
        logger.info("Procedures extracted: 0 (normalized text empty)")
        return []

    # Remover prefixo comum do OCR (serviços/servicos, com ou sem acento)
    text = re.sub(r"nota fiscal referente aos servi[cç]os[:\s]*", "", text)
    # Cortar todo o cabeçalho da nota até o 1º procedimento (evita que a 1ª linha
    # contenha "tributação", "valor do serviço" etc. e seja ignorada por _should_ignore_line)
    text = re.sub(
        r"^.*?descri[cç][aã]o do servi[cç]o\s+(?=procedimento)",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # Remover blocos duplicados ". Total: R$XXX,XX" para não corromper a extração
    # (texto já está em minúsculas; r\$ = R$ literal)
    text = re.sub(r"\. total:\s*r\$\d+[.,]\d{2}", "\n", text)

    # Inserir quebras de linha quando o OCR junta vários procedimentos em uma linha
    text = re.sub(r"\.\s*total:", "\n", text)

    results: list[dict[str, Any]] = []
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]

    for line in lines:
        # Ignorar linhas de rodapé/tributos
        if _should_ignore_line(line):
            continue

        match = PATTERN_PRIMARY.search(line)
        if not match:
            match = PATTERN_FALLBACK.search(line)

        if not match:
            continue

        raw_desc, raw_val = match.group(1), match.group(2)

        # Normalizar descrição: minúsculas, sem espaços extras ou hífen à esquerda
        descricao = (raw_desc or "").strip().lstrip("-").strip().lower()
        # Remover sufixo de quantidade para não atrapalhar o matching por keywords
        descricao = re.sub(r"\s*1x$", "", descricao)
        if not descricao:
            continue
        # Evitar tratar linhas de total isoladas como procedimento
        if descricao == "total" or descricao.startswith("total "):
            continue

        valor = _parse_money_value(raw_val or "")
        results.append({"descricao": descricao, "valor": valor})

    logger.info("Procedures extracted: %s", len(results))
    return results
