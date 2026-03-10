"""Utility for recursive snake_case key conversion of JSONB metadata."""

import re
from typing import Any

_CAMEL_TO_SNAKE_RE_1 = re.compile(r"([A-Z]+)([A-Z][a-z])")
_CAMEL_TO_SNAKE_RE_2 = re.compile(r"([a-z0-9])([A-Z])")


def to_snake_case(key: str) -> str:
    """Convert a single string from camelCase/PascalCase to snake_case.

    Handles consecutive uppercase letters correctly:
      - HTMLParser  → html_parser
      - getHTTPResponse → get_http_response
      - phoneNumber → phone_number
      - already_snake → already_snake
    """
    s = _CAMEL_TO_SNAKE_RE_1.sub(r"\1_\2", key)
    s = _CAMEL_TO_SNAKE_RE_2.sub(r"\1_\2", s)
    return s.lower()


def convert_keys_to_snake_case(data: Any) -> Any:
    """Recursively convert all dictionary keys to snake_case.

    - dict  → new dict with converted keys (recurse into values)
    - list  → new list with each element processed
    - None / primitives → returned unchanged
    - Non-string dict keys are left unchanged.
    """
    if data is None:
        return None
    if isinstance(data, dict):
        return {(to_snake_case(k) if isinstance(k, str) else k): convert_keys_to_snake_case(v) for k, v in data.items()}
    if isinstance(data, list):
        return [convert_keys_to_snake_case(item) for item in data]
    return data
