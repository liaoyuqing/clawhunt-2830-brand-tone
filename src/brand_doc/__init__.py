"""Brand personality spec: load, validate, render."""

from .model import (
    FICTIONAL_MARK,
    REQUIRED_SCENARIOS,
    SpecError,
    check,
    example_texts,
    load_spec,
    summary,
    validate,
)

__all__ = [
    "FICTIONAL_MARK",
    "REQUIRED_SCENARIOS",
    "SpecError",
    "check",
    "example_texts",
    "load_spec",
    "summary",
    "validate",
]
