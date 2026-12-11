"""Function signature → JSON Schema for MCP tool compatibility."""

from __future__ import annotations

import dataclasses
import enum
import functools
import inspect
import json
import math
import re as _re
import types
import typing
import warnings
from collections.abc import Callable, Mapping
from contextvars import ContextVar
from typing import Any, Literal, Union, get_args, get_origin

# ---------------------------------------------------------------------------
# Annotated constraint markers
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True, slots=True)
class MinLen:
    """Minimum length for strings (minLength) or items for arrays (minItems)."""

    value: int


@dataclasses.dataclass(frozen=True, slots=True)
class MaxLen:
    """Maximum length for strings (maxLength) or items for arrays (maxItems)."""

    value: int


@dataclasses.dataclass(frozen=True, slots=True)
class Gt:
    """Exclusive minimum constraint for numbers."""

    value: int | float


@dataclasses.dataclass(frozen=True, slots=True)
class Lt:
    """Exclusive maximum constraint for numbers."""

    value: int | float


@dataclasses.dataclass(frozen=True, slots=True)
class Ge:
    """Inclusive minimum constraint for numbers."""

    value: int | float


@dataclasses.dataclass(frozen=True, slots=True)
class Le:
    """Inclusive maximum constraint for numbers."""

    value: int | float


@dataclasses.dataclass(frozen=True, slots=True)
class Pattern:
    """Regex pattern constraint for strings."""

    value: str


@dataclasses.dataclass(frozen=True, slots=True)
class Description:
    """Override or supplement the parameter description."""

    value: str


@dataclasses.dataclass(frozen=True, slots=True)
class Positional:
    """Present an ``Annotated`` parameter as a positional CLI argument."""

    metavar: str = ""


@dataclasses.dataclass(frozen=True, slots=True)
class Option:
    """Customize an ``Annotated`` CLI option without changing its schema name."""

    aliases: tuple[str, ...] = ()
    metavar: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "aliases", tuple(self.aliases))
        invalid = [alias for alias in self.aliases if not alias.startswith("-")]
        if invalid:
            msg = f"Option aliases must start with '-': {invalid!r}"
            raise ValueError(msg)


_CONSTRAINT_MAP: dict[type, str] = {
    MinLen: "minLength",
    MaxLen: "maxLength",
    Gt: "exclusiveMinimum",
    Lt: "exclusiveMaximum",
    Ge: "minimum",
    Le: "maximum",
    Pattern: "pattern",
    Description: "description",
}


_TYPE_MAP: dict[type, str] = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
}


def function_to_schema(
    func: Callable[..., Any],
    *,
    strict: bool = False,
    warn_missing_docs: bool = False,
) -> dict[str, Any]:
    """Generate MCP-compatible JSON Schema from function type annotations.

    Parameters with defaults are optional (not in required).
    X | None unions unwrapped to base type.
    Supports: str, int, float, bool, list[X], dict[str, X], X | None,
    Enum, Literal, dataclass, TypedDict, Union.

    Parameter descriptions are extracted from the function's docstring
    (Google, NumPy, or Sphinx style) and included as ``"description"``
    fields in the schema properties.

    ``Context``-typed parameters (and any parameter named ``ctx``) are
    intentionally omitted from the returned schema. The CLI dispatcher
    injects them at call time, so they are invisible to MCP clients and
    should not appear in ``tools/list`` descriptors. See
    :func:`_is_context_type` for the exact detection rules.

    When *strict* is True, unrecognized type annotations raise
    :class:`TypeError` instead of silently falling back to ``"string"``.

    When *warn_missing_docs* is True, every schema parameter without a
    description (no ``Args:`` entry and no ``Annotated[..., Description(...)]``)
    emits a :class:`UserWarning`. Default ``False`` so production schema
    generation stays silent; ``milo verify`` opts in.
    """
    schema, undocumented = _function_to_schema_cached(func, strict=strict)
    if warn_missing_docs:
        for name in undocumented:
            warnings.warn(
                f"Parameter {name!r} has no description; "
                f"add an 'Args:' entry to the docstring or "
                f"Annotated[..., Description(...)] to the type",
                UserWarning,
                stacklevel=2,
            )
    return schema


#: JSON Schema dialects Milo validates. MCP 2026-07-28 makes 2020-12 the
#: default when a schema has no $schema field.
SUPPORTED_SCHEMA_DIALECTS = frozenset(
    {
        "https://json-schema.org/draft/2020-12/schema",
        "https://json-schema.org/draft/2020-12/schema#",
    }
)

#: 2020-12 keywords Milo deliberately does not evaluate. A schema that uses
#: one is rejected with a clear error instead of being treated as permissive.
UNSUPPORTED_SCHEMA_KEYWORDS = frozenset(
    {
        "$dynamicRef",
        "$dynamicAnchor",
        "$recursiveRef",
        "$recursiveAnchor",
        "unevaluatedProperties",
        "unevaluatedItems",
        "dependentSchemas",
    }
)

#: Resource bounds for composition keywords (MCP 2026-07-28, "Composition-
#: Keyword Resource Use"). They stop a hostile schema from turning argument
#: validation into a denial-of-service vector.
MAX_SCHEMA_DEPTH = 64
MAX_SCHEMA_EVALUATIONS = 10_000

