from pydantic import BaseModel
import re
from rank_bm25 import BM25Okapi
from ingest import Rule
import json

STOPWORDS = set(["a", "an", "the", "of", "to", "in", "on", "and", "or", "is", "are",
    "it", "its", "be", "for", "with", "that", "this", "as", "at", "by", "what", "happens",
    "who", "why", "work", "works", "if", "can", "i", "you", "does", "do", "will", "would", "how"])

class RuleIndex():

    def __init__(self):
        self.index = []
        self.rules = []
        with open("data/comp_rules.json", encoding="utf-8") as f:
            for item in json.load(f):
                rule = Rule.model_validate(item)
                if rule.is_heading:
                    continue
                self.rules.append(rule)
                self.index.append(tokenize(rule))
        self.bm25 = BM25Okapi(self.index)

    def search(self, query, n: int = 5):
        if n < 0:
            raise ValueError("n must be non-negative")
        query = query.lower()
        tokenized_query = re.split(r'[^a-zA-Z0-9.]', query)
        scores = self.bm25.get_scores(tokenized_query)
        ranked = sorted(zip(self.rules, scores), key=lambda result: result[1], reverse=True)
        return [(rule, float(score)) for rule, score in ranked[:n]]


def tokenize(rule: Rule):
    full_rule = rule.section + " " + rule.text
    if rule.heading:
        full_rule = rule.heading + " " + full_rule
    for example in rule.examples:
        full_rule += " " + example
    full_rule = full_rule.lower()
    token_list = re.split(r'[^a-zA-Z0-9.]', full_rule)
    return [token for token in token_list if token and token not in STOPWORDS]

if __name__ == "__main__":
    ri = RuleIndex()
    query = "How does trample work"
    print(query)
    for rule, score in ri.search(query):
        print(f"{rule.rule_id} ({score:.4f}): {rule.text}")

    query = "what happens when a creature has 0 toughness"
    print(query)
    for rule, score in ri.search(query):
        print(f"{rule.rule_id} ({score:.4f}): {rule.text}")

    query = "can I respond to a triggered ability"
    print(query)
    for rule, score in ri.search(query):
        print(f"{rule.rule_id} ({score:.4f}): {rule.text}")

    query = "deathtouch and trample together"
    print(query)
    for rule, score in ri.search(query):
        print(f"{rule.rule_id} ({score:.4f}): {rule.text}")

    query = "who gets priority after a spell resolves"
    print(query)
    for rule, score in ri.search(query):
        print(f"{rule.rule_id} ({score:.4f}): {rule.text}")
