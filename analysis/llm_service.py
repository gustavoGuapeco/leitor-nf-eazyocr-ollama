"""
Serviço LLM: interface com Ollama para matching semântico (mesma categoria).
Usado apenas quando keyword e fuzzy falham.
"""
from __future__ import annotations

import os
import re

import httpx

# Configurável por env
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")
OLLAMA_TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "30.0"))

SYSTEM_PROMPT = "You determine if two veterinary procedures represent the same category. Answer only YES or NO."


def are_same_category(requested: str, invoice_procedure: str) -> bool:
    """
    Pergunta ao Ollama se os dois procedimentos são da mesma categoria.
    Em caso de timeout ou erro de rede, retorna False (não aprovar por LLM).
    """
    if not requested or not invoice_procedure:
        return False
    user_prompt = (
        f'Requested procedure: "{requested}"\nInvoice procedure: "{invoice_procedure}"\nAnswer only YES or NO.'
    )
    try:
        response_text = _call_ollama(system=SYSTEM_PROMPT, user=user_prompt)
        return _parse_yes_no(response_text)
    except Exception:
        return False


def _call_ollama(system: str, user: str) -> str:
    """Chama API do Ollama (generate ou chat conforme disponível)."""
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
    }
    with httpx.Client(timeout=OLLAMA_TIMEOUT) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
    message = data.get("message") or {}
    return (message.get("content") or "").strip()


def _parse_yes_no(text: str) -> bool:
    """Interpreta resposta como YES/NO."""
    if not text:
        return False
    text_upper = text.upper().strip()
    if "YES" in text_upper:
        return True
    # Evitar falsos positivos: "NO" explícito
    if re.search(r"\bNO\b", text_upper):
        return False
    return False
