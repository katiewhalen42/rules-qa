import re

from pydantic import BaseModel

class Rule(BaseModel):
    rule_id: str
    section: str
    text: str
    examples: list[str] = []

    def __init__(self, rule_id: str, section: str, text: str, examples: list[str] = []):
        self.rule_id = rule_id
        self.section = section
        self.text = text
        self.examples = examples

SECTION_REGEX = re.compile(r'\d{3}\. .*')
RULE_REGEX = re.compile(r'\d{3}\.\d+[A-Za-z.] .*')

with open('comp_rules.txt', 'r') as file:
    rules = []
    currentSection = None
    inTOC = True

    for line in file:
        if line != '\n':
            if inTOC: # Skip lines in the table of contents until 'Credits' is found
                if line == 'Credits':
                    inTOC = False
            else:
                if SECTION_REGEX.match(line):
                    currentSection = line.strip()
                elif RULE_REGEX.match(line):
                    rule_id, rest = line.split(' ', 1)
                    rules.append(Rule(rule_id=rule_id, section=currentSection, text=rest))