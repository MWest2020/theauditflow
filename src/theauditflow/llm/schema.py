"""A small closed-schema check: enough to refuse responses outside the contract without a dependency.

The messages name a path and the limit, never the value: they go back to the model in the one retry after
a schema-failing answer (`port.correction_note`), and a value could carry text the request did not."""

from __future__ import annotations

from typing import Any


def schema_errors(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    t = schema.get("type")
    errs: list[str] = []
    if "enum" in schema and value not in schema["enum"]:
        return [f"{path}: not one of the allowed values {schema['enum']}"]
    if t == "object":
        if not isinstance(value, dict):
            return [f"{path}: expected object"]
        props: dict[str, Any] = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}.{k}: missing")
        if schema.get("additionalProperties") is False:
            extra = [k for k in value if k not in props]
            if extra:
                errs.append(f"{path}: {len(extra)} property(ies) not allowed; allowed are {sorted(props)}")
        for k, sub in props.items():
            if k in value:
                errs += schema_errors(value[k], sub, f"{path}.{k}")
    elif t == "array":
        if not isinstance(value, list):
            return [f"{path}: expected array"]
        lo, hi = int(schema.get("minItems", 0)), schema.get("maxItems")
        if hi is not None and len(value) > int(hi):
            errs.append(f"{path}: too many items ({len(value)}, at most {hi})")
        elif len(value) < lo:
            errs.append(f"{path}: too few items ({len(value)}, at least {lo})")
        for i, item in enumerate(value):
            errs += schema_errors(item, schema.get("items", {}), f"{path}[{i}]")
    elif t == "string":
        if not isinstance(value, str):
            return [f"{path}: expected string"]
        hi = schema.get("maxLength")
        if hi is not None and len(value) > int(hi):
            errs.append(f"{path}: too long ({len(value)} characters, at most {hi})")
    elif t == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        errs.append(f"{path}: expected integer")
    return errs
