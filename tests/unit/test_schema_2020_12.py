"""Bounded JSON Schema 2020-12 validation (MCP 2026-07-28)."""

from __future__ import annotations

from typing import Any

import pytest

from milo.errors import InputError
from milo.schema import (
    MAX_SCHEMA_EVALUATIONS,
    UnsupportedSchemaError,
    check_schema_support,
    validate_arguments,
)


def _schema(prop: dict[str, Any], **root: Any) -> dict[str, Any]:
    return {"type": "object", "properties": {"x": prop}, "required": ["x"], **root}


@pytest.mark.parametrize(
    ("prop", "good", "bad"),
    [
        ({"allOf": [{"type": "integer"}, {"minimum": 3}]}, 4, 2),
        ({"oneOf": [{"type": "integer"}, {"type": "string"}]}, 4, [1]),
        ({"oneOf": [{"type": "integer"}, {"minimum": 0}]}, -1, 5),
        ({"type": "integer", "not": {"const": 13}}, 12, 13),
        ({"const": "on"}, "on", "off"),
        ({"type": ["string", "null"]}, None, 3),
        ({"type": "number", "multipleOf": 0.5}, 1.5, 1.2),
        (
            {"type": "array", "prefixItems": [{"type": "string"}], "items": False},
            ["a"],
            ["a", "b"],
        ),
        ({"type": "array", "contains": {"const": 1}, "maxContains": 1}, [1, 2], [1, 1]),
        (
            {"type": "object", "dependentRequired": {"card": ["cvv"]}},
            {"card": 1, "cvv": 2},
            {"card": 1},
        ),
        (
            {"type": "object", "patternProperties": {"^n_": {"type": "integer"}}},
            {"n_a": 1},
            {"n_a": "x"},
        ),
        ({"type": "object", "propertyNames": {"maxLength": 2}}, {"ab": 1}, {"abc": 1}),
        ({"type": "object", "minProperties": 1, "maxProperties": 1}, {"a": 1}, {}),
        (
            {
                "type": "object",
                "if": {"properties": {"kind": {"const": "a"}}},
                "then": {"required": ["a"]},
                "else": {"required": ["b"]},
            },
            {"kind": "z", "b": 1},
            {"kind": "a", "b": 1},
        ),
    ],
)
def test_supported_2020_12_keywords_accept_and_reject(
    prop: dict[str, Any], good: Any, bad: Any
) -> None:
    schema = _schema(prop)
    assert check_schema_support(schema) == []
    assert validate_arguments(schema, {"x": good})["x"] == good
    with pytest.raises(InputError):
        validate_arguments(schema, {"x": bad})


def test_local_ref_with_json_pointer_and_siblings() -> None:
    schema = _schema(
        {"$ref": "#/$defs/small", "minimum": 1},
        **{"$defs": {"small": {"type": "integer", "maximum": 5}}},
    )
    assert validate_arguments(schema, {"x": 3}) == {"x": 3}
    for bad in (0, 6):
        with pytest.raises(InputError):
            validate_arguments(schema, {"x": bad})


@pytest.mark.parametrize(
    ("schema", "fragment"),
    [
        (_schema({"type": "object", "unevaluatedProperties": False}), "unevaluatedProperties"),
        (_schema({"$dynamicRef": "#node"}), "$dynamicRef"),
        (_schema({"$ref": "https://example.com/schema.json"}), "non-local"),
        (_schema({"$ref": "#/$defs/missing"}), "unresolvable"),
        (
            {**_schema({"type": "string"}), "$schema": "http://json-schema.org/draft-04/schema#"},
            "dialect",
        ),
    ],
)
def test_unsupported_schemas_are_rejected_not_permissive(
    schema: dict[str, Any], fragment: str
) -> None:
    problems = check_schema_support(schema)
    assert any(fragment in problem for problem in problems)
    with pytest.raises(UnsupportedSchemaError, match="supported JSON Schema 2020-12 subset"):
        validate_arguments(schema, {"x": "anything"})


def test_composition_evaluation_is_bounded() -> None:
    # Each item only matches the last top-level branch after exhausting two
    # deep anyOf trees, so 50 items cost far more than the evaluation cap.
    branch: dict[str, Any] = {"type": "string"}
    for _ in range(7):
        branch = {"anyOf": [branch, branch]}
    item = {"anyOf": [branch, branch, {"type": "boolean"}]}
    schema = _schema({"type": "array", "items": item})
    assert validate_arguments(schema, {"x": [True]}) == {"x": [True]}
    with pytest.raises(InputError) as caught:
        validate_arguments(schema, {"x": [True] * 50})
    assert caught.value.constraint == {"maxSchemaEvaluations": MAX_SCHEMA_EVALUATIONS}
