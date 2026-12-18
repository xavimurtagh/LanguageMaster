"""Tolerant JSON extraction: small open models sometimes wrap their JSON in prose
or markdown fences even when asked for strict JSON."""

import json
import re

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def _candidates(text: str):
    text = text.strip()
    yield text
    m = _FENCE_RE.search(text)
    if m:
        yield m.group(1)
    m = _OBJECT_RE.search(text)
    if m:
        yield m.group(0)


def extract_json(text: str) -> dict | None:
    """First JSON object found in text, or None. Never raises."""
    for candidate in _candidates(text or ""):
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    return None