_SCHEMA_SUBSCHEMA_KEYS = (
    "items",
    "additionalProperties",
    "not",
    "if",
    "then",
    "else",
    "contains",
    "propertyNames",
)
_SCHEMA_SUBSCHEMA_LISTS = ("anyOf", "allOf", "oneOf", "prefixItems")
_SCHEMA_SUBSCHEMA_MAPS = ("properties", "patternProperties", "$defs", "definitions")


class UnsupportedSchemaError(ValueError):
    """Raised when a command schema needs JSON Schema features Milo rejects."""


class _SchemaBudgetExceededError(Exception):
    """Internal: escapes composition keywords that swallow InputError."""

    def __init__(self, argument: str) -> None:
        super().__init__(argument)
        self.argument = argument


class _Budget:
    __slots__ = ("remaining",)

    def __init__(self) -> None:
        self.remaining = MAX_SCHEMA_EVALUATIONS


_budget: ContextVar[_Budget | None] = ContextVar("milo_schema_budget", default=None)


def check_schema_support(schema: Mapping[str, Any]) -> list[str]:
    """Return problems that stop Milo from validating *schema* faithfully.

    An empty list means every keyword is inside Milo's bounded 2020-12
    subset. Problems include an unsupported $schema dialect, keywords in
    UNSUPPORTED_SCHEMA_KEYWORDS, non-local $ref targets (never fetched, per
    MCP 2026-07-28), unresolvable local refs, and nesting deeper than
    MAX_SCHEMA_DEPTH.
    """
    problems: list[str] = []
    dialect = schema.get("$schema")
    if dialect is not None and dialect not in SUPPORTED_SCHEMA_DIALECTS:
        problems.append(f"unsupported JSON Schema dialect {dialect!r}; use 2020-12")

    def walk(node: Any, path: str, depth: int) -> None:
        if not isinstance(node, Mapping):
            return
        if depth > MAX_SCHEMA_DEPTH:
            problems.append(f"{path}: schema nesting exceeds {MAX_SCHEMA_DEPTH} levels")
            return
        problems.extend(
            f"{path}: keyword {keyword!r} is not supported"
            for keyword in sorted(UNSUPPORTED_SCHEMA_KEYWORDS.intersection(node))
        )
        ref = node.get("$ref")
        if isinstance(ref, str):
            if not ref.startswith("#"):
                problems.append(f"{path}: non-local $ref {ref!r} is never dereferenced")
            elif _lookup_pointer(schema, ref) is None:
                problems.append(f"{path}: unresolvable $ref {ref!r}")
        for key in _SCHEMA_SUBSCHEMA_KEYS:
            if key in node:
                walk(node[key], f"{path}/{key}", depth + 1)
        for key in _SCHEMA_SUBSCHEMA_LISTS:
            children = node.get(key)
            if isinstance(children, list):
                for index, child in enumerate(children):
                    walk(child, f"{path}/{key}/{index}", depth + 1)
        for key in _SCHEMA_SUBSCHEMA_MAPS:
            children = node.get(key)
            if isinstance(children, Mapping):
                for name, child in children.items():
                    walk(child, f"{path}/{key}/{name}", depth + 1)

    walk(schema, "#", 0)
    return problems


