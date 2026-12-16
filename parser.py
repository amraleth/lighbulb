from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from lex import Token, TokenKind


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


class ParserException(Exception):
    pass


class ExpectedParserException(ParserException):

    def __init__(self, expected: TokenKind, got: TokenKind):
        self.message = f"Expected token of kind {expected}, got {got}"
        super().__init__(self.message)
        

@dataclass
class Parser:
    tokens: list[Token]
    cursor: int = -1


    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens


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
        

    def _expect(self, kind: TokenKind) -> Token | None:
        if not self._has_next():
            return None
        tok = self._peek()
        while tok.kind == TokenKind.COMMENT and tok is not None:
            self._advance()
            tok = self._peek()
        if tok is None or tok.kind != kind:
            raise ExpectedParserException(tok.kind, kind)
        self._advance()
        return tok

    def _parse_section(self) -> SectionNode:
        self._advance()
        ident = self._expect(TokenKind.IDENT)
        name = self._expect(TokenKind.LITERAL)
        _ = self._expect(TokenKind.AT)
        stype = self._expect(TokenKind.IDENT)
        page_type = self._expect(TokenKind.IDENT)
        page = self._expect(TokenKind.NUMBER)
        _ = self._expect(TokenKind.OBRACE)
        # parse body
        _ = self._expect(TokenKind.CBRACE)

        return SectionNode(ident, name, stype, page_type, page)

    def _parse_enum_entry(self) -> EnumEntry | None:
        key = self._expect(TokenKind.NUMBER)
        _ = self._expect(TokenKind.COLON)
        val = self._expect(TokenKind.LITERAL)
        _ = self._expect(TokenKind.SEMICOLON)

        return EnumEntry(key, val)
            
    
    def _parse_enum(self) -> EnumNode:
        self._advance()
        ident = self._expect(TokenKind.IDENT)
        _ = self._expect(TokenKind.OBRACE)

        entries: list[EnumEntry] = []
        while self._peek().kind == TokenKind.NUMBER:
            entries.append(self._parse_enum_entry())

        _ = self._expect(TokenKind.CBRACE)

        return EnumNode(ident, entries)

    def parse(self) -> AstNode:
        tok = self._peek()
        root = Unit([])

        while tok is not None:
            match tok.kind:
                case TokenKind.COMMENT:
                    self._advance()
                    tok = self._peek()
                    continue
                case TokenKind.IDENT:
                    match tok.val:
                        case "section":
                            root.nodes.append(self._parse_section())
                            break
                        case "enum":
                            root.nodes.append(self._parse_enum())
                            break

                    break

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
