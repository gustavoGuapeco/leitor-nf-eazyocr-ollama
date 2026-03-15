"""
Configuração central: variáveis de ambiente.
Usado por main.py, llm_service e demais módulos que precisem de APP_ENV, LOG_LEVEL ou OLLAMA_*.
"""
import os

APP_ENV = os.environ.get("APP_ENV", "local")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")
OLLAMA_TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "30"))
