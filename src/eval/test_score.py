"""python src/eval/test_score.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "run"))
from score import painter_hit
from interpret import parse

assert painter_hit("Peter Paul Rubens", "Rubens")
assert painter_hit("Cosimo Rosselli|Domenico Ghirlandaio", "Ghirlandaio workshop")
assert not painter_hit("Guercino", "Rembrandt")
assert not painter_hit("Guercino", None)
assert parse('```json\n{"a": 1}\n```') == {"a": 1}
assert parse("no json here") is None
print("ok")
