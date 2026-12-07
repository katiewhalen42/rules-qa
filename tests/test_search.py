import json

import pytest

from search import RuleIndex


def test_search_returns_top_rules_and_scores(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    rules = [
        {"rule_id": str(i), "section": "Rules", "text": text, "examples": []}
        for i, text in enumerate(
            ["Trample damage", "Flying creature", "First strike", "Vigilance",
             "Lifelink", "Reach"]
        )
    ]
    (data_dir / "comp_rules.json").write_text(json.dumps(rules), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    index = RuleIndex()
    results = index.search("trample")

    assert len(results) == 5
    assert results[0][0].rule_id == "0"
    assert results[0][0].text == "Trample damage"
    assert results[0][1] > 0
    assert all(isinstance(score, float) for _, score in results)
    assert [score for _, score in results] == sorted(
        (score for _, score in results), reverse=True
    )
    assert all(score == index.bm25.get_scores(["trample"])[int(rule.rule_id)]
               for rule, score in results)

    assert index.search("trample", 1) == results[:1]
    assert index.search("trample", 0) == []
    assert len(index.search("trample", 10)) == 6
    with pytest.raises(ValueError, match="non-negative"):
        index.search("trample", -1)


def test_search_returns_all_rules_when_fewer_than_five(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "comp_rules.json").write_text(
        json.dumps([{"rule_id": "1", "section": "Rules", "text": "Trample", "examples": []}]),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    results = RuleIndex().search("trample")

    assert len(results) == 1
    assert results[0][0].rule_id == "1"
