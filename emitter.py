import json
from dataclasses import fields, is_dataclass
from typing import Any

from parser import Unit
from lex import Token, TokenKind


def _token_to_json(token: Token) -> Any:
    if token.kind is TokenKind.NUMBER:
        for parse in (lambda v: int(v, 0), int, float):
            try:
                return parse(token.val)
            except ValueError:
                pass
        raise ValueError(f"Invalid number literal {token.val!r} at position {token.pos}") # proper error handling handling
    return token.val


def _to_json_value(node: object) -> Any:
    if isinstance(node, Token):
        return _token_to_json(node)
    if isinstance(node, list):
        return [_to_json_value(item) for item in node]
    if is_dataclass(node) and not isinstance(node, type):
        return {
            "type": type(node).__name__,
            **{field.name: _to_json_value(getattr(node, field.name)) for field in fields(node)},
        }
    return node


def emit(unit: Unit, indent: int | None = 2) -> str:
    return json.dumps(_to_json_value(unit), indent=indent)
