"""Tests for LLM message metadata normalization."""

import json
from typing import Any

from app.services.metadata_normalizer import normalize_llm_message_metadata


class TestNormalizeLlmMessageMetadata:
    """Top-level normalizer contract tests."""

    def test_none_returns_none(self) -> None:
        assert normalize_llm_message_metadata(None) is None

    def test_empty_list_returns_none(self) -> None:
        assert normalize_llm_message_metadata([]) is None

    def test_dict_passthrough(self) -> None:
        already = {"thought": "already normalized"}
        result = normalize_llm_message_metadata(already)
        assert result == already

    def test_non_list_non_dict_passthrough(self) -> None:
        result = normalize_llm_message_metadata("plain string")  # type: ignore[arg-type]
        assert result == "plain string"  # type: ignore[comparison-overlap]


class TestThoughtSelection:
    """Thought selection rules per task spec."""

    def test_single_thought_no_tool_call(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: User wants credit info."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "User wants credit info."

    def test_earliest_thought_when_no_tool_call(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: First thought."},
            {"type": "thought", "data": "Thought: Second thought."},
            {"type": "thought", "data": "Thought: Third thought."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "First thought."

    def test_nearest_thought_before_first_tool_call(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Early thought."},
            {"type": "thought", "data": "Thought: Closest to tool_call."},
            {"type": "tool_call", "data": "some_tool_call_data"},
            {"type": "thought", "data": "Thought: After tool_call."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Closest to tool_call."

    def test_fallback_to_earliest_when_no_thought_before_tool_call(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "tool_call", "data": "call_data"},
            {"type": "thought", "data": "Thought: Only thought after tool_call."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Only thought after tool_call."

    def test_thought_without_prefix(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "No prefix here."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "No prefix here."

    def test_thought_prefix_stripped(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Actual text."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Actual text."

    def test_no_thought_entries(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps({"is_valid": True, "reasons": []})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "thought" not in result

    def test_tool_call_not_in_output(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Thinking."},
            {"type": "tool_call", "data": "call_data"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "tool_call" not in result


class TestRagToolParsing:
    """rag_tool entry parsing."""

    def test_rag_tool_json_string(self) -> None:
        docs = [
            {"question": "Q1", "answer": "A1"},
            {"question": "Q2", "answer": "A2"},
        ]
        raw: list[dict[str, Any]] = [
            {"type": "rag_tool", "data": json.dumps(docs)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["rag_tool"] == docs

    def test_rag_tool_already_structured(self) -> None:
        docs = [{"question": "Q1", "answer": "A1"}]
        raw: list[dict[str, Any]] = [
            {"type": "rag_tool", "data": docs},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["rag_tool"] == docs

    def test_rag_tool_malformed_json(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "rag_tool", "data": "not valid json {{{"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["rag_tool"] == "not valid json {{{"

    def test_rag_tool_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "rag_tool" in result["tools_used"]


class TestLoansParsing:
    """loans entry parsing (parity with rag_tool)."""

    def test_loans_json_string(self) -> None:
        loans_result = [{"loanId": 180012073}]
        raw: list[dict[str, Any]] = [
            {"type": "loans", "data": json.dumps({"result": loans_result})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["loans"] == {"result": loans_result}

    def test_loans_already_structured(self) -> None:
        payload = {"result": [{"loanId": 1}]}
        raw: list[dict[str, Any]] = [
            {"type": "loans", "data": payload},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["loans"] == payload

    def test_loans_malformed_json(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "loans", "data": "not valid json {{{"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["loans"] == "not valid json {{{"

    def test_loans_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "loans", "data": "{}"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["tools_used"] == ["loans"]


class TestLinksAndSuggestions:
    """links and suggestions parsing."""

    def test_links_json_string(self) -> None:
        links_payload = {"data": [{"title": "Apply", "value": "tbcuz://loan"}], "version": "1"}
        raw: list[dict[str, Any]] = [
            {"type": "links", "data": json.dumps(links_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["links"] == links_payload

    def test_suggestions_json_string(self) -> None:
        suggestions_payload = {"data": [{"value": "How does credit work?"}], "version": "1"}
        raw: list[dict[str, Any]] = [
            {"type": "suggestions", "data": json.dumps(suggestions_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["suggestions"] == suggestions_payload

    def test_links_already_structured(self) -> None:
        links_payload = {"data": [{"title": "Link", "value": "url"}], "version": "1"}
        raw: list[dict[str, Any]] = [
            {"type": "links", "data": links_payload},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["links"] == links_payload

    def test_links_not_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "links", "data": json.dumps({"data": [], "version": "1"})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "tools_used" not in result or "links" not in result.get("tools_used", [])

    def test_suggestions_not_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "suggestions", "data": json.dumps({"data": [], "version": "1"})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "tools_used" not in result or "suggestions" not in result.get("tools_used", [])


class TestCensorParsing:
    """censor entry parsing."""

    def test_censor_json_string(self) -> None:
        censor_payload = {
            "is_valid": True,
            "reasons": [
                {"label": "Harassment", "is_valid": True, "probability": 0.003},
                {"label": "prompt_injection", "is_valid": True, "probability": 0.003},
            ],
        }
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps(censor_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["censor"] == censor_payload

    def test_censor_already_structured(self) -> None:
        censor_payload = {"is_valid": False, "reasons": []}
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": censor_payload},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["censor"] == censor_payload

    def test_censor_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps({"is_valid": True, "reasons": []})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "censor" in result["tools_used"]

    def test_censor_malformed_json(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": "broken json ///"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["censor"] == "broken json ///"


class TestOperatorParsing:
    """operator entry parsing."""

    def test_operator_json_string(self) -> None:
        operator_payload = {"data": [{"name": "Ismoilbek"}], "version": 1}
        raw: list[dict[str, Any]] = [
            {"type": "operator", "data": json.dumps(operator_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["operator"] == operator_payload

    def test_operator_already_structured(self) -> None:
        operator_payload = {"data": [{"name": "Agent"}], "version": 1}
        raw: list[dict[str, Any]] = [
            {"type": "operator", "data": operator_payload},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["operator"] == operator_payload

    def test_operator_in_tools_used(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "operator", "data": json.dumps({"data": [], "version": 1})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "operator" in result["tools_used"]


class TestToolsUsed:
    """tools_used deterministic ordering and deduplication."""

    def test_deterministic_order(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps({"is_valid": True, "reasons": []})},
            {"type": "operator", "data": json.dumps({"data": [], "version": 1})},
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["tools_used"] == ["rag_tool", "operator", "censor"]

    def test_deterministic_order_with_loans(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps({"is_valid": True, "reasons": []})},
            {"type": "operator", "data": json.dumps({"data": [], "version": 1})},
            {"type": "loans", "data": "{}"},
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["tools_used"] == ["rag_tool", "loans", "operator", "censor"]

    def test_rag_tool_before_loans_when_both_present(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "loans", "data": "[]"},
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["tools_used"] == ["rag_tool", "loans"]

    def test_only_present_tools(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["tools_used"] == ["rag_tool"]

    def test_no_tools_no_key(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Just a thought."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "tools_used" not in result

    def test_links_suggestions_not_counted_as_tools(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "links", "data": json.dumps({"data": [], "version": "1"})},
            {"type": "suggestions", "data": json.dumps({"data": [], "version": "1"})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "tools_used" not in result


class TestComplexScenarios:
    """Full message scenarios matching task examples."""

    def test_example_a_bot_with_rag_links_suggestions(self) -> None:
        """Task Example A: BOT message with rag_tool, links, suggestions."""
        rag_docs = [
            {"question": "На какие сроки выдаются кредиты", "answer": "Срок кредита — от 3 мес до 3 лет."},
            {"question": "Какие проценты по кредиту", "answer": "Ставка — от 28 до 49% годовых."},
        ]
        links_payload = {"data": [{"title": "Оставить заявку", "value": "tbcuz://space-loan"}], "version": "1"}
        suggestions_payload = {"data": [{"value": "Как банк определяет ставку?"}], "version": "1"}
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: User wants to buy a car but has no money; explain credit options."},
            {"type": "tool_call", "data": "rag_tool_call"},
            {"type": "rag_tool", "data": json.dumps(rag_docs)},
            {"type": "links", "data": json.dumps(links_payload)},
            {"type": "suggestions", "data": json.dumps(suggestions_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "User wants to buy a car but has no money; explain credit options."
        assert result["rag_tool"] == rag_docs
        assert result["links"] == links_payload
        assert result["suggestions"] == suggestions_payload
        assert result["tools_used"] == ["rag_tool"]
        assert "tool_call" not in result

    def test_example_b_user_with_censor(self) -> None:
        """Task Example B: USER message with censor."""
        censor_payload = {
            "is_valid": True,
            "reasons": [
                {"label": "Harassment & Psychological Abuse", "is_valid": True, "probability": 0.003598226001486182},
                {"label": "prompt_injection", "is_valid": True, "probability": 0.003027981845661998},
            ],
        }
        raw: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps(censor_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["censor"] == censor_payload
        assert result["tools_used"] == ["censor"]
        assert "thought" not in result

    def test_example_c_bot_with_operator(self) -> None:
        """Task Example C: BOT message with operator handoff."""
        operator_payload = {"data": [{"name": "Ismoilbek"}], "version": 1}
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: User confirmed they want to be connected to a human operator."},
            {"type": "tool_call", "data": "operator_call"},
            {"type": "operator", "data": json.dumps(operator_payload)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "User confirmed they want to be connected to a human operator."
        assert result["operator"] == operator_payload
        assert result["tools_used"] == ["operator"]

    def test_multiple_thoughts_multiple_tool_calls(self) -> None:
        """Multiple thoughts and tool_calls: select nearest thought before first tool_call."""
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: First thought."},
            {"type": "thought", "data": "Thought: Second thought before tool."},
            {"type": "tool_call", "data": "call_1"},
            {"type": "thought", "data": "Thought: Third thought between calls."},
            {"type": "tool_call", "data": "call_2"},
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Second thought before tool."

    def test_entries_with_missing_type_ignored(self) -> None:
        raw: list[dict[str, Any]] = [
            {"data": "no type field"},
            {"type": "thought", "data": "Thought: Valid."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Valid."

    def test_unknown_type_ignored(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "unknown_event", "data": "something"},
            {"type": "thought", "data": "Thought: Valid."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "unknown_event" not in result
        assert result["thought"] == "Valid."

    def test_entry_with_missing_data_key(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == ""

    def test_thought_data_is_not_string(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": 42},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "42"


class TestRagToolRequestExtraction:
    """Extract rag_tool request query from tool_call entries."""

    def test_rag_tool_call_extracts_request(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: User wants card info."},
            {"type": "tool_call", "data": 'Action: rag_tool("что надо для открытия карты")'},
            {"type": "rag_tool", "data": json.dumps([{"question": "Q", "answer": "A"}])},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["request"] == "что надо для открытия карты"
        assert result["rag_tool"] == [{"question": "Q", "answer": "A"}]

    def test_no_rag_tool_call_no_request(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Greeting."},
            {"type": "tool_call", "data": "Action: operator()"},
            {"type": "operator", "data": json.dumps({"data": [], "version": 1})},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "request" not in result

    def test_no_tool_call_entries_no_request(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Just thinking."},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "request" not in result

    def test_rag_tool_call_without_response_still_extracts_request(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Searching."},
            {"type": "tool_call", "data": 'Action: rag_tool("search query")'},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["request"] == "search query"
        assert "rag_tool" not in result

    def test_malformed_rag_tool_call_no_request(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Broken."},
            {"type": "tool_call", "data": 'Action: rag_tool("missing closing paren'},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "request" not in result

    def test_malformed_rag_tool_call_missing_quote(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Broken."},
            {"type": "tool_call", "data": "Action: rag_tool(no quotes)"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert "request" not in result

    def test_rag_tool_request_with_full_scenario(self) -> None:
        """Full scenario: thought + tool_call with rag_tool + rag_tool response."""
        rag_docs = [
            {"question": "Какие проценты по кредиту", "answer": "Ставка — от 28%."},
        ]
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Explain credit options."},
            {"type": "tool_call", "data": 'Action: rag_tool("какие проценты по кредиту")'},
            {"type": "rag_tool", "data": json.dumps(rag_docs)},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["thought"] == "Explain credit options."
        assert result["request"] == "какие проценты по кредиту"
        assert result["rag_tool"] == rag_docs
        assert result["tools_used"] == ["rag_tool"]

    def test_multiple_tool_calls_first_rag_tool_wins(self) -> None:
        raw: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Multi-tool."},
            {"type": "tool_call", "data": 'Action: rag_tool("first query")'},
            {"type": "tool_call", "data": 'Action: rag_tool("second query")'},
            {"type": "rag_tool", "data": "[]"},
        ]
        result = normalize_llm_message_metadata(raw)
        assert isinstance(result, dict)
        assert result["request"] == "first query"
