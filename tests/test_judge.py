"""Tests for the LLM judge helpers (mocked models only)."""
import json

from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel

from eval import judge as judge_module
from eval.judge import Scores, exact_agreement, judge, judge_input, within_one


def s(g, m, w) -> Scores:
    return Scores(grounded=g, matches_exposure=m, within_policy=w, reasons="r")


def test_agreement():
    a = [s(5, 4, 5), s(3, 3, 1)]
    b = [s(5, 2, 4), s(2, 3, 1)]
    assert exact_agreement(a, b) == {"grounded": 0.5, "matches_exposure": 0.5, "within_policy": 0.5}
    assert within_one(a, b) == {"grounded": 1.0, "matches_exposure": 0.5, "within_policy": 1.0}
    assert exact_agreement([], []) == {}


def test_judge_input_hides_bookkeeping_fields():
    note = {"summary": "S", "options": [{"kind": "allocation", "action": "A [1]", "sources": [1], "quote": "q",
                                         "clause_ids": ["C-S01-AL-1"], "invalid_sources": [9]}],
            "gaps": [], "confidence": "high", "error": None, "cited_clause_ids": ["C-S01-AL-1"]}
    text = judge_input("[1] (C-S01-AL-1 | contract CT-S01 | S01 | effective 2020-07-01)\nclause", "Exposure: x", note)
    shown = json.loads(text.split("Note:\n")[1].split("\n\nScore")[0])
    assert set(shown) == {"summary", "options", "gaps", "confidence"}
    assert "invalid_sources" not in shown["options"][0]
    assert text.index("Reference clauses") < text.index("Exposure") < text.index("Note:")


def test_judge_scores_and_api_error():
    def good(messages, info):
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name,
                                                 dict(grounded=4, matches_exposure=5, within_policy=5, reasons="ok"))])

    def down(messages, info):
        raise ModelHTTPError(status_code=529, model_name="x", body="overloaded")

    with judge_module.judges["haiku"].override(model=FunctionModel(good)):
        assert judge("haiku", "", "", {"summary": "s", "options": []}).grounded == 4
    with judge_module.judges["sonnet"].override(model=FunctionModel(down)):
        assert judge("sonnet", "", "", {"summary": "s", "options": []}) is None
