import json
import re
from collections import Counter
from pathlib import Path

import pytest
from pydantic import BaseModel


class Rule(BaseModel):
    rule_id: str
    section: str
    text: str
    examples: list[str] = []
    is_heading: bool = False
    heading: str | None = None


HEADER_REGEX = re.compile(r'\d\. .*')
SECTION_REGEX = re.compile(r'\d{3}\. .*')
RULE_REGEX = re.compile(r'(\d{3})\.(\d+)([a-z]{0,2})\.? (.*)')
MAX_HEADING_WORDS = 5


def parse_rules(file_path: Path) -> list[Rule]:
    rules: list[Rule] = []
    current_section: str | None = None
    in_toc = True
    continuations: list[str] = []

    with file_path.open(encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            if in_toc:
                if line == "Credits":
                    in_toc = False
                continue

            if line == "Glossary":
                break

            if HEADER_REGEX.fullmatch(line):
                continue
            if SECTION_REGEX.fullmatch(line):
                current_section = line
            elif m := RULE_REGEX.match(line):
                section_num, rule_num, letter, text = m.groups()
                rule_id = f"{section_num}.{rule_num}{letter}"
                rules.append(
                    Rule(rule_id=rule_id, section=current_section, text=text)
                )
            elif line.startswith("Example:"):
                if not rules:
                    raise ValueError(f"Example found before any rule: {line}")
                rules[-1].examples.append(line[len("Example:"):].strip())
            else:
                continuations.append(line)
                rules[-1].text += " " + line

    rules_by_id = {rule.rule_id: rule for rule in rules}
    for rule in rules:
        if rule.rule_id[-1].isdigit():
            rule.is_heading = (
                0 < len(rule.text.split()) <= MAX_HEADING_WORDS
                and not any(mark in rule.text for mark in ".!?;:")
            )

    for rule in rules:
        parent_id = rule.rule_id.rstrip("abcdefghijklmnopqrstuvwxyz")
        if parent_id != rule.rule_id:
            parent = rules_by_id.get(parent_id)
            if parent is not None and parent.is_heading:
                rule.heading = parent.text

    if continuations:
        print(f"Continuations: {len(continuations)}")
        for l in continuations:
            print("  ", l)
    return rules


@pytest.fixture(scope="module")
def rules() -> list[Rule]:
    rules_path = Path(__file__).resolve().parents[1] / "data" / "comp_rules.txt"
    return parse_rules(rules_path)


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


def test_headings_and_parent_headings(rules: list[Rule]) -> None:
    by_id = {rule.rule_id: rule for rule in rules}

    assert by_id["702.19"].is_heading
    assert not by_id["100.1"].is_heading
    assert by_id["702.19b"].heading == by_id["702.19"].text
    assert not by_id["702.19b"].is_heading
    assert by_id["100.1a"].heading is None


def test_heading_detection_uses_full_text_and_exact_parent(tmp_path: Path) -> None:
    rules_path = tmp_path / "rules.txt"
    rules_path.write_text(
        "Credits\n"
        "100. General\n"
        "100.1. Short title\n"
        "100.1aa A subrule.\n"
        "100.2. A short sentence:\n"
        "100.2a Another subrule.\n"
        "100.3. A title with six separate words\n"
        "100.3a Another subrule.\n"
        "100.4. Initially short\n"
        "A continuation makes it a sentence.\n"
        "100.4a Another subrule.\n"
        "100.5a No parent exists.\n"
        "Glossary\n",
        encoding="utf-8",
    )
    by_id = {rule.rule_id: rule for rule in parse_rules(rules_path)}

    assert by_id["100.1"].is_heading
    assert by_id["100.1aa"].heading == "Short title"
    for rule_id in ("100.2", "100.3", "100.4"):
        assert not by_id[rule_id].is_heading
        assert by_id[rule_id + "a"].heading is None
    assert by_id["100.5a"].heading is None

