"""Tests for snake_case key conversion utility."""

import pytest

from app.utils.case_convert import convert_keys_to_snake_case, to_snake_case


class TestToSnakeCase:
    """Unit tests for to_snake_case single-key conversion."""

    @pytest.mark.parametrize(
        ("input_key", "expected"),
        [
            ("phoneNumber", "phone_number"),
            ("firstName", "first_name"),
            ("resultCall", "result_call"),
            ("isAutoban", "is_autoban"),
        ],
    )
    def test_camel_case(self, input_key: str, expected: str) -> None:
        assert to_snake_case(input_key) == expected

    @pytest.mark.parametrize(
        ("input_key", "expected"),
        [
            ("PhoneNumber", "phone_number"),
            ("FirstName", "first_name"),
            ("ResultCall", "result_call"),
            ("InteractionId", "interaction_id"),
        ],
    )
    def test_pascal_case(self, input_key: str, expected: str) -> None:
        assert to_snake_case(input_key) == expected

    @pytest.mark.parametrize(
        ("input_key",),
        [
            ("phone_number",),
            ("first_name",),
            ("already_snake",),
            ("simple",),
        ],
    )
    def test_already_snake_case(self, input_key: str) -> None:
        assert to_snake_case(input_key) == input_key

    @pytest.mark.parametrize(
        ("input_key", "expected"),
        [
            ("HTMLParser", "html_parser"),
            ("getHTTPResponse", "get_http_response"),
            ("XMLToJSON", "xml_to_json"),
            ("IOError", "io_error"),
            ("getURL", "get_url"),
        ],
    )
    def test_consecutive_uppercase(self, input_key: str, expected: str) -> None:
        assert to_snake_case(input_key) == expected

    def test_single_char(self) -> None:
        assert to_snake_case("A") == "a"

    def test_empty_string(self) -> None:
        assert to_snake_case("") == ""

    def test_all_uppercase(self) -> None:
        assert to_snake_case("URL") == "url"


class TestConvertKeysToSnakeCase:
    """Unit tests for recursive convert_keys_to_snake_case."""

    def test_none_returns_none(self) -> None:
        assert convert_keys_to_snake_case(None) is None

    def test_empty_dict(self) -> None:
        assert convert_keys_to_snake_case({}) == {}

    def test_flat_dict_camel(self) -> None:
        data = {"phoneNumber": "123", "firstName": "Alice"}
        expected = {"phone_number": "123", "first_name": "Alice"}
        assert convert_keys_to_snake_case(data) == expected

    def test_flat_dict_pascal(self) -> None:
        data = {"PhoneNumber": "123", "FirstName": "Alice"}
        expected = {"phone_number": "123", "first_name": "Alice"}
        assert convert_keys_to_snake_case(data) == expected

    def test_nested_dict(self) -> None:
        data = {
            "userData": {
                "firstName": "Alice",
                "contactInfo": {
                    "phoneNumber": "123",
                    "emailAddress": "a@b.c",
                },
            }
        }
        expected = {
            "user_data": {
                "first_name": "Alice",
                "contact_info": {
                    "phone_number": "123",
                    "email_address": "a@b.c",
                },
            }
        }
        assert convert_keys_to_snake_case(data) == expected

    def test_list_of_dicts(self) -> None:
        data = [
            {"firstName": "Alice", "lastName": "Smith"},
            {"firstName": "Bob", "lastName": "Jones"},
        ]
        expected = [
            {"first_name": "Alice", "last_name": "Smith"},
            {"first_name": "Bob", "last_name": "Jones"},
        ]
        assert convert_keys_to_snake_case(data) == expected

    def test_mixed_list(self) -> None:
        data = [{"firstName": "Alice"}, "plain_string", 42, None]
        expected = [{"first_name": "Alice"}, "plain_string", 42, None]
        assert convert_keys_to_snake_case(data) == expected

    def test_non_string_keys_unchanged(self) -> None:
        data = {1: "one", "camelCase": "val", (2, 3): "tuple_key"}
        result = convert_keys_to_snake_case(data)
        assert result == {1: "one", "camel_case": "val", (2, 3): "tuple_key"}

    def test_primitive_passthrough(self) -> None:
        assert convert_keys_to_snake_case("hello") == "hello"
        assert convert_keys_to_snake_case(42) == 42
        assert convert_keys_to_snake_case(3.14) == 3.14
        assert convert_keys_to_snake_case(True) is True

    def test_deeply_nested(self) -> None:
        data = {"level1": {"level2": {"level3": {"deepKey": "value"}}}}
        expected = {"level1": {"level2": {"level3": {"deep_key": "value"}}}}
        assert convert_keys_to_snake_case(data) == expected

    def test_dict_inside_list_inside_dict(self) -> None:
        data = {"itemList": [{"itemName": "a"}, {"itemName": "b"}]}
        expected = {"item_list": [{"item_name": "a"}, {"item_name": "b"}]}
        assert convert_keys_to_snake_case(data) == expected

    def test_already_snake_case_no_op(self) -> None:
        data = {"phone_number": "123", "first_name": "Alice"}
        assert convert_keys_to_snake_case(data) == data

    def test_consecutive_uppercase_in_dict(self) -> None:
        data = {"HTMLParser": "v1", "getHTTPResponse": 200}
        expected = {"html_parser": "v1", "get_http_response": 200}
        assert convert_keys_to_snake_case(data) == expected

    def test_empty_list(self) -> None:
        assert convert_keys_to_snake_case([]) == []
