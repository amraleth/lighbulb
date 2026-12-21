from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from lex import Token, TokenKind
from typing import NoReturn


class AstNode:
    pass


@dataclass
class Unit(AstNode):
    nodes: list[AstNode]


@dataclass(frozen = True)
class SectionNode(AstNode):
    ident: Token
    name: Token
    stype: Token
    page_type: Token
    page: Token


@dataclass(frozen = True)
class EnumEntry:
    key: Token
    val: Token


@dataclass(frozen = True)
class EnumNode(AstNode):
    ident: Token
    entries: list[EnumEntry]


    
class ParseError(Exception):
    pass


@dataclass
class Parser:
    tokens: list[Token]
    source: str
    cursor: int = -1


    def _has_next(self):
        return self.cursor + 1 < len(self.tokens)

    
    def _peek(self) -> Token | None:
        if not self._has_next():
            return None
        return self.tokens[self.cursor + 1]


    def _advance(self) -> Token | None:
        if not self._has_next():
            return None
        self.cursor += 1
        return self.tokens[self.cursor]


    def _skip_comments(self) -> None:
        tok = self._peek()
        while tok is not None and tok.kind == TokenKind.COMMENT:
            self._advance()
            tok = self._peek()


    def _describe(self, tok: Token) -> str:
        return f"'{self.source[tok.pos:tok.end].strip()}'"


    def _render(self, start: int, end: int, msg: str) -> str:
        lstart = self.source.rfind("\n", 0, start) + 1
        lend = self.source.find("\n", start)
        if lend == -1:
            lend = len(self.source)

        line = self.source[lstart:lend]
        lno = self.source.count("\n", 0, start) + 1
        col = start - lstart
        width = max(1, min(end, lend) - start)

        pad = "".join(c if c == "\t" else " " for c in line[:col])
        marker = "^" + "~" * (width - 1)

        return f"{lno}:{col + 1}: error: {msg}\n{line}\n{pad}{marker} ------ {msg}"


    def _error(self, tok: Token | None, msg: str) -> NoReturn:
        if tok is None:
            start = len(self.source.rstrip())
            end = start
        else:
            start, end = tok.pos, tok.end
        raise ParseError(self._render(start, end, msg))
        

    def _expect(self, kind: TokenKind, val: str | None = None) -> Token | None:
        self._skip_comments()
        tok = self._peek()
        expected = f"'{val}'" if val is not None else kind.name.lower()

        if tok is None:
            self._error(None, f"expected {expected}, got end of input")
        if tok.kind != kind or (val is not None and tok.val != val):
            self._error(tok, f"expected {expected}, got {self._describe(tok)}")

        self._advance()
        return tok

    
    def _parse_section(self) -> SectionNode:
        self._expect(TokenKind.IDENT, "section")
        ident = self._expect(TokenKind.IDENT)
        name = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.AT)
        stype = self._expect(TokenKind.IDENT)
        page_type = self._expect(TokenKind.IDENT)
        page = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.OBRACE)
        # parse body
        self._expect(TokenKind.CBRACE)

        return SectionNode(ident, name, stype, page_type, page)

    def _parse_enum_entry(self) -> EnumEntry | None:
        key = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.COLON)
        val = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.SEMICOLON)

        return EnumEntry(key, val)
            
    
    def _parse_enum(self) -> EnumNode:
        self._expect(TokenKind.IDENT, "enum")
        ident = self._expect(TokenKind.IDENT)
        self._expect(TokenKind.OBRACE)

        entries: list[EnumEntry] = []
        self._skip_comments()
        while (tok := self._peek()) is not None and tok.kind == TokenKind.NUMBER:
            entries.append(self._parse_enum_entry())
            self._skip_comments()
        
        self._expect(TokenKind.CBRACE)

        return EnumNode(ident, entries)

    def parse(self) -> AstNode:
        root = Unit([])
        self._skip_comments()

        while (tok := self._peek()) is not None:
            match tok:
                case Token(kind = TokenKind.IDENT, val = "section"):
                    root.nodes.append(self._parse_section())
                case Token(kind = TokenKind.IDENT, val = "enum"):
                    root.nodes.append(self._parse_enum())
                case _:
                    self._error(tok, f"expected 'section' or 'enum', got {self._describe(tok)}")

        return root


def format_token(token: Token) -> str:
    return f"{token.kind.name}({token.val!r} at {token.pos})"

def pretty_format(node: object, indent: int = 0, step: int = 2) -> str:
    pad = " " * indent
    inner = " " * (indent + step)

    if isinstance(node, Token):
        return format_token(node)

    if isinstance(node, list):
        if not node:
            return "[]"
        items = ",\n".join(f"{inner}{pretty_format(item, indent + step, step)}" for item in node)
        return f"[\n{items}\n{pad}]"

    if is_dataclass(node) and not isinstance(node, type):
        attrs = ",\n".join(
            f"{inner}{field.name}={pretty_format(getattr(node, field.name), indent + step, step)}"
            for field in fields(node)
        )
        return f"{type(node).__name__}\n{attrs}\n{pad}"

    return repr(node)


def pretty_print(node: AstNode, step: int = 2) -> None:
    print(pretty_format(node, step = step))
