from lex import Lexer, Token
from parser import Parser, pretty_print
from emitter import emit

debug = True

def main():

    tokens: list[Token] = []
    src = ""
    
    with open("test.lb") as f:
        src = f.read()
        lexer = Lexer(src)

        tok = lexer.next_token()
        while tok is not None:
            if debug:
                print(tok)
            tokens.append(tok)
            tok = lexer.next_token()
    print(f"Lexing complete with {len(tokens)} token(s)")

    parser: Parser = Parser(tokens, src)
    node = parser.parse()

    print(f"Parsing complete")
    if debug:
        pretty_print(node)

    print(emit(node))
    print(f"Emitting complete")


if __name__ == "__main__":
    main()
    pass
