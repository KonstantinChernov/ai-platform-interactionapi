"""Normalizer for LLM (Lola) message metadata.

Transforms raw event-list metadata into a compact key-based structure
with deterministic thought selection, parsed tool payloads, and tools_used.
"""

import json
import re
from typing import Any

_TOOL_TYPES = {"rag_tool", "loans", "operator", "censor"}
_METADATA_TYPES = {"links", "suggestions"}
_ALL_OUTPUT_TYPES = _TOOL_TYPES | _METADATA_TYPES
_TOOLS_USED_ORDER = ["rag_tool", "loans", "operator", "censor"]
_RAG_TOOL_CALL_RE = re.compile(r'Action:\s*rag_tool\("(.+?)"\)', re.DOTALL)


def normalize_llm_message_metadata(
    raw_meta: list[dict[str, Any]] | dict[str, Any] | None,
) -> dict[str, Any] | list[dict[str, Any]] | None:
    """Normalize raw LLM message metadata into a structured dict.

    Returns None for empty/missing input, passes through dicts and non-list
    values unchanged.  For list input (raw event entries), produces a dict
    with keys: thought, rag_tool, loans, links, suggestions, censor, operator,
    tools_used — only when present in the raw data.
    """
    if raw_meta is None:
        return None
    if not isinstance(raw_meta, list):
        return raw_meta
    if not raw_meta:
        return None

    result: dict[str, Any] = {}
    thoughts: list[tuple[int, str]] = []
    tool_call_indices: list[int] = []
    tools_seen: set[str] = set()
    rag_request: str | None = None

    for idx, entry in enumerate(raw_meta):
        if not isinstance(entry, dict):
            continue
        entry_type = entry.get("type", "")
        entry_data = entry.get("data", "")

        if entry_type == "thought":
            thoughts.append((idx, entry_data))
        elif entry_type == "tool_call":
            tool_call_indices.append(idx)
            if rag_request is None and isinstance(entry_data, str):
                match = _RAG_TOOL_CALL_RE.search(entry_data)
                if match:
                    rag_request = match.group(1)
        elif entry_type in _ALL_OUTPUT_TYPES:
            result[entry_type] = _try_parse_json(entry_data)
            if entry_type in _TOOL_TYPES:
                tools_seen.add(entry_type)

    if thoughts:
        result["thought"] = _select_thought(thoughts, tool_call_indices)

    if rag_request is not None:
        result["request"] = rag_request

    tools_used = [t for t in _TOOLS_USED_ORDER if t in tools_seen]
    if tools_used:
        result["tools_used"] = tools_used

    return result if result else None


def _select_thought(
    thoughts: list[tuple[int, str]],
    tool_call_indices: list[int],
) -> str:
    """Select the appropriate thought based on tool_call proximity.

    Without tool_calls: earliest thought.
    With tool_calls: nearest thought before the first tool_call; fallback
    to earliest thought if none precedes it.
    """
    if not tool_call_indices:
        _, data = thoughts[0]
        return _strip_thought_prefix(data)

    first_tool_call_idx = tool_call_indices[0]
    candidates = [(idx, data) for idx, data in thoughts if idx < first_tool_call_idx]

    if candidates:
        _, data = candidates[-1]
        return _strip_thought_prefix(data)

    _, data = thoughts[0]
    return _strip_thought_prefix(data)


def _strip_thought_prefix(data: Any) -> str:
    if not isinstance(data, str):
        return str(data)
    prefix = "Thought: "
    if data.startswith(prefix):
        return data[len(prefix) :]
    return data


def _try_parse_json(data: Any) -> Any:
    if isinstance(data, str):
        try:
            return json.loads(data)
        except (json.JSONDecodeError, ValueError):
            return data
    return data
