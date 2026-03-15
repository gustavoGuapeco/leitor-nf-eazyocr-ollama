"""
Dicionários de keywords por categoria de procedimento veterinário.
Usado por matcher.detect_category e pelo keyword match.
Apenas dados, sem lógica de negócio.
"""

# Chaves devem ser consistentes com o retorno de detect_category (CONSULTAS, VACINAS, etc.)
PROCEDURE_KEYWORDS = {
    "CONSULTAS": [
        "consulta",
        "clínica",
        "clinica",
        "veterinária",
        "veterinaria",
        "atendimento",
        "atendimento clínico",
    ],
    "VACINAS": [
        "vacina",
        "v8",
        "v10",
        "raiva",
        "antirrábica",
        "antirrabica",
        "imunização",
        "vacinação",
        "vacinacao",
    ],
    "EXAMES": [
        "exame",
        "hemograma",
        "bioquímico",
        "bioquimico",
        "análise",
        "analise",
        "sanguínea",
        "sanguinea",
        "urina",
        "fezes",
        "eletrocardiograma",
        "ecg",
        "laboratorial",
        "laboratoriais",
        "raio",
        "radiografia",
        "ultrassom",
        "ultra-som",
    ],
    "INTERNACAO": [
        "internação",
        "internacao",
        "hospitalização",
        "hospitalizacao",
        "diária",
        "diaria",
        "permanência",
        "permanencia",
    ],
    "CIRURGIA": [
        "cirurgia",
        "cirúrgico",
        "cirurgico",
        "procedimento cirúrgico",
        "remoção",
        "remocao",
        "tumor",
        "sutura",
        "castração",
        "castracao",
        "ovariohisterectomia",
    ],
}

# Ordem de verificação (primeira categoria que bater vence)
CATEGORY_ORDER = ["CONSULTAS", "VACINAS", "EXAMES", "INTERNACAO", "CIRURGIA"]