def _lookup_pointer(root: Mapping[str, Any], ref: str) -> Any:
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        return None
    node: Any = root
    for raw in ref[2:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and token in node:
            node = typing.cast("dict[str, Any]", node)[token]
        elif isinstance(node, list) and token.isdigit() and int(token) < len(node):
            node = node[int(token)]
        else:
            return None
    return node if isinstance(node, Mapping) else None


@functools.lru_cache(maxsize=256)
def _schema_problems_cached(schema_json: str) -> tuple[str, ...]:
    return tuple(check_schema_support(json.loads(schema_json)))


def _ensure_supported_schema(schema: Mapping[str, Any]) -> None:
    try:
        key = json.dumps(schema, sort_keys=True, default=str)
    except TypeError, ValueError:
        problems: tuple[str, ...] = tuple(check_schema_support(schema))
    else:
        problems = _schema_problems_cached(key)
    if problems:
        raise UnsupportedSchemaError(
            "Command schema is outside Milo's supported JSON Schema 2020-12 subset: "
            + "; ".join(problems)
        )


def validate_arguments(
    schema: dict[str, Any],
    arguments: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate and coerce command arguments against Milo's JSON Schema.

    The returned mapping is a new dictionary. String inputs are coerced only
    when the schema declares a non-string primitive, array, or object type.
    Unknown and missing arguments are rejected before handler execution.

    Milo validates a bounded JSON Schema 2020-12 subset: type (single or
    list), enum, const, string/number/array/object constraints, local $ref,
    anyOf, allOf, oneOf, not, if/then/else, prefixItems, contains,
    patternProperties, propertyNames, and dependentRequired. Schemas that need
    anything else raise UnsupportedSchemaError; evaluation is capped by
    MAX_SCHEMA_DEPTH and MAX_SCHEMA_EVALUATIONS.
    """
    _ensure_supported_schema(schema)
    token = _budget.set(_Budget())
    try:
        return _validate_arguments(schema, arguments)
    except _SchemaBudgetExceededError as exc:
        _raise_argument_error(
            code_name="INP_ARGUMENT_CONSTRAINT",
            argument=exc.argument,
            message=(
                f"Argument {exc.argument!r} needs more than {MAX_SCHEMA_EVALUATIONS} "
                "schema evaluations."
            ),
            constraint={"maxSchemaEvaluations": MAX_SCHEMA_EVALUATIONS},
            reason="schema_budget_exceeded",
            suggestion="Simplify the value or the command schema.",
        )
    finally:
        _budget.reset(token)


def _validate_arguments(
    schema: dict[str, Any],
    arguments: Mapping[str, Any],
) -> dict[str, Any]:
    properties = schema.get("properties", {})
    required = schema.get("required", ())

    for name in arguments:
        if name not in properties:
            _raise_argument_error(
                code_name="INP_UNEXPECTED_ARGUMENT",
                argument=name,
                message=f"Unexpected argument {name!r}.",
                constraint={"additionalProperties": False},
                reason="unexpected_argument",
                suggestion=f"Remove {name!r}; it is not declared by this command.",
            )

    for name in required:
        if name not in arguments:
            _raise_argument_error(
                code_name="INP_REQUIRED_ARGUMENT",
                argument=name,
                message=f"Missing required argument {name!r}.",
                constraint={"required": True},
                reason="missing_required_argument",
                suggestion=f"Provide {name!r}.",
            )

    validated = {
        name: _validate_schema_value(value, properties[name], argument=name, root=schema)
        for name, value in arguments.items()
    }
    for name, value_schema in properties.items():
        if (
            name not in arguments
            and "default" in value_schema
            and value_schema["default"] is not None
        ):
            _validate_schema_value(
                value_schema["default"], value_schema, argument=name, root=schema
            )
    return validated


def _validate_schema_value(
    value: Any,
    value_schema: dict[str, Any],
    *,
    argument: str,
    root: dict[str, Any],
) -> Any:
    budget = _budget.get()
    if budget is not None:
        budget.remaining -= 1
        if budget.remaining < 0:
            raise _SchemaBudgetExceededError(argument)
    if isinstance(value_schema, bool):
        if value_schema:
            return value
        _raise_argument_error(
            code_name="INP_UNEXPECTED_ARGUMENT",
            argument=argument,
            message=f"Argument {argument!r} is not allowed.",
            constraint={"schema": False},
            reason="unexpected_argument",
            suggestion=f"Remove {argument!r}.",
        )
    value_schema = _resolve_schema_ref(value_schema, root)

    if value is None and value_schema.get("default", object()) is None:
        return None

    value = _validate_composition(value, value_schema, argument=argument, root=root)

    if "anyOf" in value_schema:
        from milo.errors import InputError

        for candidate in value_schema["anyOf"]:
            try:
                return _validate_schema_value(value, candidate, argument=argument, root=root)
            except InputError:
                continue
        _raise_argument_error(
            code_name="INP_ARGUMENT_TYPE",
            argument=argument,
            message=f"Argument {argument!r} does not match any allowed type.",
            constraint={"anyOf": value_schema["anyOf"]},
            reason="type_mismatch",
            suggestion="Use a value matching one of the declared schema alternatives.",
        )

    expected = value_schema.get("type")
    if isinstance(expected, list):
        coerced = _coerce_type_union(value, expected, argument=argument)
        expected = _json_type(coerced)
        if expected == "integer" and "number" in value_schema["type"]:
            expected = "number"
    else:
        coerced = _coerce_schema_type(value, expected, argument=argument)
        if expected is None:
            # Untyped 2020-12 schemas still apply the constraints that match
            # the instance's JSON type.
            expected = _json_type(coerced)

    if "const" in value_schema and not _json_equal(coerced, value_schema["const"]):
        _raise_constraint_error(
            argument,
            "const",
            value_schema["const"],
            f"Use exactly {value_schema['const']!r}.",
        )

    if "enum" in value_schema and coerced not in value_schema["enum"]:
        _raise_constraint_error(
            argument,
            "enum",
            value_schema["enum"],
            f"Use one of: {', '.join(map(repr, value_schema['enum']))}.",
        )

    if expected == "string":
        _validate_string_constraints(coerced, value_schema, argument)
    elif expected in {"integer", "number"}:
        _validate_number_constraints(coerced, value_schema, argument)
    elif expected == "array":
        _validate_array_constraints(coerced, value_schema, argument, root)
    elif expected == "object":
        coerced = _validate_object_constraints(coerced, value_schema, argument, root)

    return coerced


def _resolve_schema_ref(value_schema: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
    ref = value_schema.get("$ref")
    if not isinstance(ref, str):
        return value_schema
    resolved = _lookup_pointer(root, ref)
    if not isinstance(resolved, dict):
        raise UnsupportedSchemaError(f"Unresolvable $ref {ref!r}")
    siblings = {key: item for key, item in value_schema.items() if key != "$ref"}
    if not siblings:
        return resolved
    # 2020-12 applies $ref alongside sibling keywords.
    return {**siblings, "allOf": [*siblings.get("allOf", ()), resolved]}


def _validate_composition(
    value: Any,
    value_schema: dict[str, Any],
    *,
    argument: str,
    root: dict[str, Any],
) -> Any:
    """Apply allOf, oneOf, not, and if/then/else before type checks."""
    from milo.errors import InputError

    for candidate in value_schema.get("allOf", ()):
        value = _validate_schema_value(value, candidate, argument=argument, root=root)

    if "oneOf" in value_schema:
        matches: list[Any] = []
        for candidate in value_schema["oneOf"]:
            try:
                matches.append(
                    _validate_schema_value(value, candidate, argument=argument, root=root)
                )
            except InputError:
                continue
        if len(matches) != 1:
            _raise_argument_error(
                code_name="INP_ARGUMENT_TYPE",
                argument=argument,
                message=(
                    f"Argument {argument!r} must match exactly one allowed schema; "
                    f"it matched {len(matches)}."
                ),
                constraint={"oneOf": value_schema["oneOf"]},
                reason="type_mismatch",
                suggestion="Use a value matching exactly one declared alternative.",
            )
        value = matches[0]

    if "not" in value_schema:
        try:
            _validate_schema_value(value, value_schema["not"], argument=argument, root=root)
        except InputError:
            pass
        else:
            _raise_constraint_error(
                argument,
                "not",
                value_schema["not"],
                "Use a value that does not match the excluded schema.",
            )

    if "if" in value_schema:
        try:
            _validate_schema_value(value, value_schema["if"], argument=argument, root=root)
        except InputError:
            branch = value_schema.get("else")
        else:
            branch = value_schema.get("then")
        if branch is not None:
            value = _validate_schema_value(value, branch, argument=argument, root=root)
    return value


def _json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "integer" if value.is_integer() else "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def _json_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def _coerce_type_union(value: Any, expected: list[Any], *, argument: str) -> Any:
    """Coerce against a 2020-12 type list, preferring an exact JSON type match."""
    from milo.errors import InputError

    actual = _json_type(value)
    if actual in expected or (actual == "integer" and "number" in expected):
        return value
    for candidate in expected:
        try:
            return _coerce_schema_type(value, candidate, argument=argument)
        except InputError:
            continue
    _raise_argument_error(
        code_name="INP_ARGUMENT_TYPE",
        argument=argument,
        message=f"Argument {argument!r} must be one of types {expected!r}.",
        constraint={"type": expected},
        reason="type_mismatch",
        suggestion=f"Provide {argument!r} as one of: {', '.join(map(str, expected))}.",
    )


def _coerce_schema_type(value: Any, expected: Any, *, argument: str) -> Any:
    if expected is None:
        return value

    coerced = value
    try:
        if expected == "string":
            if not isinstance(value, str):
                raise TypeError
        elif expected == "integer":
            if isinstance(value, bool):
                raise TypeError
            if isinstance(value, str):
                coerced = int(value)
            elif not isinstance(value, int):
                raise TypeError
        elif expected == "number":
            if isinstance(value, bool):
                raise TypeError
            if isinstance(value, str):
                coerced = float(value)
            elif not isinstance(value, (int, float)):
                raise TypeError
            if not math.isfinite(coerced):
                raise TypeError
        elif expected == "boolean":
            if isinstance(value, str):
                normalized = value.strip().lower()
                if normalized in {"true", "1", "yes", "on"}:
                    coerced = True
                elif normalized in {"false", "0", "no", "off"}:
                    coerced = False
                else:
                    raise TypeError
            elif not isinstance(value, bool):
                raise TypeError
        elif expected == "null":
            if value is not None:
                raise TypeError
        elif expected == "array":
            if isinstance(value, str):
                coerced = json.loads(value)
            elif isinstance(value, (list, tuple, set, frozenset)):
                coerced = list(value)
            if not isinstance(coerced, list):
                raise TypeError
        elif expected == "object":
            if isinstance(value, str):
                coerced = json.loads(value)
            if not isinstance(coerced, dict):
                raise TypeError
    except TypeError, ValueError:
        _raise_argument_error(
            code_name="INP_ARGUMENT_TYPE",
            argument=argument,
            message=f"Argument {argument!r} must be of type {expected!r}.",
            constraint={"type": expected},
            reason="type_mismatch",
            suggestion=f"Provide {argument!r} as {expected}.",
        )
    return coerced


def _validate_string_constraints(value: str, value_schema: dict[str, Any], argument: str) -> None:
    if "minLength" in value_schema and len(value) < value_schema["minLength"]:
        _raise_constraint_error(
            argument,
            "minLength",
            value_schema["minLength"],
            f"Use at least {value_schema['minLength']} character(s).",
        )
    if "maxLength" in value_schema and len(value) > value_schema["maxLength"]:
        _raise_constraint_error(
            argument,
            "maxLength",
            value_schema["maxLength"],
            f"Use at most {value_schema['maxLength']} character(s).",
        )
    if "pattern" in value_schema and _re.search(value_schema["pattern"], value) is None:
        _raise_constraint_error(
            argument,
            "pattern",
            value_schema["pattern"],
            f"Use text matching /{value_schema['pattern']}/.",
        )


def _validate_number_constraints(
    value: int | float, value_schema: dict[str, Any], argument: str
) -> None:
    checks = (
        ("minimum", lambda bound: value >= bound, "greater than or equal to"),
        ("maximum", lambda bound: value <= bound, "less than or equal to"),
        ("exclusiveMinimum", lambda bound: value > bound, "greater than"),
        ("exclusiveMaximum", lambda bound: value < bound, "less than"),
    )
    for key, predicate, wording in checks:
        if key in value_schema and not predicate(value_schema[key]):
            _raise_constraint_error(
                argument,
                key,
                value_schema[key],
                f"Use a value {wording} {value_schema[key]}.",
            )
    divisor = value_schema.get("multipleOf")
    if isinstance(divisor, (int, float)) and divisor > 0:
        quotient = value / divisor
        if not math.isclose(quotient, round(quotient), rel_tol=0, abs_tol=1e-9):
            _raise_constraint_error(
                argument,
                "multipleOf",
                divisor,
                f"Use a multiple of {divisor}.",
            )


def _validate_array_constraints(
    value: list[Any],
    value_schema: dict[str, Any],
    argument: str,
    root: dict[str, Any],
) -> None:
    if "minItems" in value_schema and len(value) < value_schema["minItems"]:
        _raise_constraint_error(
            argument,
            "minItems",
            value_schema["minItems"],
            f"Provide at least {value_schema['minItems']} item(s).",
        )
    if "maxItems" in value_schema and len(value) > value_schema["maxItems"]:
        _raise_constraint_error(
            argument,
            "maxItems",
            value_schema["maxItems"],
            f"Provide at most {value_schema['maxItems']} item(s).",
        )
    if value_schema.get("uniqueItems") and any(
        left == right for index, left in enumerate(value) for right in value[index + 1 :]
    ):
        _raise_constraint_error(
            argument,
            "uniqueItems",
            True,
            "Remove duplicate items.",
        )
    prefix = value_schema.get("prefixItems")
    prefix_len = 0
    if isinstance(prefix, list):
        prefix_len = min(len(prefix), len(value))
        for index in range(prefix_len):
            value[index] = _validate_schema_value(
                value[index],
                prefix[index],
                argument=f"{argument}[{index}]",
                root=root,
            )
    if "contains" in value_schema:
        _validate_contains(value, value_schema, argument, root)
    item_schema = value_schema.get("items")
    if item_schema is False and len(value) > prefix_len:
        _raise_constraint_error(
            argument,
            "items",
            False,
            f"Provide at most {prefix_len} item(s).",
        )
    if isinstance(item_schema, dict):
        for index, item in enumerate(value):
            if index < prefix_len:
                continue
            value[index] = _validate_schema_value(
                item,
                item_schema,
                argument=f"{argument}[{index}]",
                root=root,
            )


def _validate_contains(
    value: list[Any],
    value_schema: dict[str, Any],
    argument: str,
    root: dict[str, Any],
) -> None:
    from milo.errors import InputError

    matched = 0
    for index, item in enumerate(value):
        try:
            _validate_schema_value(
                item,
                value_schema["contains"],
                argument=f"{argument}[{index}]",
                root=root,
            )
        except InputError:
            continue
        matched += 1
    minimum = value_schema.get("minContains", 1)
    maximum = value_schema.get("maxContains")
    if matched < minimum:
        _raise_constraint_error(
            argument,
            "minContains",
            minimum,
            f"Provide at least {minimum} item(s) matching the contains schema.",
        )
    if maximum is not None and matched > maximum:
        _raise_constraint_error(
            argument,
            "maxContains",
            maximum,
            f"Provide at most {maximum} item(s) matching the contains schema.",
        )


def _validate_object_constraints(
    value: dict[str, Any],
    value_schema: dict[str, Any],
    argument: str,
    root: dict[str, Any],
) -> dict[str, Any]:
    properties = value_schema.get("properties", {})
    required = value_schema.get("required", ())
    for name in required:
        if name not in value:
            _raise_argument_error(
                code_name="INP_REQUIRED_ARGUMENT",
                argument=f"{argument}.{name}",
                message=f"Missing required field {name!r} in {argument!r}.",
                constraint={"required": True},
                reason="missing_required_argument",
                suggestion=f"Provide {argument}.{name!s}.",
            )

    for key, bound, wording in (
        ("minProperties", lambda n: len(value) >= n, "at least"),
        ("maxProperties", lambda n: len(value) <= n, "at most"),
    ):
        if key in value_schema and not bound(value_schema[key]):
            _raise_constraint_error(
                argument,
                key,
                value_schema[key],
                f"Provide {wording} {value_schema[key]} field(s).",
            )
    for trigger, needed in value_schema.get("dependentRequired", {}).items():
        if trigger in value:
            for name in needed:
                if name not in value:
                    _raise_argument_error(
                        code_name="INP_REQUIRED_ARGUMENT",
                        argument=f"{argument}.{name}",
                        message=f"Field {name!r} is required when {trigger!r} is present.",
                        constraint={"dependentRequired": {trigger: needed}},
                        reason="missing_required_argument",
                        suggestion=f"Provide {argument}.{name!s}.",
                    )
    names_schema = value_schema.get("propertyNames")
    if names_schema is not None:
        for name in value:
            _validate_schema_value(name, names_schema, argument=f"{argument}.{name}", root=root)
    patterns = value_schema.get("patternProperties", {})

    validated = dict(value)
    for name, item in value.items():
        matched_pattern = False
        for pattern, pattern_schema in patterns.items():
            if _re.search(pattern, name) is not None:
                matched_pattern = True
                validated[name] = _validate_schema_value(
                    validated[name],
                    pattern_schema,
                    argument=f"{argument}.{name}",
                    root=root,
                )
        if matched_pattern and name not in properties:
            continue
        if name in properties:
            validated[name] = _validate_schema_value(
                item,
                properties[name],
                argument=f"{argument}.{name}",
                root=root,
            )
        elif value_schema.get("additionalProperties") is False:
            _raise_argument_error(
                code_name="INP_UNEXPECTED_ARGUMENT",
                argument=f"{argument}.{name}",
                message=f"Unexpected field {name!r} in {argument!r}.",
                constraint={"additionalProperties": False},
                reason="unexpected_argument",
                suggestion=f"Remove {argument}.{name!s}.",
            )
        elif isinstance(value_schema.get("additionalProperties"), dict):
            validated[name] = _validate_schema_value(
                item,
                value_schema["additionalProperties"],
                argument=f"{argument}.{name}",
                root=root,
            )
    return validated


def _raise_constraint_error(
    argument: str,
    key: str,
    expected: Any,
    suggestion: str,
) -> typing.NoReturn:
    _raise_argument_error(
        code_name="INP_ARGUMENT_CONSTRAINT",
        argument=argument,
        message=f"Argument {argument!r} violates {key}={expected!r}.",
        constraint={key: expected},
        reason="constraint_violation",
        suggestion=suggestion,
    )


def _raise_argument_error(
    *,
    code_name: str,
    argument: str,
    message: str,
    constraint: dict[str, Any],
    reason: str,
    suggestion: str,
) -> typing.NoReturn:
    from milo.errors import ErrorCode, InputError

    raise InputError(
        ErrorCode[code_name],
        message,
        argument=argument,
        constraint=constraint,
        context={"reason": reason},
        suggestion=suggestion,
    )


@functools.lru_cache(maxsize=256)
def _function_to_schema_cached(
    func: Callable[..., Any], *, strict: bool = False
) -> tuple[dict[str, Any], tuple[str, ...]]:
    """Compute (schema, undocumented_param_names). Cached; warnings live in the wrapper."""
    sig = inspect.signature(func)
    # Resolve string annotations (from __future__ import annotations)
    # include_extras=True preserves Annotated metadata for constraint extraction
    try:
        hints = typing.get_type_hints(func, include_extras=True)
    except NameError:
        # Forward references that can't be resolved — fall back to signature annotations
        warnings.warn(
            f"Could not resolve type hints for {func.__qualname__}: unresolved forward reference. "
            f"Schema will fall back to raw signature annotations.",
            stacklevel=2,
        )
        hints = {}
    except Exception:
        warnings.warn(
            f"Could not resolve type hints for {func.__qualname__}. "
            f"Schema will fall back to raw signature annotations.",
            stacklevel=2,
        )
        hints = {}

    # Extract parameter descriptions from docstring
    param_docs = _parse_param_docs(func.__doc__) if func.__doc__ else {}

    properties: dict[str, Any] = {}
    required: list[str] = []
    defs: dict[str, dict[str, Any]] = {}
    undocumented: list[str] = []

    for name, param in sig.parameters.items():
        if param.kind in {
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        }:
            continue
        annotation = hints.get(name, param.annotation)
        if annotation is inspect.Parameter.empty:
            annotation = str

        # Strip return type
        if name == "return":
            continue

        # Skip Context parameters (injected by CLI dispatcher)
        if _is_context_type(annotation, name):
            continue

        # Unwrap Annotated to check optional underneath
        bare = annotation
        annotated_meta: tuple = ()
        if get_origin(bare) is typing.Annotated:
            annotated_args = get_args(bare)
            bare = annotated_args[0]
            annotated_meta = annotated_args[1:]

        is_optional = _is_optional(bare)
        if is_optional:
            unwrapped = _unwrap_optional(bare)
            if annotated_meta:
                # Re-wrap: Annotated[unwrapped_type, *meta]
                annotation = typing.Annotated[(unwrapped, *annotated_meta)]
            else:
                annotation = unwrapped

        prop = _type_to_schema(annotation, _defs=defs, _strict=strict)

        # Add description from docstring if available
        if name in param_docs:
            prop["description"] = param_docs[name]

        # Track params that ended up with no description from any source
        # (no Args entry and no Annotated[..., Description(...)]). The wrapper
        # turns this into UserWarnings when warn_missing_docs=True.
        if "description" not in prop:
            undocumented.append(name)

        properties[name] = prop

        has_default = param.default is not inspect.Parameter.empty
        if has_default and isinstance(
            param.default, (str, int, float, bool, type(None), list, dict)
        ):
            try:
                json.dumps(param.default)
            except TypeError, ValueError:
                pass  # non-serializable nested value — omit default
            else:
                prop["default"] = param.default
        if not has_default:
            required.append(name)

    result: dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        result["required"] = required
    if defs:
        result["$defs"] = defs
    return result, tuple(undocumented)


def _type_to_schema(
    annotation: Any,
    _seen: set[int] | None = None,
    _defs: dict[str, dict[str, Any]] | None = None,
    *,
    _strict: bool = False,
) -> dict[str, Any]:
    """Convert Python type annotation to JSON Schema fragment.

    *_defs* accumulates ``$defs`` entries for recursive dataclasses so
    they can be emitted as ``{"$ref": "#/$defs/ClassName"}``.

    When *_strict* is True, unrecognized types raise TypeError.
    """
    # Annotated[T, constraints...] — unwrap and apply constraints
    origin = get_origin(annotation)
    if origin is typing.Annotated:
        args = get_args(annotation)
        base_type = args[0]
        schema = _type_to_schema(base_type, _seen, _defs, _strict=_strict)
        is_array = schema.get("type") == "array"
        for meta in args[1:]:
            if isinstance(meta, Positional):
                if "x-milo-cli" in schema:
                    raise ValueError("Use only one Positional or Option marker per parameter")
                schema["x-milo-cli"] = {
                    "kind": "positional",
                    **({"metavar": meta.metavar} if meta.metavar else {}),
                }
                continue
            if isinstance(meta, Option):
                if "x-milo-cli" in schema:
                    raise ValueError("Use only one Positional or Option marker per parameter")
                schema["x-milo-cli"] = {
                    "kind": "option",
                    **({"aliases": list(meta.aliases)} if meta.aliases else {}),
                    **({"metavar": meta.metavar} if meta.metavar else {}),
                }
                continue
            key = _CONSTRAINT_MAP.get(type(meta))
            if key:
                # MinLen/MaxLen map to minItems/maxItems for arrays
                if is_array and key == "minLength":
                    key = "minItems"
                elif is_array and key == "maxLength":
                    key = "maxItems"
                schema[key] = meta.value
        return schema

    # Primitive types
    if annotation in _TYPE_MAP:
        return {"type": _TYPE_MAP[annotation]}

    # Handle bare dict/list/tuple/set/frozenset (unparameterized)
    if annotation is dict:
        return {"type": "object"}
    if annotation is list or annotation is tuple or annotation is set or annotation is frozenset:
        return {"type": "array"}

    # Enum subclass
    if isinstance(annotation, type) and issubclass(annotation, enum.Enum):
        values = [m.value for m in annotation]
        if all(isinstance(v, int) for v in values):
            return {"type": "integer", "enum": values}
        return {"type": "string", "enum": values}

    # Literal
    origin = get_origin(annotation)
    if origin is Literal:
        values = list(get_args(annotation))
        schema: dict[str, Any] = {"enum": values}
        if values and all(isinstance(v, bool) for v in values):
            schema["type"] = "boolean"
        elif values and all(isinstance(v, int) and not isinstance(v, bool) for v in values):
            schema["type"] = "integer"
        elif values and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in values
        ):
            schema["type"] = "number"
        elif values and all(isinstance(v, str) for v in values):
            schema["type"] = "string"
        return schema

    # dataclass
    if dataclasses.is_dataclass(annotation) and isinstance(annotation, type):
        if _seen is None:
            _seen = set()
        if _defs is None:
            _defs = {}
        type_id = id(annotation)
        class_name = annotation.__name__
        if type_id in _seen:
            # Cycle detected — emit $ref
            return {"$ref": f"#/$defs/{class_name}"}
        _seen = _seen | {type_id}
        props = {}
        req = []
        hints = typing.get_type_hints(annotation)
        for f in dataclasses.fields(annotation):
            field_type = hints.get(f.name, str)
            props[f.name] = _type_to_schema(field_type, _seen, _defs, _strict=_strict)
            if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:
                req.append(f.name)
        result: dict[str, Any] = {"type": "object", "properties": props}
        if req:
            result["required"] = req
        # Register in $defs if any field references this class (cycle was hit)
        if class_name in _defs or any(
            "$ref" in str(v) and class_name in str(v) for v in props.values()
        ):
            _defs[class_name] = result
        return result

    # TypedDict
    if _is_typed_dict(annotation):
        if _seen is None:
            _seen = set()
        type_id = id(annotation)
        if type_id in _seen:
            return {"$ref": f"#/$defs/{annotation.__name__}"}
        _seen = _seen | {type_id}
        hints = typing.get_type_hints(annotation)
        props = {}
        for fname, ftype in hints.items():
            props[fname] = _type_to_schema(ftype, _seen, _defs, _strict=_strict)
        result: dict[str, Any] = {"type": "object", "properties": props}
        # TypedDict required keys
        req_keys = getattr(annotation, "__required_keys__", set())
        if req_keys:
            result["required"] = sorted(req_keys)
        return result

    # Union (non-Optional, non-None)
    if origin is Union or origin is types.UnionType:
        args = get_args(annotation)
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) > 1:
            if _seen is None:
                _seen = set()
            return {"anyOf": [_type_to_schema(a, _seen, _defs, _strict=_strict) for a in non_none]}
        if len(non_none) == 1:
            return _type_to_schema(non_none[0], _seen, _defs, _strict=_strict)

    # list[T] with recursive item schema
    if origin is list:
        args = get_args(annotation)
        if args:
            return {
                "type": "array",
                "items": _type_to_schema(args[0], _seen, _defs, _strict=_strict),
            }
        return {"type": "array"}

    # tuple[T, ...] → array with items
    if origin is tuple:
        args = get_args(annotation)
        if args:
            # tuple[T, ...] (homogeneous) or tuple[T] (single-element)
            non_ellipsis = [a for a in args if a is not Ellipsis]
            if non_ellipsis:
                return {
                    "type": "array",
                    "items": _type_to_schema(non_ellipsis[0], _seen, _defs, _strict=_strict),
                }
        return {"type": "array"}

    # set[T] / frozenset[T] → array with uniqueItems
    if origin is set or origin is frozenset:
        args = get_args(annotation)
        schema: dict[str, Any] = {"type": "array", "uniqueItems": True}
        if args:
            schema["items"] = _type_to_schema(args[0], _seen, _defs, _strict=_strict)
        return schema

    # dict[str, V] with additionalProperties
    if origin is dict:
        args = get_args(annotation)
        if args and len(args) == 2:
            return {
                "type": "object",
                "additionalProperties": _type_to_schema(args[1], _seen, _defs, _strict=_strict),
            }
        return {"type": "object"}

    # Unknown type
    type_name = getattr(annotation, "__name__", None) or str(annotation)
    if _strict:
        raise TypeError(
            f"Unrecognized type {type_name!r} in strict schema mode. "
            f"Add explicit schema support or use strict=False."
        )
    warnings.warn(
        f'Unrecognized type {type_name!r} falling back to {{"type": "string"}}',
        UserWarning,
        stacklevel=2,
    )
    return {"type": "string"}


def _is_typed_dict(annotation: Any) -> bool:
    """Check if annotation is a TypedDict subclass."""
    return (
        isinstance(annotation, type)
        and issubclass(annotation, dict)
        and hasattr(annotation, "__annotations__")
        and hasattr(annotation, "__required_keys__")
    )


def _is_optional(annotation: Any) -> bool:
    """Check if annotation is X | None."""
    origin = get_origin(annotation)
    if origin is Union or origin is types.UnionType:
        return type(None) in get_args(annotation)
    return False


def _unwrap_optional(annotation: Any) -> Any:
    """Extract non-None type from X | None."""
    args = get_args(annotation)
    non_none = [a for a in args if a is not type(None)]
    return non_none[0] if len(non_none) == 1 else str


def return_to_schema(func: Callable[..., Any]) -> dict[str, Any] | None:
    """Generate JSON Schema from function return type annotation.

    Returns None if the function has no return annotation or returns None.
    """
    try:
        hints = typing.get_type_hints(func)
    except NameError:
        hints = {}
    except Exception:
        warnings.warn(
            f"Could not resolve return type hints for {func.__qualname__}.",
            stacklevel=2,
        )
        hints = {}

    ret = hints.get("return", inspect.Parameter.empty)
    if ret is inspect.Parameter.empty or ret is type(None):
        return None

    # Unwrap Optional return types
    if _is_optional(ret):
        ret = _unwrap_optional(ret)
        if ret is type(None):
            return None

    return _type_to_schema(ret)


def _is_context_type(annotation: Any, name: str) -> bool:
    """Check if an annotation refers to milo's Context type."""
    if name == "ctx":
        return True
    if isinstance(annotation, type) and annotation.__name__ == "Context":
        return True
    return isinstance(annotation, str) and annotation in ("Context", "milo.context.Context")


_GOOGLE_PARAM_RE = _re.compile(r"^\s{2,}(\w+)\s*(?:\(.*?\))?\s*:\s*(.+?)$", _re.MULTILINE)
_SPHINX_PARAM_RE = _re.compile(r"^\s*:param\s+(\w+)\s*:\s*(.+?)$", _re.MULTILINE)
_NUMPY_PARAM_RE = _re.compile(r"^(\w+)\s*:.*?\n\s{4,}(.+?)$", _re.MULTILINE)


def _parse_param_docs(docstring: str) -> dict[str, str]:
    """Extract parameter descriptions from a docstring.

    Supports Google, Sphinx, and NumPy docstring styles::

        # Google style
        Args:
            name: The user's name.
            loud (bool): Whether to shout.

        # Sphinx style
        :param name: The user's name.

        # NumPy style
        Parameters
        ----------
        name : str
            The user's name.
    """
    result: dict[str, str] = {}

    # Google style: look for "Args:" or "Arguments:" section
    args_match = _re.search(r"(?:Args|Arguments|Parameters)\s*:\s*\n((?:\s{2,}.+\n?)+)", docstring)
    if args_match:
        section = args_match.group(1)
        for m in _GOOGLE_PARAM_RE.finditer(section):
            result[m.group(1)] = m.group(2).strip()
        if result:
            return result

    # Sphinx style
    for m in _SPHINX_PARAM_RE.finditer(docstring):
        result[m.group(1)] = m.group(2).strip()
    if result:
        return result

    # NumPy style: look for "Parameters\n----------" section
    numpy_match = _re.search(r"Parameters\s*\n\s*-{3,}\s*\n((?:.*\n?)+?)(?:\n\s*\n|\Z)", docstring)
    if numpy_match:
        section = numpy_match.group(1)
        for m in _NUMPY_PARAM_RE.finditer(section):
            result[m.group(1)] = m.group(2).strip()

    return result
