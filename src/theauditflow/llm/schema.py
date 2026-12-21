"""A small closed-schema check: enough to refuse responses outside the contract without a dependency."""

from __future__ import annotations

from typing import Any


def schema_errors(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    t = schema.get("type")
    errs: list[str] = []
    if "enum" in schema and value not in schema["enum"]:
        return [f"{path}: {value!r} not in {schema['enum']}"]
    if t == "object":
        if not isinstance(value, dict):
            return [f"{path}: expected object"]
        props: dict[str, Any] = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}.{k}: missing")
        if schema.get("additionalProperties") is False:
            errs += [f"{path}.{k}: not allowed" for k in value if k not in props]
        for k, sub in props.items():
            if k in value:
                errs += schema_errors(value[k], sub, f"{path}.{k}")
    elif t == "array":
        if not isinstance(value, list):
            return [f"{path}: expected array"]
        if len(value) > schema.get("maxItems", len(value)) or len(value) < schema.get("minItems", 0):
            errs.append(f"{path}: wrong number of items")
        for i, item in enumerate(value):
            errs += schema_errors(item, schema.get("items", {}), f"{path}[{i}]")
    elif t == "string":
        if not isinstance(value, str):
            return [f"{path}: expected string"]
        if len(value) > schema.get("maxLength", len(value)):
            errs.append(f"{path}: too long")
    elif t == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        errs.append(f"{path}: expected integer")
    return errs
