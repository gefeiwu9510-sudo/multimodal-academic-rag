import re

FIGURE_RE = re.compile(r"\b(?:Figure|Fig\.?)\s+(\d+)\b", re.IGNORECASE)
FIGURE_ZH_RE = re.compile(r"图\s*(\d+)")
TABLE_RE = re.compile(r"\bTable\s+(\d+)\b", re.IGNORECASE)
TABLE_ZH_RE = re.compile(r"表\s*(\d+)")


def extract_mentioned_labels(text: str) -> list[str]:
    labels: set[str] = set()
    for match in FIGURE_RE.finditer(text):
        labels.add(f"Figure {match.group(1)}")
    for match in FIGURE_ZH_RE.finditer(text):
        labels.add(f"Figure {match.group(1)}")
    for match in TABLE_RE.finditer(text):
        labels.add(f"Table {match.group(1)}")
    for match in TABLE_ZH_RE.finditer(text):
        labels.add(f"Table {match.group(1)}")
    return sorted(labels)
