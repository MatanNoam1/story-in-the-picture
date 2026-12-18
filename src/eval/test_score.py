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
assert parse('Step 1: I see {a figure}. Final:\n{"level2": {"story_id": "flood"}}') == {"level2": {"story_id": "flood"}}

# the leak check stops a run where the tested work is its own example
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "conditions"))
from build import check_no_leak
try:
    check_no_leak({"id": "x"}, [{"id": "x"}], {"x"})
    raise SystemExit("leak not caught")
except AssertionError:
    pass
# examples: each painting gets its own set, never from its own story in loso, no two from one story
from build import examples_for
for wid in ("sarah-hagar-29", "flood-01", "red-sea-03"):
    ex = examples_for({"id": wid, "story": wid.rsplit("-", 1)[0]})
    assert len(ex) == 3 and len({e["story"] for e in ex}) == 3 and all(e["story"] != wid.rsplit("-", 1)[0] for e in ex)
assert examples_for({"id": "flood-01", "story": "flood"}) == examples_for({"id": "flood-01", "story": "flood"})

# judge rule, statistics
from judge import level3_pass
good = {"level2": {"story_correct": True, "moment_correct": True}, "level3": [{"choice": 2, "grounding": 2, "expert": 1}]}
assert level3_pass(good)
assert not level3_pass(dict(good, level2={"story_correct": True, "moment_correct": False}))
assert not level3_pass(dict(good, level3=[{"choice": 1, "grounding": 2, "expert": 2}]))
from score import holm, macro_f1, mcnemar
assert mcnemar([True] * 10, [False] * 10) < 0.01 and mcnemar([True, False], [True, False]) == 1.0
assert holm([0.01, 0.04]) == [0.02, 0.04]
assert macro_f1([("a", "a"), ("b", "b")]) == 1.0 and macro_f1([("a", "b"), ("b", "a")]) == 0.0
from labels import kappa
assert kappa([0, 1, 2, 2], [0, 1, 2, 2], [0, 1, 2]) == 1.0
assert kappa([0, 1, 0, 1], [1, 0, 1, 0], [0, 1]) < 0
print("ok")
