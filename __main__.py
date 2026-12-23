from lex import Lexer, Token
from parser import Parser, pretty_print
from emitter import emit


debug = True


def debug_print(msg: object):
    if debug:
        print(f"[DEBUG] {msg}")

def main():

    tokens: list[Token] = []
    src = ""
    
    with open("test.lb") as f:
        src = f.read()
        lexer = Lexer(src)

        tok = lexer.next_token()
        while tok is not None:
            debug_print(tok)
            tokens.append(tok)
            tok = lexer.next_token()

    debug_print(f"Lexing complete with {len(tokens)} token(s)")

    parser: Parser = Parser(tokens, src)
    node = parser.parse()

    debug_print(f"Parsing complete")
    pretty_print(node, debug)

    emit(node)
    debug_print(f"Emitting complete")


if __name__ == "__main__":
    main()
