from dataclasses import dataclass
from enum import Enum, auto


class TokenKind(Enum):
    OBRACE = auto()    # {
    CBRACE = auto()    # }

    OPAREN = auto()    # (
    CPAREN = auto()    # )

    OBRACKET = auto()  # [
    CBRACKET = auto()  # ]

    COMMA = auto()     # ,
    DOT = auto()       # .
    COLON = auto()     # :
    SEMICOLON = auto() # ;
    UNDERLINE = auto() # _

    LITERAL = auto()   # string literal
    IDENT = auto()     # identifier
    NUMBER = auto()    # numeric value

    EQ = auto()        # =
    NOT = auto()       # !
    LESS = auto()      # <
    GREATER = auto()   # >
    PLUS = auto()      # +
    MINUS = auto()     # -
    STAR = auto()      # *
    DIV = auto()       # /
    AT = auto()        # @

    COMMENT = auto()   # comment till eol with '#' as initializer


@dataclass(frozen = True)
class Token():
    kind: TokenKind
    val: str
    pos: int
    end: int


@dataclass
class Lexer():
    text: str
    cursor: int = -1
    _start: int = 0


    def _peek(self) -> str | None:
        if not self._has_next():
            return None
        return self.text[self.cursor + 1]


    def _advance(self) -> str | None:
        if not self._has_next():
            return None
        self.cursor += 1
        return self.text[self.cursor]


    def _has_next(self) -> bool:
        return self.cursor + 1 < len(self.text)


    def _skip_whitespace(self) -> None:
        tok = self._peek()
        while tok is not None and tok.isspace():
            self._advance()
            tok = self._peek()


    def _ctok(self, tok: TokenKind, value: str) -> Token:
        return Token(tok, value, self.cursor, self.cursor + 1)


    def _lex_literal(self) -> Token:
        # assumes opening \" is already consumed
        lit = ""
        
        tok = self._peek()
        while tok is not None and tok != "\"":
            lit += tok
            self._advance()
            tok = self._peek()

        if tok is not None:
            self._advance()

        return self._ctok(TokenKind.LITERAL, lit)


    def _lex_ident(self, initial: str) -> Token:
        ident = initial

        tok = self._peek()
        while tok is not None and not tok.isspace() and (tok.isalpha() or tok == "_") :
            ident += tok
            self._advance()
            tok = self._peek()

        return self._ctok(TokenKind.IDENT, ident)


    def _lex_number(self, initial: str) -> Token:
        num = initial

        tok = self._peek()
        while tok is not None and not tok.isspace() and tok in "0123456789_ABCDEFabcdefxX":
            num += tok
            self._advance()
            tok = self._peek()

        return self._ctok(TokenKind.NUMBER, num)


    def _lex_comment(self) -> Token:
        comment = ""
        tok = self._peek()
        while tok is not None and tok != "\n":
            comment += tok
            self._advance()
            tok = self._peek()

        if tok is not None and tok == "\n":
            self._advance()

        return self._ctok(TokenKind.COMMENT, comment.lstrip().rstrip())
    

    def next_token(self) -> Token | None:
        if not self._has_next():
            return None

        self._skip_whitespace()
        self._start = self.cursor + 1

        tok = self._advance()
        if not tok:
            return None

        match tok:
            case "{":
                return self._ctok(TokenKind.OBRACE, tok)
            case "}":
                return self._ctok(TokenKind.CBRACE, tok)
            case "(":
                return self._ctok(TokenKind.OPAREN, tok)
            case ")":
                return self._ctok(TokenKind.CPAREN, tok)
            case "[":
                return self._ctok(TokenKind.OBRACKET, tok)
            case "]":
                return self._ctok(TokenKind.CBRACKET, tok)
            case ",":
                return self._ctok(TokenKind.COMMA, tok)
            case ".":
                return self._ctok(TokenKind.DOT, tok)
            case ":":
                return self._ctok(TokenKind.COLON, tok)
            case ";":
                return self._ctok(TokenKind.SEMICOLON, tok)
            case "=":
                return self._ctok(TokenKind.EQ, tok)
            case "!":
                return self._ctok(TokenKind.NOT, tok)
            case "<":
                return self._ctok(TokenKind.LESS, tok)
            case ">":
                return self._ctok(TokenKind.GREATER, tok)
            case "+":
                return self._ctok(TokenKind.PLUS, tok)
            case "-":
                return self._ctok(TokenKind.MINUS, tok)
            case "*":
                return self._ctok(TokenKind.STAR, tok)
            case "/":
                return self._ctok(TokenKind.DIV, tok)
            case "#":
                return self._lex_comment()
            case "@":
                return self._ctok(TokenKind.AT, tok)
            case "_":
                return self._ctok(TokenKind.UNDERLINE, tok)

            case "\"":
                return self._lex_literal()

        if tok.isnumeric():
            return self._lex_number(tok)

        if tok.isalpha():
            return self._lex_ident(tok)

        self._advance()

        return None
