"""Teste rápido do parser. Rodar da raiz do projeto: python -m tests.test_parser_quick ou PYTHONPATH=. python tests/test_parser_quick.py"""
import sys
from pathlib import Path

# Garante que a raiz do projeto está no path
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from analysis.parser import normalize_text, parse_procedures

def test_normalize_preserves_value():
    t = "Procedimento Cirurgico - 1x R$470,00"
    n = normalize_text(t)
    assert "470" in n, f"normalized should contain 470: {n!r}"
    assert "r$" in n or "R$" in n

def test_parse_one_line():
    t = "Procedimento Cirurgico - 1x R$470,00"
    procs = parse_procedures(t)
    assert len(procs) >= 1, f"expected at least 1 procedure: {procs}"
    assert procs[0]["valor"] == 470.0

if __name__ == "__main__":
    test_normalize_preserves_value()
    test_parse_one_line()
    print("OK")
