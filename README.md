# API de Análise de Notas Fiscais Veterinárias

API que analisa notas fiscais (PDF ou imagem) e verifica se um procedimento solicitado consta na nota. Utiliza OCR (EasyOCR), parser determinístico, matching por keywords, fuzzy (RapidFuzz) e, opcionalmente, LLM (Ollama) para matching semântico.

## Requisitos

- Python 3.10+
- [Ollama](https://ollama.ai/) instalado e rodando localmente (para fallback semântico)
- Modelo em português no Ollama (ex.: `llama3.2`)

## Instalação

```bash
cd leitor-nf-eazyocr+ollama
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

O EasyOCR pode demorar na primeira execução (download de modelos). PyMuPDF e Pillow são usados para PDF e imagens.

## Executando a API

Na raiz do projeto (`leitor-nf-eazyocr+ollama`):

```powershell
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Se preferir usar o comando `uvicorn` direto, adicione ao PATH a pasta dos scripts do Python, por exemplo:  
`C:\Users\<seu_usuario>\AppData\Roaming\Python\Python313\Scripts`

- Documentação interativa: http://localhost:8000/docs  
- Health check: http://localhost:8000/health  

## Executando com Docker

Pré-requisito: [Docker](https://docs.docker.com/get-docker/) e [Docker Compose](https://docs.docker.com/compose/install/) instalados.

1. Copie `.env.example` para `.env.local`:
   ```bash
   cp .env.example .env.local
   ```
2. O `.env.example` já deixa `OLLAMA_BASE_URL=http://ollama:11434` — padrão para rodar API e Ollama no Compose (local e AWS). Para usar Ollama instalado na máquina em vez do container, use `OLLAMA_BASE_URL=http://host.docker.internal:11434` no `.env.local`.
3. No `docker-compose.yml`, o serviço da API está com `env_file: .env.local`. Para outro ambiente, altere para `.env.dev` ou `.env.prod`.
4. Suba os containers (API e Ollama sobem juntos):
   ```bash
   docker compose up --build
   ```
5. API disponível em: **http://localhost:8000**. Na primeira vez, baixe o modelo no Ollama: `docker compose exec ollama ollama pull llama3.2` (ou o modelo definido em `OLLAMA_MODEL`).

## Endpoints

### POST /analisar

Envia a nota fiscal e o procedimento a ser verificado.

**Request:** `multipart/form-data`

| Campo        | Tipo | Obrigatório | Descrição                          |
|-------------|------|------------|------------------------------------|
| procedimento | text | Sim        | Procedimento a buscar na nota (ex.: "Exame", "Consulta") |
| arquivo     | file | Sim        | Nota fiscal em PDF ou imagem (jpg, png, bmp, webp) |

**Query:** `?debug=true` — inclui na resposta `categoria_detectada`, `procedimentos_extraidos` e `ocr_text_length`.

**Resposta (exemplo — encontrado):**

```json
{
  "aprovado": true,
  "confidence": 0.95,
  "procedimentos_encontrados": [
    { "descricao": "Hemograma completo", "valor": 60.00 }
  ]
}
```

**Resposta (não encontrado):**

```json
{
  "aprovado": false,
  "confidence": 0.0,
  "procedimentos_encontrados": []
}
```

**Confidence:** keyword match = 0.95, fuzzy match = 0.85, LLM = 0.70.

### GET /health

Verifica status da API e dos serviços.

**Resposta:**

```json
{
  "status": "ok",
  "services": {
    "ocr": "ready",
    "ollama": "reachable"
  }
}
```

## Exemplo de request (curl)

```bash
curl -X POST "http://localhost:8000/analisar?debug=false" \
  -F "procedimento=Exame" \
  -F "arquivo=@nota.pdf"
```

## Variáveis de ambiente

As variáveis são lidas centralmente em `config/settings.py`. Use `.env.local`, `.env.dev` ou `.env.prod` conforme o ambiente (veja `.env.example`).

| Variável         | Padrão                    | Descrição        |
|------------------|---------------------------|------------------|
| APP_ENV          | local                     | Ambiente: `local`, `dev` ou `prod` (logs, debug, etc.) |
| LOG_LEVEL        | INFO                      | Nível de log (ex.: DEBUG, INFO) |
| OLLAMA_BASE_URL  | http://localhost:11434    | URL base do Ollama |
| OLLAMA_MODEL     | llama3.2                  | Modelo usado para matching semântico |
| OLLAMA_TIMEOUT   | 30                        | Timeout em segundos para chamadas ao Ollama |

## Estrutura do projeto

```
leitor-nf-eazyocr+ollama/
├── analysis/
│   ├── ocr_service.py      # OCR (EasyOCR + PyMuPDF para PDF)
│   ├── parser.py           # Normalização e extração de procedimentos (regex)
│   ├── matcher.py          # detect_category + 3 etapas (keyword, fuzzy, LLM)
│   ├── llm_service.py      # Interface Ollama (YES/NO)
│   └── invoice_analyzer.py # Orquestrador do pipeline
├── config/
│   ├── settings.py           # Variáveis de ambiente (APP_ENV, LOG_LEVEL, OLLAMA_*)
│   └── procedure_keywords.py # Keywords por categoria (Consultas, Vacinas, Exames, etc.)
├── main.py                 # FastAPI: POST /analisar, GET /health
├── requirements.txt
└── tests/
    └── sample_invoices/    # Amostras de NFs para validar parser
```

## Testes

Da raiz do projeto (com dependências instaladas):

```bash
# Teste rápido do parser
python -m tests.test_parser_quick
# ou
set PYTHONPATH=.   # Windows
python tests/test_parser_quick.py
```

## Testes com amostras reais

Coloque notas fiscais reais (PDF ou imagem) em `tests/sample_invoices/` e rode o parser contra elas para validar extração e evitar regressões ao alterar regex ou normalização.
