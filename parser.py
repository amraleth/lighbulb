from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from lex import Token, TokenKind
from typing import NoReturn


class AstNode:
    pass


_PARSER_VER: int = 1


@dataclass
class Unit(AstNode):
    parser_version: int
    nodes: list[AstNode]



@dataclass(frozen = True)
class FieldNode(AstNode):
    idx: Token
    bitrange_from: Token | None
    bitrage_to: Token | None
    ident: Token
    name: Token
    ftype: Token
    access: Token


@dataclass(frozen = True)
class SectionNode(AstNode):
    ident: Token
    name: Token
    stype: Token
    page_type: Token
    page: Token
    fields: list[FieldNode]


@dataclass(frozen = True)
class EnumEntry:
    pass


@dataclass(frozen = True)
class SimpleEnumEntry(EnumEntry):
    key: Token
    val: Token


@dataclass(frozen = True)
class RangeEnumEntry(EnumEntry):
    from_key: Token
    to_key: Token
    val: Token


@dataclass(frozen = True)
class DefaultEnumEntry(EnumEntry):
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


    def _peek_nth(self, n: int) -> Token | None:
        idx = self.cursor + n
        return self.tokens[idx] if idx < len(self.tokens) else None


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


    def _parse_section_field(self) -> FieldNode:
        idx = self._expect(TokenKind.NUMBER)

        bitrange_from: int | None = None
        bitrange_to: int | None = None
        if self._peek().kind == TokenKind.OBRACKET:
            self._expect(TokenKind.OBRACKET)
            bitrange_from = self._expect(TokenKind.NUMBER)

            if self._peek().kind != TokenKind.CBRACKET:
                self._expect(TokenKind.COLON)
                bitrange_to = self._expect(TokenKind.NUMBER)
                self._expect(TokenKind.CBRACKET)
            else:
                self._expect(TokenKind.CBRACKET)

        ident = self._expect(TokenKind.IDENT)
        name = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.COLON)
        ftype = self._expect(TokenKind.IDENT)
        access = self._expect(TokenKind.IDENT)
        self._expect(TokenKind.SEMICOLON)

        return FieldNode(idx, bitrange_from, bitrange_to, ident, name, ftype, access)
        

    def _parse_section_body(self) -> list[SectionNode]:
        fields = []
        while (tok := self._peek()) is not None and tok.kind == TokenKind.NUMBER:
            fields.append(self._parse_section_field())

        return fields
            
    
    def _parse_section(self) -> SectionNode:
        self._expect(TokenKind.IDENT, "section")
        ident = self._expect(TokenKind.IDENT)
        name = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.AT)
        stype = self._expect(TokenKind.IDENT)
        page_type = self._expect(TokenKind.IDENT)
        page = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.OBRACE)

        fields = self._parse_section_body()
        
        self._expect(TokenKind.CBRACE)

        return SectionNode(ident, name, stype, page_type, page, fields)

    def _parse_simple_enum_entry(self) -> SimpleEnumEntry | None:
        key = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.COLON)
        val = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.SEMICOLON)

        return SimpleEnumEntry(key, val)


    def _parse_range_enum_entry(self) -> RangeEnumEntry | None:
        from_key = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.DOT)
        self._expect(TokenKind.DOT)
        to_key = self._expect(TokenKind.NUMBER)
        self._expect(TokenKind.COLON)
        val = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.SEMICOLON)

        return RangeEnumEntry(from_key, to_key, val)


    def _parse_default_enum_entry(self) -> DefaultEnumEntry | None:
        self._expect(TokenKind.UNDERLINE)
        self._expect(TokenKind.COLON)
        val = self._expect(TokenKind.LITERAL)
        self._expect(TokenKind.SEMICOLON)

        return DefaultEnumEntry(val)


    def _parse_enum_entry(self) -> EnumEntry:
        tok = self._peek()
        match tok:
            case Token(kind = TokenKind.UNDERLINE):
                return self._parse_default_enum_entry()
            case Token(kind = TokenKind.NUMBER):
                after = self._peek_nth(2)
                if after is not None and after.kind == TokenKind.DOT:
                    return self._parse_range_enum_entry()
                return self._parse_simple_enum_entry()
            case None:
                self._error(None, "expected enum entry, got end of file")
            case _:
                self._error(tok, f"expected number or '_', got {self._describe(tok)}")


    def _parse_enum(self) -> EnumNode:
        self._expect(TokenKind.IDENT, "enum")
        ident = self._expect(TokenKind.IDENT)
        self._expect(TokenKind.OBRACE)

        entries: list[EnumEntry] = []
        self._skip_comments()
        while (tok := self._peek()) is not None and tok.kind != TokenKind.CBRACE:
            entries.append(self._parse_enum_entry())
            self._skip_comments()

        self._expect(TokenKind.CBRACE)
        return EnumNode(ident, entries)


    def parse(self) -> AstNode:
        root = Unit(_PARSER_VER, [])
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


def pretty_print(node: AstNode, enabled: bool, step: int = 2) -> None:
    if enabled:
        print(pretty_format(node, step = step))
