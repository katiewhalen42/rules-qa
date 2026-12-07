from collections import Counter
from pathlib import Path

import pytest

from ingest import Rule, parseRules


@pytest.fixture(scope="module")
def rules() -> list[Rule]:
    rules_path = Path(__file__).resolve().parents[1] / "data" / "comp_rules.txt"
    return parseRules(rules_path)


def test_rule_count_is_sensible(rules: list[Rule]) -> None:
    assert 2_000 <= len(rules) <= 10_000


def test_trample_rule_exists(rules: list[Rule]) -> None:
    matching_rules = [rule for rule in rules if rule.rule_id == "702.19b"]
    assert matching_rules, "Rule 702.19b was not found"
    assert "trample" in matching_rules[0].text.lower()


def test_some_rules_have_examples(rules: list[Rule]) -> None:
    assert any(rule.examples for rule in rules)


def test_rule_ids_are_unique(rules: list[Rule]) -> None:
    counts = Counter(rule.rule_id for rule in rules)
    duplicates = {rule_id: count for rule_id, count in counts.items() if count > 1}
    assert not duplicates, f"Duplicate rule IDs: {duplicates}"

