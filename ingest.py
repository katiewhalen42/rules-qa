import json
import re
from pathlib import Path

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


DATA_DIR = Path(__file__).parent / "data"

if __name__ == "__main__":
    rules = parse_rules(DATA_DIR / "comp_rules.txt")
    with (DATA_DIR / "comp_rules.json").open("w", encoding="utf-8") as json_file:
        json.dump([r.model_dump() for r in rules], json_file, indent=2, ensure_ascii=False)